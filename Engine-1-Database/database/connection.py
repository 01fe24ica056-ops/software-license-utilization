"""MySQL database connection management for Engine 1."""

import os
from pathlib import Path
from dotenv import load_dotenv
import pymysql
from pymysql.cursors import DictCursor


# Load .env from project root if available
_PROJECT_ROOT = Path(__file__).resolve().parents[2]
_ENV_PATH = _PROJECT_ROOT / ".env"
if _ENV_PATH.exists():
    load_dotenv(_ENV_PATH)


class DatabaseError(Exception):
    """Base database exception raised by Engine 1."""


class DatabaseConnectionError(DatabaseError):
    """Raised when connecting to MySQL fails."""


class DatabaseConstraintError(DatabaseError):
    """Raised when a MySQL integrity, check, or trigger constraint fails."""


def get_db_settings():
    """Read MySQL connection settings from environment variables."""
    port_raw = os.environ.get("DB_PORT", "3306")
    try:
        port = int(port_raw)
    except ValueError as exc:
        raise DatabaseConnectionError("Invalid DB_PORT environment variable.") from exc

    return {
        "host": os.environ.get("DB_HOST", "127.0.0.1"),
        "port": port,
        "user": os.environ.get("DB_USER", "root"),
        "password": os.environ.get("DB_PASSWORD", ""),
        "database": os.environ.get("DB_NAME", "licensehub_db"),
        "charset": "utf8mb4",
    }


def get_server_connection(dict_cursor=False):
    """Connect to the MySQL server without selecting a specific database."""
    settings = get_db_settings()
    cursorclass = DictCursor if dict_cursor else pymysql.cursors.Cursor

    try:
        return pymysql.connect(
            host=settings["host"],
            port=settings["port"],
            user=settings["user"],
            password=settings["password"],
            charset=settings["charset"],
            cursorclass=cursorclass,
            autocommit=False,
        )
    except pymysql.MySQLError as exc:
        raise DatabaseConnectionError(f"Failed to connect to MySQL server: {exc}") from exc


def get_connection(dict_cursor=False):
    """Connect to the configured MySQL application database."""
    settings = get_db_settings()
    cursorclass = DictCursor if dict_cursor else pymysql.cursors.Cursor

    try:
        return pymysql.connect(
            host=settings["host"],
            port=settings["port"],
            user=settings["user"],
            password=settings["password"],
            database=settings["database"],
            charset=settings["charset"],
            cursorclass=cursorclass,
            autocommit=False,
        )
    except pymysql.MySQLError as exc:
        raise DatabaseConnectionError(
            f"Failed to connect to MySQL database '{settings['database']}': {exc}"
        ) from exc


def is_constraint_error(exc):
    """Return True if a PyMySQL error is caused by a constraint or trigger SIGNAL."""
    if isinstance(exc, pymysql.err.IntegrityError):
        return True
    if isinstance(exc, pymysql.err.OperationalError) and exc.args:
        # 1644 = SIGNAL SQLSTATE '45000', 4025 = CONSTRAINT failed (MariaDB), 3819 = CHECK failed (MySQL 8)
        return exc.args[0] in (1644, 3819, 4025)
    return False
