import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional
from urllib.parse import urlsplit

from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError


class DeploymentConfigurationError(RuntimeError):
    pass


@dataclass(frozen=True)
class RuntimeConfiguration:
    environment: str
    mode: str
    database_url: Optional[str]
    supabase_url: Optional[str]
    service_role_key: Optional[str]
    project_ref: Optional[str] = None
    sslrootcert: Optional[str] = None
    disable_prepared_statements: bool = False


def _read_streamlit_secrets():
    try:
        import streamlit as st
        from streamlit.errors import StreamlitSecretNotFoundError
    except ImportError:
        return {}
    try:
        return {
            "app": st.secrets.get("app", {}),
            "database": st.secrets.get("database", {}),
            "supabase": st.secrets.get("supabase", {}),
            "staging": st.secrets.get("staging", {}),
            "DATABASE_URL": st.secrets.get("DATABASE_URL"),
        }
    except StreamlitSecretNotFoundError:
        return {}


def _get_section(source, name):
    section = source.get(name, {})
    return section if hasattr(section, "get") else {}


def _first_value(*values):
    for value in values:
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


def _validate_postgres_url(value, label):
    try:
        parsed = make_url(value)
    except (ArgumentError, ValueError):
        raise DeploymentConfigurationError(
            "{} must be a valid PostgreSQL connection URL.".format(label)
        ) from None
    if parsed.drivername not in (
        "postgres",
        "postgresql",
        "postgresql+psycopg",
    ):
        raise DeploymentConfigurationError(
            "{} must use PostgreSQL with the psycopg driver.".format(label)
        )
    return parsed


def _validate_supabase_url(value, label, project_ref=None):
    try:
        parsed = urlsplit(value)
        hostname = parsed.hostname
        port = parsed.port
    except ValueError:
        hostname = None
        port = None
        parsed = None
    if parsed is None or parsed.scheme != "https" or not hostname:
        raise DeploymentConfigurationError(
            "{} must be a valid HTTPS Supabase project URL.".format(label)
        )
    if project_ref:
        expected_host = "{}.supabase.co".format(project_ref.lower())
        if (
            hostname.lower() != expected_host
            or parsed.username is not None
            or parsed.password is not None
            or port is not None
            or parsed.path not in ("", "/")
            or parsed.query
            or parsed.fragment
        ):
            raise DeploymentConfigurationError(
                "The staging Supabase URL must be the configured project's HTTPS root URL."
            )


def _validate_staging_postgres_url(value, label, project_ref):
    database = _validate_postgres_url(value, label)
    hostname = (database.host or "").lower()
    username = database.username or ""
    try:
        port = database.port
    except ValueError:
        raise DeploymentConfigurationError(
            "{} must use an approved Supabase PostgreSQL endpoint.".format(label)
        ) from None

    sslmode = database.query.get("sslmode")
    if set(database.query) - {"sslmode"} or sslmode != "verify-full":
        raise DeploymentConfigurationError(
            "{} must specify only sslmode=verify-full.".format(label)
        )

    direct_host = "db.{}.supabase.co".format(project_ref.lower())
    if hostname == direct_host and username.lower() == "postgres":
        if port in (None, 5432, 6543):
            return False

    is_pooler_host = re.fullmatch(
        r"aws-\d+-[a-z0-9]+(?:-[a-z0-9]+)*\.pooler\.supabase\.com",
        hostname,
    )
    project_suffix = ".{}".format(project_ref.lower())
    has_project_qualified_username = username.lower().endswith(project_suffix)
    role_name = (
        username[: -len(project_suffix)]
        if has_project_qualified_username
        else ""
    )
    if (
        is_pooler_host
        and role_name
        and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_$]*", role_name)
        and port in (None, 5432, 6543)
    ):
        return port == 6543

    raise DeploymentConfigurationError(
        "{} must use the configured Supabase project's direct or pooler endpoint."
        .format(label)
    )


