import argparse
import json
import sqlite3
from datetime import datetime
from pathlib import Path

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from auth_service import migrate_auth_schema
from central_database import LOCAL_DATABASE, get_engine
from deployment_config import (
    ensure_local_data_import_allowed,
    load_runtime_configuration,
)


def _read_local_auth():
    if not LOCAL_DATABASE.is_file():
        raise RuntimeError("The local authentication database was not found.")
    uri = "file:{}?mode=ro".format(LOCAL_DATABASE.resolve().as_posix())
    with sqlite3.connect(uri, uri=True) as connection:
        connection.row_factory = sqlite3.Row
        tables = {
            row["name"]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        required = {"users", "login_attempts", "audit_logs"}
        if not required.issubset(tables):
            raise RuntimeError("The local authentication schema is incomplete.")
        users = [dict(row) for row in connection.execute("SELECT * FROM users")]
        attempts = [
            dict(row) for row in connection.execute("SELECT * FROM login_attempts")
        ]
        audit_logs = [
            dict(row) for row in connection.execute("SELECT * FROM audit_logs")
        ]
    return users, attempts, audit_logs


def _timestamp(value):
    return datetime.fromisoformat(value) if value else None


def _auth_counts(connection):
    result = {}
    for table in ("users", "login_attempts", "audit_logs"):
        result[table] = connection.execute(
            text("SELECT COUNT(*) FROM {}".format(table))
        ).scalar_one()
    return result


def migrate_auth_data():
    configuration = load_runtime_configuration()
    ensure_local_data_import_allowed(configuration)
    if not configuration.database_url:
        raise RuntimeError("DATABASE_URL is not configured.")
    users, attempts, audit_logs = _read_local_auth()
    if not users:
        raise RuntimeError("The local authentication database contains no users.")

    migrate_auth_schema(force_postgres=True)
    with get_engine(force_postgres=True).begin() as connection:
        existing = _auth_counts(connection)
        if any(existing.values()):
            raise RuntimeError(
                "The PostgreSQL auth tables are not empty; migration stopped without importing."
            )

        connection.execute(
            text(
                """
                INSERT INTO users
                    (id, full_name, email, password_hash, role, is_active,
                     must_change_password, created_at, updated_at, last_login)
                VALUES
                    (:id, :full_name, :email, :password_hash, :role, :is_active,
                     :must_change_password, :created_at, :updated_at, :last_login)
                """
            ),
            [
                {
                    **user,
                    "is_active": bool(user["is_active"]),
                    "must_change_password": bool(user["must_change_password"]),
                    "created_at": _timestamp(user["created_at"]),
                    "updated_at": _timestamp(user["updated_at"]),
                    "last_login": _timestamp(user["last_login"]),
                }
                for user in users
            ],
        )
        if attempts:
            connection.execute(
                text(
                    """
                    INSERT INTO login_attempts
                        (email, failed_attempts, locked_until, updated_at)
                    VALUES
                        (:email, :failed_attempts, :locked_until, :updated_at)
                    """
                ),
                [
                    {
                        **attempt,
                        "locked_until": _timestamp(attempt["locked_until"]),
                        "updated_at": _timestamp(attempt["updated_at"]),
                    }
                    for attempt in attempts
                ],
            )
        if audit_logs:
            connection.execute(
                text(
                    """
                    INSERT INTO audit_logs
                        (id, actor_id, actor_email, action, affected_type,
                         affected_id, details, created_at)
                    VALUES
                        (:id, :actor_id, :actor_email, :action, :affected_type,
                         :affected_id, CAST(:details AS JSONB), :created_at)
                    """
                ),
                [
                    {
                        **log,
                        "details": json.dumps(
                            json.loads(log["details"]),
                            ensure_ascii=False,
                            allow_nan=False,
                        ),
                        "created_at": _timestamp(log["created_at"]),
                    }
                    for log in audit_logs
                ],
            )

        connection.execute(
            text(
                """
                SELECT setval(
                    pg_get_serial_sequence('users', 'id'),
                    COALESCE(MAX(id), 1),
                    COUNT(*) > 0
                )
                FROM users
                """
            )
        )
        connection.execute(
            text(
                """
                SELECT setval(
                    pg_get_serial_sequence('audit_logs', 'id'),
                    COALESCE(MAX(id), 1),
                    COUNT(*) > 0
                )
                FROM audit_logs
                """
            )
        )
        migrated = _auth_counts(connection)
        expected = {
            "users": len(users),
            "login_attempts": len(attempts),
            "audit_logs": len(audit_logs),
        }
        if migrated != expected:
            raise RuntimeError(
                "PostgreSQL record counts did not match; the transaction was rolled back."
            )
    return expected


def main():
    parser = argparse.ArgumentParser(
        description="Copy local authentication and audit data to PostgreSQL."
    )
    parser.add_argument(
        "--confirm-auth-upload",
        action="store_true",
        help="Confirm copying local user hashes, login attempts, and audit records.",
    )
    args = parser.parse_args()
    if not args.confirm_auth_upload:
        parser.error(
            "This command copies authentication data. Review the destination, then rerun "
            "with --confirm-auth-upload to confirm."
        )
    try:
        counts = migrate_auth_data()
    except RuntimeError as error:
        parser.error(str(error))
    except SQLAlchemyError:
        parser.error(
            "The PostgreSQL migration failed. No source SQLite data was changed; "
            "check the database configuration and table state."
        )
    print(
        "Authentication data copied and verified: "
        "{} users, {} login-attempt records, {} audit records.".format(
            counts["users"], counts["login_attempts"], counts["audit_logs"]
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
