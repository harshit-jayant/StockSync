import hashlib
import json
from pathlib import Path

from sqlalchemy import JSON, bindparam, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.exc import SQLAlchemyError

from auth_service import record_inventory_changes_in_transaction
from central_database import get_engine
from cloud_services import ConcurrentUpdateError, validate_state


STATE_ROW_ID = 1
LEGACY_DIGEST_KEY = "legacy_json_sha256"
_STATE_JSON = JSON().with_variant(JSONB(), "postgresql")


class InventoryPersistenceError(RuntimeError):
    pass


class LegacyInventoryConflictError(InventoryPersistenceError):
    pass


def _read_legacy_inventory(path):
    legacy_path = Path(path)
    if not legacy_path.exists():
        return None, None
    try:
        raw_data = legacy_path.read_bytes()
    except OSError as error:
        raise InventoryPersistenceError(
            "The legacy inventory file could not be read; no data was changed."
        ) from error
    return raw_data, hashlib.sha256(raw_data).hexdigest()


def _decode_state(value):
    try:
        decoded = json.loads(value) if isinstance(value, str) else value
        return validate_state(decoded)
    except (TypeError, ValueError, RuntimeError) as error:
        raise InventoryPersistenceError(
            "Saved inventory data is invalid; no data was changed."
        ) from error


def _ensure_local_inventory_schema(connection):
    if connection.dialect.name != "sqlite":
        raise InventoryPersistenceError(
            "Local inventory initialization requires the SQLite database."
        )
    connection.exec_driver_sql(
        """
        CREATE TABLE IF NOT EXISTS inventory_state (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            version INTEGER NOT NULL DEFAULT 1 CHECK (version >= 1),
            data TEXT NOT NULL
        )
        """
    )
    columns = {
        row["name"]
        for row in connection.exec_driver_sql(
            "PRAGMA table_info(inventory_state)"
        ).mappings()
    }
    if "version" not in columns:
        connection.exec_driver_sql(
            "ALTER TABLE inventory_state ADD COLUMN version INTEGER NOT NULL DEFAULT 1"
        )
    connection.exec_driver_sql(
        """
        CREATE TABLE IF NOT EXISTS inventory_metadata (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )
        """
    )


def load_local_inventory_state(legacy_json_path, initial_state, database_path=None):
    legacy_raw, legacy_digest = _read_legacy_inventory(legacy_json_path)
    try:
        with get_engine(database_path).begin() as connection:
            connection.exec_driver_sql("BEGIN IMMEDIATE")
            _ensure_local_inventory_schema(connection)
            row = connection.execute(
                text("SELECT version, data FROM inventory_state WHERE id = :id"),
                {"id": STATE_ROW_ID},
            ).mappings().first()
            marker = connection.execute(
                text(
                    "SELECT value FROM inventory_metadata WHERE key = :key"
                ),
                {"key": LEGACY_DIGEST_KEY},
            ).scalar_one_or_none()

            if row is not None:
                state = _decode_state(row["data"])
                if legacy_raw is not None and legacy_digest != marker:
                    legacy_state = _decode_state(legacy_raw.decode("utf-8"))
                    if legacy_state != state:
                        raise LegacyInventoryConflictError(
                            "SQLite inventory differs from the legacy JSON file. "
                            "Both copies were preserved; reconcile them before continuing."
                        )
                    connection.execute(
                        text(
                            """
                            INSERT INTO inventory_metadata (key, value)
                            VALUES (:key, :value)
                            ON CONFLICT(key) DO UPDATE SET value = excluded.value
                            """
                        ),
                        {"key": LEGACY_DIGEST_KEY, "value": legacy_digest},
                    )
                return state, int(row["version"])

            if legacy_raw is not None:
                state = _decode_state(legacy_raw.decode("utf-8"))
                digest = legacy_digest
            else:
                legacy_table_exists = connection.execute(
                    text(
                        """
                        SELECT 1 FROM sqlite_master
                        WHERE type = 'table' AND name = 'app_state'
                        """
                    )
                ).first()
                legacy_row = None
                if legacy_table_exists:
                    legacy_row = connection.execute(
                        text("SELECT data FROM app_state WHERE id = :id"),
                        {"id": STATE_ROW_ID},
                    ).mappings().first()
                state = (
                    _decode_state(legacy_row["data"])
                    if legacy_row is not None
                    else validate_state(initial_state())
                )
                digest = None

            connection.execute(
                text(
                    """
                    INSERT INTO inventory_state (id, version, data)
                    VALUES (:id, 1, :data)
                    """
                ).bindparams(bindparam("data", type_=_STATE_JSON)),
                {"id": STATE_ROW_ID, "data": state},
            )
            if digest is not None:
                connection.execute(
                    text(
                        "INSERT INTO inventory_metadata (key, value) "
                        "VALUES (:key, :value)"
                    ),
                    {"key": LEGACY_DIGEST_KEY, "value": digest},
                )
            return state, 1
    except InventoryPersistenceError:
        raise
    except SQLAlchemyError as error:
        raise InventoryPersistenceError(
            "Local inventory could not be loaded safely; no inventory data was changed."
        ) from error


def save_inventory_and_audit(
    state, expected_version, actor_id, before, database_path=None
):
    if expected_version is None:
        raise InventoryPersistenceError(
            "The inventory version is missing; reload the app before saving."
        )
    validated_state = validate_state(state)
    engine = get_engine(database_path)
    state_table = (
        "app_state"
        if engine.dialect.name == "postgresql"
        else "inventory_state"
    )
    statement = text(
        """
        UPDATE {}
        SET data = :data, version = version + 1
        WHERE id = :id AND version = :expected_version
        """.format(state_table)
    ).bindparams(bindparam("data", type_=_STATE_JSON))
    try:
        with engine.begin() as connection:
            result = connection.execute(
                statement,
                {
                    "data": validated_state,
                    "id": STATE_ROW_ID,
                    "expected_version": expected_version,
                },
            )
            if result.rowcount != 1:
                raise ConcurrentUpdateError(
                    "The inventory changed while this update was being saved. "
                    "The latest data has been reloaded; please try your change again."
                )
            record_inventory_changes_in_transaction(
                connection, actor_id, before, validated_state
            )
        return expected_version + 1
    except (ConcurrentUpdateError, InventoryPersistenceError):
        raise
    except SQLAlchemyError as error:
        raise InventoryPersistenceError(
            "The inventory and its audit record could not be committed; "
            "neither change was saved."
        ) from error