def _load_staging_configuration(environ, secrets):
    staging = _get_section(secrets, "staging")
    mode = _first_value(
        environ.get("STOCKSYNC_APP_MODE"),
        staging.get("app_mode"),
    )
    if mode != "cloud":
        raise DeploymentConfigurationError(
            "Staging requires STOCKSYNC_APP_MODE=cloud; local mode is disabled."
        )

    project_ref = _first_value(
        environ.get("STOCKSYNC_STAGING_PROJECT_REF"),
        staging.get("project_ref"),
    )
    database_url = _first_value(
        environ.get("STOCKSYNC_STAGING_DATABASE_URL"),
        staging.get("database_url"),
    )
    supabase_url = _first_value(
        environ.get("STOCKSYNC_STAGING_SUPABASE_URL"),
        staging.get("supabase_url"),
    )
    service_role_key = _first_value(
        environ.get("STOCKSYNC_STAGING_SUPABASE_SERVICE_ROLE_KEY"),
        staging.get("service_role_key"),
    )
    sslrootcert = _first_value(
        environ.get("STOCKSYNC_STAGING_SSLROOTCERT"),
        staging.get("sslrootcert"),
    )
    required = (
        (project_ref, "STOCKSYNC_STAGING_PROJECT_REF"),
        (database_url, "STOCKSYNC_STAGING_DATABASE_URL"),
        (supabase_url, "STOCKSYNC_STAGING_SUPABASE_URL"),
        (
            service_role_key,
            "STOCKSYNC_STAGING_SUPABASE_SERVICE_ROLE_KEY",
        ),
    )
    missing = [name for value, name in required if value is None]
    if missing:
        raise DeploymentConfigurationError(
            "Required staging configuration is missing: {}.".format(
                ", ".join(missing)
            )
        )
    if not re.fullmatch(r"[A-Za-z0-9-]{6,40}", project_ref):
        raise DeploymentConfigurationError(
            "STOCKSYNC_STAGING_PROJECT_REF has an invalid format."
        )

    disable_prepared_statements = _validate_staging_postgres_url(
        database_url,
        "STOCKSYNC_STAGING_DATABASE_URL",
        project_ref,
    )
    _validate_supabase_url(
        supabase_url,
        "STOCKSYNC_STAGING_SUPABASE_URL",
        project_ref,
    )
    if sslrootcert is not None:
        ca_path = Path(sslrootcert).expanduser()
        try:
            ca_is_readable = ca_path.is_file() and os.access(
                str(ca_path), os.R_OK
            )
        except (OSError, ValueError):
            ca_is_readable = False
        if not ca_is_readable:
            raise DeploymentConfigurationError(
                "STOCKSYNC_STAGING_SSLROOTCERT must point to a readable CA certificate file."
            )
        try:
            sslrootcert = str(ca_path.resolve())
        except (OSError, ValueError):
            raise DeploymentConfigurationError(
                "STOCKSYNC_STAGING_SSLROOTCERT must point to a readable CA certificate file."
            ) from None

    return RuntimeConfiguration(
        environment="staging",
        mode="cloud",
        database_url=database_url,
        supabase_url=supabase_url,
        service_role_key=service_role_key,
        project_ref=project_ref,
        sslrootcert=sslrootcert,
        disable_prepared_statements=disable_prepared_statements,
    )


def load_runtime_configuration(environ=None, secrets=None):
    environ = os.environ if environ is None else environ
    secrets = _read_streamlit_secrets() if secrets is None else secrets
    environment_setting = _first_value(environ.get("STOCKSYNC_ENV"))
    is_render_deployment = (
        (_first_value(environ.get("RENDER", "")) or "").lower() == "true"
        or bool(_first_value(environ.get("RENDER_SERVICE_ID")))
    )
    if environment_setting is None and is_render_deployment:
        raise DeploymentConfigurationError(
            "Set STOCKSYNC_ENV explicitly to 'staging' or 'local' on Render."
        )
    environment = environment_setting or "local"
    environment = environment.lower()
    if environment not in ("local", "staging"):
        raise DeploymentConfigurationError(
            "STOCKSYNC_ENV must be either 'local' or 'staging'."
        )
    if environment == "staging":
        return _load_staging_configuration(environ, secrets)

    app_settings = _get_section(secrets, "app")
    database_settings = _get_section(secrets, "database")
    supabase_settings = _get_section(secrets, "supabase")
    mode = _first_value(
        environ.get("STOCKSYNC_APP_MODE"),
        app_settings.get("mode"),
    )
    if mode not in ("local", "cloud"):
        raise DeploymentConfigurationError(
            "Set STOCKSYNC_APP_MODE or [app].mode to 'local' or 'cloud'."
        )

    database_url = _first_value(
        environ.get("DATABASE_URL"),
        secrets.get("DATABASE_URL"),
        database_settings.get("url"),
    )
    supabase_url = _first_value(
        environ.get("SUPABASE_URL"),
        supabase_settings.get("url"),
    )
    service_role_key = _first_value(
        environ.get("SUPABASE_SERVICE_ROLE_KEY"),
        supabase_settings.get("service_role_key"),
    )

    if mode == "cloud":
        if database_url is None:
            raise DeploymentConfigurationError(
                "Cloud mode requires DATABASE_URL or [database].url."
            )
        _validate_postgres_url(database_url, "DATABASE_URL")
        if supabase_url is None:
            raise DeploymentConfigurationError(
                "Cloud mode requires SUPABASE_URL or [supabase].url."
            )
        _validate_supabase_url(supabase_url, "SUPABASE_URL")
        if service_role_key is None:
            raise DeploymentConfigurationError(
                "Cloud mode requires SUPABASE_SERVICE_ROLE_KEY or "
                "[supabase].service_role_key."
            )

    return RuntimeConfiguration(
        environment="local",
        mode=mode,
        database_url=database_url,
        supabase_url=supabase_url,
        service_role_key=service_role_key,
    )


def ensure_local_data_import_allowed(configuration):
    if configuration.environment == "staging":
        raise DeploymentConfigurationError(
            "Importing local user or inventory data is disabled in staging."
        )
