"""Initialize the MySQL database, tables, triggers, and indexes from schema.sql."""

from pathlib import Path
import sys
import pymysql

_ENGINE_1_ROOT = Path(__file__).resolve().parents[1]
if str(_ENGINE_1_ROOT) not in sys.path:
    sys.path.insert(0, str(_ENGINE_1_ROOT))

from database.connection import (
    get_connection,
    get_db_settings,
    get_server_connection,
)


def _split_sql_statements(sql_text):
    """Parse schema.sql including DELIMITER blocks for triggers."""
    statements = []
    delimiter = ";"
    buffer = []

    for raw_line in sql_text.splitlines():
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("--"):
            continue

        if stripped.upper().startswith("DELIMITER "):
            delimiter = stripped.split(None, 1)[1].strip()
            continue

        buffer.append(raw_line)
        joined = "\n".join(buffer).rstrip()
        if joined.endswith(delimiter):
            statement = joined[: -len(delimiter)].strip()
            if statement:
                statements.append(statement)
            buffer = []

    leftover = "\n".join(buffer).strip()
    if leftover:
        statements.append(leftover)

    return statements


def create_database():
    """Create the MySQL database if missing and apply schema.sql."""
    settings = get_db_settings()
    db_name = settings["database"]
    schema_path = Path(__file__).resolve().parent / "schema.sql"

    with open(schema_path, "r", encoding="utf-8") as file:
        sql_code = file.read()

    # Step 1: Ensure database exists
    server_conn = get_server_connection()
    try:
        with server_conn.cursor() as cursor:
            cursor.execute(
                f"CREATE DATABASE IF NOT EXISTS `{db_name}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
        server_conn.commit()
    finally:
        server_conn.close()

    # Step 2: Apply tables, triggers, and indexes
    connection = get_connection()
    try:
        statements = _split_sql_statements(sql_code)
        with connection.cursor() as cursor:
            for statement in statements:
                try:
                    cursor.execute(statement)
                except pymysql.err.OperationalError as exc:
                    # 1061 = Duplicate key name (for CREATE INDEX idempotency)
                    if exc.args and exc.args[0] == 1061:
                        continue
                    raise
        connection.commit()
        print(f"MySQL database '{db_name}' created/verified successfully!")
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

    from database.seed_users import seed_role_users
    seed_role_users()


if __name__ == "__main__":
    create_database()
