import os
import threading
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.pool import NullPool

from deployment_config import (
    DeploymentConfigurationError,
    load_runtime_configuration,
)


ROOT = Path(__file__).resolve().parent
LOCAL_DATABASE = ROOT / "backend" / "manuflow.sqlite3"
if os.environ.get("STOCKSYNC_ENV", "").strip().lower() != "staging":
    load_dotenv(ROOT / "backend" / ".env")

_engines = {}
_engines_lock = threading.Lock()


def database_url():
    return load_runtime_configuration().database_url or ""


def app_mode():
    return load_runtime_configuration().mode


def _postgres_url(value):
    url = make_url(value)
    if url.drivername in ("postgres", "postgresql"):
        url = url.set(drivername="postgresql+psycopg")
    elif url.drivername != "postgresql+psycopg":
        raise ValueError("DATABASE_URL must use PostgreSQL with the psycopg driver.")
    return url


def get_engine(path=None, force_postgres=False):
    if force_postgres and path is not None:
        raise ValueError("A local database path cannot be combined with PostgreSQL.")
    if path is not None:
        if os.environ.get("STOCKSYNC_ENV", "").strip().lower() == "staging":
            raise DeploymentConfigurationError(
                "Local SQLite database paths are disabled in staging."
            )
        database_path = Path(path)
        database_path.parent.mkdir(parents=True, exist_ok=True)
        key = ("sqlite", str(database_path.resolve()))
        with _engines_lock:
            engine = _engines.get(key)
            if engine is None:
                engine = _create_sqlite_engine(database_path)
                _engines[key] = engine
        return engine

    configuration = load_runtime_configuration()
    if force_postgres and not configuration.database_url:
        raise DeploymentConfigurationError(
            "PostgreSQL requires a configured database URL."
        )
    use_postgres = (
        configuration.environment == "staging"
        or force_postgres
        or configuration.mode == "cloud"
    )
    if use_postgres:
        url = _postgres_url(configuration.database_url)
        key = ("postgresql", url)
        with _engines_lock:
            engine = _engines.get(key)
            if engine is None:
                connect_args = {"connect_timeout": 10}
                if configuration.environment == "staging":
                    connect_args["sslmode"] = "verify-full"
                    if configuration.sslrootcert:
                        connect_args["sslrootcert"] = configuration.sslrootcert
                    if configuration.disable_prepared_statements:
                        connect_args["prepare_threshold"] = None
                engine = create_engine(
                    url,
                    pool_pre_ping=True,
                    pool_size=5,
                    max_overflow=5,
                    pool_timeout=10,
                    connect_args=connect_args,
                )
                _engines[key] = engine
        return engine

    database_path = LOCAL_DATABASE
    database_path.parent.mkdir(parents=True, exist_ok=True)
    key = ("sqlite", str(database_path.resolve()))
    with _engines_lock:
        engine = _engines.get(key)
        if engine is None:
            engine = _create_sqlite_engine(database_path)
            _engines[key] = engine
    return engine


def _create_sqlite_engine(database_path):
    engine = create_engine(
        "sqlite:///" + str(database_path.resolve()),
        connect_args={"timeout": 10},
        poolclass=NullPool,
    )

    @event.listens_for(engine, "connect")
    def _enable_foreign_keys(connection, _record):
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys = ON")
        cursor.close()

    return engine


def uses_postgres(path=None, force_postgres=False):
    if path is not None:
        return False
    configuration = load_runtime_configuration()
    return bool(
        configuration.database_url
        and (
            configuration.environment == "staging"
            or force_postgres
            or configuration.mode == "cloud"
        )
    )
