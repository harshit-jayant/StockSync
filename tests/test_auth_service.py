import tempfile
import unittest
from pathlib import Path

from auth_service import (
    AuthenticationError,
    AuthorizationError,
    LoginLockedError,
    authenticate_user,
    change_password,
    create_employee,
    create_initial_admin,
    get_active_user,
    list_audit_logs,
    list_stock_history,
    list_users,
    migrate_auth_schema,
    record_inventory_changes,
    reset_employee_password,
    set_employee_active,
)


class AuthServiceTests(unittest.TestCase):
    def setUp(self):
        self.temp_directory = tempfile.TemporaryDirectory()
        self.database = Path(self.temp_directory.name) / "auth.sqlite3"
        migrate_auth_schema(self.database)
        self.admin = create_initial_admin(
            "StockSync Owner", "owner@example.com", "Owner-password-2026!", self.database
        )

    def tearDown(self):
        self.temp_directory.cleanup()

    def test_password_authentication_returns_only_safe_user_fields(self):
        user = authenticate_user(
            "OWNER@example.com", "Owner-password-2026!", self.database
        )

        self.assertEqual(user["role"], "ADMIN")
        self.assertNotIn("password_hash", user)
        self.assertEqual(user["email"], "owner@example.com")

    def test_employee_role_is_fixed_and_cannot_use_admin_user_management(self):
        employee, temporary_password = create_employee(
            self.admin["id"],
            "Factory Employee",
            "employee@example.com",
            self.database,
        )

        self.assertEqual(employee["role"], "EMPLOYEE")
        self.assertTrue(employee["must_change_password"])
        self.assertNotIn("password_hash", employee)
        self.assertEqual(
            authenticate_user("employee@example.com", temporary_password, self.database)[
                "id"
            ],
            employee["id"],
        )
        with self.assertRaises(AuthorizationError):
            create_employee(
                employee["id"], "Another Employee", "other@example.com", self.database
            )
        with self.assertRaises(AuthorizationError):
            list_users(employee["id"], self.database)

    def test_invalid_and_inactive_accounts_are_rejected(self):
        employee, temporary_password = create_employee(
            self.admin["id"], "Inactive Employee", "inactive@example.com", self.database
        )
        self.assertIsNone(
            authenticate_user("owner@example.com", "wrong password", self.database)
        )
        set_employee_active(self.admin["id"], employee["id"], False, self.database)

        self.assertIsNone(
            authenticate_user("inactive@example.com", temporary_password, self.database)
        )
        self.assertIsNone(get_active_user(employee["id"], self.database))

    def test_repeated_bad_passwords_trigger_account_lockout(self):
        for _ in range(5):
            self.assertIsNone(
                authenticate_user("owner@example.com", "incorrect password", self.database)
            )

        with self.assertRaises(LoginLockedError):
            authenticate_user(
                "owner@example.com", "Owner-password-2026!", self.database
            )

    def test_forced_password_reset_and_change_use_hashed_credentials(self):
        employee, _ = create_employee(
            self.admin["id"], "Reset Employee", "reset@example.com", self.database
        )
        temporary_password = reset_employee_password(
            self.admin["id"], employee["id"], self.database
        )
        signed_in = authenticate_user(
            "reset@example.com", temporary_password, self.database
        )
        self.assertTrue(signed_in["must_change_password"])

        change_password(
            employee["id"],
            temporary_password,
            "A-new-employee-password!",
            self.database,
        )
        signed_in = authenticate_user(
            "reset@example.com", "A-new-employee-password!", self.database
        )
        self.assertFalse(signed_in["must_change_password"])

    def test_inventory_audit_is_admin_only_and_stock_history_is_read_only(self):
        employee, _ = create_employee(
            self.admin["id"], "History Employee", "history@example.com", self.database
        )
        before = {
            "products": [{"id": 5, "name": "Capacitor", "stock": 10}],
            "materials": [],
            "orders": [],
            "expenses": [],
        }
        after = {
            "products": [{"id": 5, "name": "Capacitor", "stock": 14}],
            "materials": [],
            "orders": [],
            "expenses": [],
        }
        record_inventory_changes(self.admin["id"], before, after, self.database)

        history = list_stock_history(employee["id"], path=self.database)
        logs = list_audit_logs(self.admin["id"], path=self.database)
        self.assertEqual(history[0]["details"], {"before": 10, "after": 14})
        self.assertIn("product_updated", [log["action"] for log in logs])
        with self.assertRaises(AuthorizationError):
            record_inventory_changes(employee["id"], before, after, self.database)
        with self.assertRaises(AuthorizationError):
            list_audit_logs(employee["id"], path=self.database)

    def test_password_and_account_inputs_are_validated(self):
        with self.assertRaises(AuthenticationError):
            create_initial_admin(
                "Another Owner", "owner2@example.com", "short", self.database
            )
        with self.assertRaises(AuthenticationError):
            create_employee(
                self.admin["id"], "Duplicate", "OWNER@example.com", self.database
            )


if __name__ == "__main__":
    unittest.main()
