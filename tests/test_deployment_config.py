import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from deployment_config import (
    DeploymentConfigurationError,
    RuntimeConfiguration,
    ensure_local_data_import_allowed,
    load_runtime_configuration,
)


class DeploymentConfigurationTests(unittest.TestCase):
    def setUp(self):
        self.project_ref = "stagingref123"
        self.environment = {
            "STOCKSYNC_ENV": "staging",
            "STOCKSYNC_APP_MODE": "cloud",
            "STOCKSYNC_STAGING_PROJECT_REF": self.project_ref,
            "STOCKSYNC_STAGING_DATABASE_URL": (
                "postgresql+psycopg://postgres:pass@db.{}.supabase.co:5432/"
                "postgres?sslmode=verify-full".format(self.project_ref)
            ),
            "STOCKSYNC_STAGING_SUPABASE_URL": (
                "https://{}.supabase.co".format(self.project_ref)
            ),
            "STOCKSYNC_STAGING_SUPABASE_SERVICE_ROLE_KEY": "test-key-not-real",
        }

    def load(self, overrides=None, secrets=None):
        environment = dict(self.environment)
        if overrides:
            environment.update(overrides)
        return load_runtime_configuration(
            environment,
            {} if secrets is None else secrets,
        )

    def test_complete_staging_configuration_uses_staging_values(self):
        configuration = self.load()

        self.assertEqual(configuration.environment, "staging")
        self.assertEqual(configuration.mode, "cloud")
        self.assertEqual(configuration.project_ref, self.project_ref)
        self.assertEqual(
            configuration.database_url,
            self.environment["STOCKSYNC_STAGING_DATABASE_URL"],
        )

    def test_staging_rejects_local_mode(self):
        with self.assertRaisesRegex(DeploymentConfigurationError, "cloud"):
            self.load({"STOCKSYNC_APP_MODE": "local"})

    def test_staging_does_not_fall_back_to_generic_database_url(self):
        with self.assertRaisesRegex(
            DeploymentConfigurationError, "STOCKSYNC_STAGING_DATABASE_URL"
        ):
            self.load(
                {
                    "STOCKSYNC_STAGING_DATABASE_URL": "",
                    "DATABASE_URL": (
                        "postgresql+psycopg://user:pass@production.invalid/postgres"
                    ),
                }
            )

    def test_staging_ignores_generic_streamlit_database_and_supabase_secrets(self):
        with self.assertRaisesRegex(
            DeploymentConfigurationError, "STOCKSYNC_STAGING_DATABASE_URL"
        ):
            self.load(
                {
                    "STOCKSYNC_STAGING_DATABASE_URL": "",
                    "STOCKSYNC_STAGING_SUPABASE_URL": "",
                    "STOCKSYNC_STAGING_SUPABASE_SERVICE_ROLE_KEY": "",
                },
                {
                    "database": {
                        "url": "postgresql+psycopg://user:pass@production.invalid/postgres"
                    },
                    "supabase": {
                        "url": "https://production.supabase.co",
                        "service_role_key": "must-not-be-used",
                    },
                },
            )

    def test_staging_requires_supabase_url(self):
        with self.assertRaisesRegex(
            DeploymentConfigurationError, "STOCKSYNC_STAGING_SUPABASE_URL"
        ):
            self.load({"STOCKSYNC_STAGING_SUPABASE_URL": ""})

    def test_staging_requires_service_role_key(self):
        with self.assertRaisesRegex(
            DeploymentConfigurationError,
            "STOCKSYNC_STAGING_SUPABASE_SERVICE_ROLE_KEY",
        ):
            self.load({"STOCKSYNC_STAGING_SUPABASE_SERVICE_ROLE_KEY": ""})

    def test_staging_rejects_mismatched_project_references(self):
        with self.assertRaisesRegex(
            DeploymentConfigurationError, "configured Supabase project's"
        ):
            self.load(
                {
                    "STOCKSYNC_STAGING_PROJECT_REF": "differentref123",
                }
            )

    def test_staging_rejects_supabase_url_on_untrusted_host(self):
        with self.assertRaisesRegex(
            DeploymentConfigurationError, "HTTPS root URL"
        ):
            self.load(
                {
                    "STOCKSYNC_STAGING_SUPABASE_URL": (
                        "https://{}.attacker.example".format(self.project_ref)
                    )
                }
            )

    def test_staging_rejects_supabase_url_with_userinfo_path_or_port(self):
        invalid_urls = (
            "https://user:pass@{}.supabase.co".format(self.project_ref),
            "https://{}.supabase.co/admin".format(self.project_ref),
            "https://{}.supabase.co:8443".format(self.project_ref),
        )
        for supabase_url in invalid_urls:
            with self.subTest(supabase_url=supabase_url):
                with self.assertRaises(DeploymentConfigurationError):
                    self.load({"STOCKSYNC_STAGING_SUPABASE_URL": supabase_url})

    def test_staging_rejects_database_url_on_untrusted_host(self):
        with self.assertRaisesRegex(
            DeploymentConfigurationError, "direct or pooler endpoint"
        ):
            self.load(
                {
                    "STOCKSYNC_STAGING_DATABASE_URL": (
                        "postgresql+psycopg://postgres:pass@db.{}.attacker.example/"
                        "postgres?sslmode=verify-full"
                        .format(self.project_ref)
                    )
                }
            )

    def test_staging_rejects_database_url_with_unapproved_port(self):
        with self.assertRaisesRegex(
            DeploymentConfigurationError, "direct or pooler endpoint"
        ):
            self.load(
                {
                    "STOCKSYNC_STAGING_DATABASE_URL": (
                        "postgresql+psycopg://postgres:pass@db.{}.supabase.co:8443/"
                        "postgres?sslmode=verify-full"
                        .format(self.project_ref)
                    )
                }
            )

    def test_staging_rejects_non_postgres_direct_connection_username(self):
        with self.assertRaisesRegex(
            DeploymentConfigurationError, "direct or pooler endpoint"
        ):
            self.load(
                {
                    "STOCKSYNC_STAGING_DATABASE_URL": (
                        "postgresql+psycopg://custom_role:pass@db.{}.supabase.co:5432/"
                        "postgres?sslmode=verify-full".format(self.project_ref)
                    )
                }
            )

    def test_staging_rejects_database_url_host_override_options(self):
        unsafe_options = (
            "?sslmode=verify-full&host=attacker.example",
            "?sslmode=verify-full&hostaddr=203.0.113.10",
            "?sslmode=verify-full&sslrootcert=/attacker/cert.pem",
        )
        for options in unsafe_options:
            with self.subTest(options=options):
                with self.assertRaises(DeploymentConfigurationError):
                    self.load(
                        {
                            "STOCKSYNC_STAGING_DATABASE_URL": (
                                "postgresql+psycopg://user:pass@db.{}.supabase.co:5432/"
                                "postgres{}".format(self.project_ref, options)
                            )
                        }
                    )

    def test_staging_accepts_matching_supabase_pooler_endpoint(self):
        pooler_database_url = (
            "postgresql+psycopg://postgres.{}:pass@aws-0-us-east-1."
            "pooler.supabase.com:6543/postgres?sslmode=verify-full".format(
                self.project_ref
            )
        )

        configuration = self.load(
            {"STOCKSYNC_STAGING_DATABASE_URL": pooler_database_url}
        )

        self.assertEqual(configuration.database_url, pooler_database_url)

    def test_staging_accepts_supabase_dedicated_pooler_endpoint(self):
        dedicated_pooler_url = (
            "postgresql+psycopg://postgres:pass@db.{}.supabase.co:6543/"
            "postgres?sslmode=verify-full".format(self.project_ref)
        )

        configuration = self.load(
            {"STOCKSYNC_STAGING_DATABASE_URL": dedicated_pooler_url}
        )

        self.assertEqual(configuration.database_url, dedicated_pooler_url)

    def test_staging_accepts_shared_pooler_session_endpoint(self):
        session_pooler_url = (
            "postgresql+psycopg://postgres.{}:pass@aws-1-ap-southeast-1."
            "pooler.supabase.com:5432/postgres?sslmode=verify-full".format(
                self.project_ref
            )
        )

        configuration = self.load(
            {"STOCKSYNC_STAGING_DATABASE_URL": session_pooler_url}
        )

        self.assertEqual(configuration.database_url, session_pooler_url)
        self.assertFalse(configuration.disable_prepared_statements)

    def test_staging_accepts_project_qualified_custom_role_on_shared_pooler(self):
        custom_role_url = (
            "postgresql+psycopg://inventory_reader.{}:pass@aws-1-ap-southeast-1."
            "pooler.supabase.com:5432/postgres?sslmode=verify-full".format(
                self.project_ref
            )
        )

        configuration = self.load(
            {"STOCKSYNC_STAGING_DATABASE_URL": custom_role_url}
        )

        self.assertEqual(configuration.database_url, custom_role_url)
        self.assertFalse(configuration.disable_prepared_statements)

    def test_shared_transaction_pooler_disables_prepared_statements(self):
        transaction_pooler_url = (
            "postgresql+psycopg://postgres.{}:pass@aws-1-ap-southeast-1."
            "pooler.supabase.com:6543/postgres?sslmode=verify-full".format(
                self.project_ref
            )
        )

        configuration = self.load(
            {"STOCKSYNC_STAGING_DATABASE_URL": transaction_pooler_url}
        )

        self.assertTrue(configuration.disable_prepared_statements)

    def test_staging_rejects_missing_sslmode(self):
        with self.assertRaisesRegex(
            DeploymentConfigurationError, "sslmode=verify-full"
        ):
            self.load(
                {
                    "STOCKSYNC_STAGING_DATABASE_URL": (
                        "postgresql+psycopg://user:pass@db.{}.supabase.co:5432/postgres"
                        .format(self.project_ref)
                    )
                }
            )

    def test_staging_rejects_non_verifying_ssl_modes(self):
        for sslmode in ("disable", "allow", "prefer", "require", "verify-ca"):
            with self.subTest(sslmode=sslmode):
                with self.assertRaisesRegex(
                    DeploymentConfigurationError, "sslmode=verify-full"
                ):
                    self.load(
                        {
                            "STOCKSYNC_STAGING_DATABASE_URL": (
                                "postgresql+psycopg://user:pass@db.{}.supabase.co:5432/"
                                "postgres?sslmode={}".format(self.project_ref, sslmode)
                            )
                        }
                    )

    def test_staging_rejects_conflicting_or_repeated_sslmode(self):
        invalid_urls = (
            "postgresql+psycopg://user:pass@db.{}.supabase.co:5432/"
            "postgres?sslmode=verify-full&sslmode=disable".format(self.project_ref),
            "postgresql+psycopg://user:pass@db.{}.supabase.co:5432/"
            "postgres?sslmode=verify-full&sslcert=client.crt".format(self.project_ref),
        )
        for database_url in invalid_urls:
            with self.subTest(database_url=database_url):
                with self.assertRaises(DeploymentConfigurationError):
                    self.load({"STOCKSYNC_STAGING_DATABASE_URL": database_url})

    def test_staging_accepts_optional_readable_ca_certificate_path(self):
        with tempfile.TemporaryDirectory() as directory:
            ca_file = Path(directory) / "supabase-ca.crt"
            ca_file.write_text("test-only-certificate-placeholder", encoding="utf-8")

            configuration = self.load(
                {"STOCKSYNC_STAGING_SSLROOTCERT": str(ca_file)}
            )

        self.assertEqual(configuration.sslrootcert, str(ca_file.resolve()))

    def test_staging_rejects_missing_ca_certificate_file(self):
        with tempfile.TemporaryDirectory() as directory:
            ca_file = Path(directory) / "missing-ca.crt"
            with self.assertRaisesRegex(
                DeploymentConfigurationError, "readable CA certificate file"
            ):
                self.load({"STOCKSYNC_STAGING_SSLROOTCERT": str(ca_file)})

    def test_local_configuration_remains_available(self):
        configuration = load_runtime_configuration(
            {"STOCKSYNC_ENV": "local"},
            {"app": {"mode": "local"}},
        )

        self.assertEqual(configuration.environment, "local")
        self.assertEqual(configuration.mode, "local")
        self.assertIsNone(configuration.database_url)

    def test_render_requires_explicit_environment_marker(self):
        with self.assertRaisesRegex(
            DeploymentConfigurationError, "STOCKSYNC_ENV explicitly"
        ):
            load_runtime_configuration(
                {
                    "RENDER": "true",
                    "STOCKSYNC_APP_MODE": "cloud",
                    "DATABASE_URL": (
                        "postgresql+psycopg://user:pass@production.invalid/postgres"
                    ),
                    "SUPABASE_URL": "https://production.supabase.co",
                    "SUPABASE_SERVICE_ROLE_KEY": "test-key-not-real",
                },
                {},
            )

    def test_render_service_id_also_requires_explicit_environment_marker(self):
        with self.assertRaisesRegex(
            DeploymentConfigurationError, "STOCKSYNC_ENV explicitly"
        ):
            load_runtime_configuration(
                {"RENDER_SERVICE_ID": "test-service"},
                {},
            )

    def test_unhosted_local_mode_keeps_implicit_local_compatibility(self):
        configuration = load_runtime_configuration({}, {"app": {"mode": "local"}})

        self.assertEqual(configuration.environment, "local")
        self.assertEqual(configuration.mode, "local")

    def test_invalid_staging_config_is_rejected_before_engine_creation(self):
        from central_database import get_engine

        with tempfile.TemporaryDirectory() as directory:
            local_path = Path(directory) / "must-not-be-created.sqlite3"
            with patch.dict(
                os.environ,
                {"STOCKSYNC_ENV": "staging"},
                clear=False,
            ), patch("central_database.LOCAL_DATABASE", local_path), patch(
                "central_database.create_engine"
            ) as create_engine:
                with self.assertRaises(DeploymentConfigurationError):
                    get_engine()

            create_engine.assert_not_called()
            self.assertFalse(local_path.exists())

    def test_render_without_environment_marker_fails_before_engine_creation(self):
        from central_database import get_engine

        with patch.dict(
            os.environ,
            {"RENDER": "true"},
            clear=True,
        ), patch("central_database.create_engine") as create_engine:
            with self.assertRaisesRegex(
                DeploymentConfigurationError, "STOCKSYNC_ENV explicitly"
            ):
                get_engine()

        create_engine.assert_not_called()

    def test_complete_staging_configuration_routes_to_postgres(self):
        from central_database import get_engine

        configuration = self.load()
        with patch("central_database._engines", {}), patch(
            "central_database.load_runtime_configuration",
            return_value=configuration,
        ), patch("central_database.create_engine", return_value=object()) as create_engine:
            get_engine()

        database_url = create_engine.call_args.args[0]
        self.assertEqual(database_url.drivername, "postgresql+psycopg")
        self.assertIn(self.project_ref, database_url.host)
        self.assertEqual(
            create_engine.call_args.kwargs["connect_args"],
            {"connect_timeout": 10, "sslmode": "verify-full"},
        )

    def test_shared_transaction_pooler_engine_disables_prepared_statements(self):
        from central_database import get_engine

        configuration = self.load(
            {
                "STOCKSYNC_STAGING_DATABASE_URL": (
                    "postgresql+psycopg://postgres.{}:pass@aws-1-ap-southeast-1."
                    "pooler.supabase.com:6543/postgres?sslmode=verify-full".format(
                        self.project_ref
                    )
                )
            }
        )
        with patch("central_database._engines", {}), patch(
            "central_database.load_runtime_configuration",
            return_value=configuration,
        ), patch(
            "central_database.create_engine", return_value=object()
        ) as create_engine:
            get_engine()

        self.assertEqual(
            create_engine.call_args.kwargs["connect_args"],
            {
                "connect_timeout": 10,
                "sslmode": "verify-full",
                "prepare_threshold": None,
            },
        )

    def test_dedicated_transaction_pooler_keeps_prepared_statement_support(self):
        from central_database import get_engine

        configuration = self.load(
            {
                "STOCKSYNC_STAGING_DATABASE_URL": (
                    "postgresql+psycopg://postgres:pass@db.{}.supabase.co:6543/"
                    "postgres?sslmode=verify-full".format(self.project_ref)
                )
            }
        )
        with patch("central_database._engines", {}), patch(
            "central_database.load_runtime_configuration",
            return_value=configuration,
        ), patch(
            "central_database.create_engine", return_value=object()
        ) as create_engine:
            get_engine()

        self.assertEqual(
            create_engine.call_args.kwargs["connect_args"],
            {"connect_timeout": 10, "sslmode": "verify-full"},
        )

    def test_staging_engine_passes_optional_ca_path_and_verified_tls(self):
        from central_database import get_engine

        with tempfile.TemporaryDirectory() as directory:
            ca_file = Path(directory) / "supabase-ca.crt"
            ca_file.write_text("test-only-certificate-placeholder", encoding="utf-8")
            configuration = self.load(
                {"STOCKSYNC_STAGING_SSLROOTCERT": str(ca_file)}
            )
            with patch("central_database._engines", {}), patch(
                "central_database.load_runtime_configuration",
                return_value=configuration,
            ), patch(
                "central_database.create_engine", return_value=object()
            ) as create_engine:
                get_engine()

        self.assertEqual(
            create_engine.call_args.kwargs["connect_args"],
            {
                "connect_timeout": 10,
                "sslmode": "verify-full",
                "sslrootcert": str(ca_file.resolve()),
            },
        )

    def test_invalid_staging_tls_fails_before_engine_creation(self):
        from central_database import get_engine

        invalid_environment = dict(self.environment)
        invalid_environment["STOCKSYNC_STAGING_DATABASE_URL"] = (
            "postgresql+psycopg://user:pass@db.{}.supabase.co:5432/postgres"
            .format(self.project_ref)
        )
        with patch("central_database._engines", {}), patch(
            "central_database.load_runtime_configuration",
            side_effect=lambda: load_runtime_configuration(invalid_environment, {}),
        ), patch("central_database.create_engine") as create_engine:
            with self.assertRaises(DeploymentConfigurationError):
                get_engine()

        create_engine.assert_not_called()

    def test_local_mode_keeps_sqlite_even_if_database_url_is_set(self):
        from central_database import get_engine

        configuration = RuntimeConfiguration(
            environment="local",
            mode="local",
            database_url=(
                "postgresql+psycopg://user:pass@production.invalid/postgres"
            ),
            supabase_url=None,
            service_role_key=None,
        )
        with tempfile.TemporaryDirectory() as directory:
            with patch("central_database._engines", {}), patch(
                "central_database.LOCAL_DATABASE",
                Path(directory) / "local.sqlite3",
            ), patch(
                "central_database.load_runtime_configuration",
                return_value=configuration,
            ):
                engine = get_engine()
                try:
                    self.assertEqual(engine.dialect.name, "sqlite")
                finally:
                    engine.dispose()

    def test_invalid_config_stops_app_before_auth_schema_initialization(self):
        from app import main

        class StartupStopped(Exception):
            pass

        with patch("app.st.set_page_config"), patch("app.st.error"), patch(
            "app.st.stop", side_effect=StartupStopped
        ), patch(
            "app.load_runtime_configuration",
            side_effect=DeploymentConfigurationError("invalid test configuration"),
        ), patch("app.migrate_auth_schema") as migrate_auth_schema:
            with self.assertRaises(StartupStopped):
                main()

        migrate_auth_schema.assert_not_called()

    def test_auth_import_is_blocked_before_local_records_are_read(self):
        from migrate_auth_to_postgres import migrate_auth_data

        configuration = self.load()
        with patch(
            "migrate_auth_to_postgres.load_runtime_configuration",
            return_value=configuration,
        ), patch("migrate_auth_to_postgres._read_local_auth") as read_local_auth:
            with self.assertRaisesRegex(
                DeploymentConfigurationError, "disabled in staging"
            ):
                migrate_auth_data()

        read_local_auth.assert_not_called()

    def test_inventory_import_is_blocked_before_local_json_is_read(self):
        from migrate_inventory import main

        configuration = self.load()
        with patch(
            "migrate_inventory.load_runtime_configuration",
            return_value=configuration,
        ), patch("migrate_inventory.DATA_FILE") as data_file, patch(
            "sys.argv",
            ["migrate_inventory.py", "--confirm-cloud-upload"],
        ):
            with self.assertRaises(SystemExit):
                main()

        data_file.exists.assert_not_called()

    def test_staging_blocks_local_data_imports(self):
        configuration = self.load()

        with self.assertRaisesRegex(
            DeploymentConfigurationError, "disabled in staging"
        ):
            ensure_local_data_import_allowed(configuration)

    def test_local_imports_are_not_blocked_in_local_mode(self):
        configuration = RuntimeConfiguration(
            environment="local",
            mode="local",
            database_url=None,
            supabase_url=None,
            service_role_key=None,
        )

        ensure_local_data_import_allowed(configuration)


if __name__ == "__main__":
    unittest.main()
