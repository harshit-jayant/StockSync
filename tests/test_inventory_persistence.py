import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from sqlalchemy import text

from auth_service import (
    AuthorizationError,
    create_employee,
    create_initial_admin,
    list_audit_logs,
    migrate_auth_schema,
)
from central_database import get_engine
from cloud_services import ConcurrentUpdateError
from inventory_persistence import (
    LegacyInventoryConflictError,
    load_local_inventory_state,
    save_inventory_and_audit,
)


class InventoryPersistenceTests(unittest.TestCase):
    def setUp(self):
        self.temp_directory = tempfile.TemporaryDirectory()
        root = Path(self.temp_directory.name)
        self.database = root / "manuflow.sqlite3"
        self.legacy_json = root / "inventory_data.json"
        migrate_auth_schema(self.database)
        self.admin = create_initial_admin(
            "StockSync Owner",
            "owner@example.com",
            "Owner-password-2026!",
            self.database,
        )
        self.before = {
            "products": [{"id": 1, "name": "Capacitor", "stock": 10}],
            "materials": [],
            "orders": [],
            "expenses": [],
        }
        self.legacy_json.write_text(json.dumps(self.before), encoding="utf-8")
        self.legacy_sqlite_state = {
            "products": [{"id": 99, "name": "Legacy SQLite copy", "stock": 1}],
            "materials": [],
            "orders": [],
            "expenses": [],
        }
        with get_engine(self.database).begin() as connection:
            connection.exec_driver_sql(
                "CREATE TABLE app_state "
                "(id INTEGER PRIMARY KEY CHECK (id = 1), data TEXT NOT NULL)"
            )
            connection.execute(
                text("INSERT INTO app_state (id, data) VALUES (1, :data)"),
                {"data": json.dumps(self.legacy_sqlite_state)},
            )
        self.state, self.version = load_local_inventory_state(
            self.legacy_json, self._initial_state, self.database
        )

    def tearDown(self):
        self.temp_directory.cleanup()

    def _initial_state(self):
        return copy.deepcopy(self.before)

    def _updated_state(self):
        state = copy.deepcopy(self.before)
        state["products"][0]["name"] = "Updated Capacitor"
        return state

    def _read_state(self):
        state, version = load_local_inventory_state(
            self.legacy_json, self._initial_state, self.database
        )
        return state, version

    def test_inventory_and_exactly_one_audit_event_commit_together(self):
        updated = self._updated_state()

        version = save_inventory_and_audit(
            updated, self.version, self.admin["id"], self.before, self.database
        )

        state, current_version = self._read_state()
        logs = list_audit_logs(self.admin["id"], path=self.database)
        self.assertEqual(version, 2)
        self.assertEqual(current_version, 2)
        self.assertEqual(state, updated)
        self.assertEqual(len(logs), 1)
        self.assertEqual(logs[0]["action"], "product_updated")

    def test_audit_failure_rolls_back_inventory_update(self):
        updated = self._updated_state()

        with patch(
            "inventory_persistence.record_inventory_changes_in_transaction",
            side_effect=RuntimeError("simulated audit failure"),
        ):
            with self.assertRaisesRegex(RuntimeError, "simulated audit failure"):
                save_inventory_and_audit(
                    updated,
                    self.version,
                    self.admin["id"],
                    self.before,
                    self.database,
                )

        state, version = self._read_state()
        self.assertEqual(state, self.before)
        self.assertEqual(version, self.version)
        self.assertEqual(list_audit_logs(self.admin["id"], path=self.database), [])

    def test_failed_inventory_save_does_not_create_audit_event(self):
        updated = self._updated_state()

        with self.assertRaises(ConcurrentUpdateError):
            save_inventory_and_audit(
                updated, self.version + 1, self.admin["id"], self.before, self.database
            )

        state, version = self._read_state()
        self.assertEqual(state, self.before)
        self.assertEqual(version, self.version)
        self.assertEqual(list_audit_logs(self.admin["id"], path=self.database), [])

    def test_employee_cannot_commit_inventory_or_audit_changes(self):
        employee, _password = create_employee(
            self.admin["id"],
            "Factory Employee",
            "employee@example.com",
            self.database,
        )
        logs_before = list_audit_logs(self.admin["id"], path=self.database)

        with self.assertRaises(AuthorizationError):
            save_inventory_and_audit(
                self._updated_state(),
                self.version,
                employee["id"],
                self.before,
                self.database,
            )

        state, version = self._read_state()
        self.assertEqual(state, self.before)
        self.assertEqual(version, self.version)
        self.assertEqual(
            list_audit_logs(self.admin["id"], path=self.database), logs_before
        )

    def test_json_import_is_idempotent_and_conflicts_are_preserved(self):
        imported, version = self._read_state()
        self.assertEqual(imported, self.before)
        self.assertEqual(version, self.version)

        conflicting = self._updated_state()
        self.legacy_json.write_text(json.dumps(conflicting), encoding="utf-8")
        with self.assertRaises(LegacyInventoryConflictError):
            load_local_inventory_state(
                self.legacy_json, self._initial_state, self.database
            )

        self.legacy_json.write_text(json.dumps(self.before), encoding="utf-8")
        state, current_version = self._read_state()
        self.assertEqual(state, self.before)
        self.assertEqual(current_version, self.version)

        with get_engine(self.database).connect() as connection:
            legacy_data = connection.execute(
                text("SELECT data FROM app_state WHERE id = 1")
            ).scalar_one()
        self.assertEqual(json.loads(legacy_data), self.legacy_sqlite_state)

    def test_missing_json_copies_legacy_sqlite_state_without_overwriting_it(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            database = root / "legacy.sqlite3"
            legacy_json = root / "missing-inventory.json"
            with get_engine(database).begin() as connection:
                connection.exec_driver_sql(
                    "CREATE TABLE app_state "
                    "(id INTEGER PRIMARY KEY CHECK (id = 1), data TEXT NOT NULL)"
                )
                connection.execute(
                    text("INSERT INTO app_state (id, data) VALUES (1, :data)"),
                    {"data": json.dumps(self.legacy_sqlite_state)},
                )

            state, version = load_local_inventory_state(
                legacy_json, self._initial_state, database
            )
            with get_engine(database).connect() as connection:
                legacy_data = connection.execute(
                    text("SELECT data FROM app_state WHERE id = 1")
                ).scalar_one()

            self.assertEqual(state, self.legacy_sqlite_state)
            self.assertEqual(version, 1)
            self.assertEqual(json.loads(legacy_data), self.legacy_sqlite_state)


if __name__ == "__main__":
    unittest.main()
