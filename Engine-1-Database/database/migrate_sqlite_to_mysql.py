"""One-time migration utility to copy existing SQLite data into MySQL."""

import sqlite3
from pathlib import Path

from database.connection import get_connection
from database.setup_db import create_database


DEFAULT_SQLITE_PATH = Path(__file__).resolve().parent / "license.db"


def migrate_sqlite_to_mysql(sqlite_path=None):
    """Copy all existing records from the legacy SQLite database into MySQL."""
    db_path = Path(sqlite_path) if sqlite_path else DEFAULT_SQLITE_PATH
    if not db_path.exists():
        print(f"No legacy SQLite database found at {db_path}. Nothing to migrate.")
        return

    # Ensure MySQL schema exists first
    create_database()

    sqlite_conn = sqlite3.connect(db_path)
    sqlite_conn.row_factory = sqlite3.Row
    mysql_conn = get_connection()

    try:
        s_cur = sqlite_conn.cursor()
        m_cur = mysql_conn.cursor()

        # Skip if MySQL already contains data
        m_cur.execute("SELECT COUNT(*) FROM software_product")
        if m_cur.fetchone()[0] > 0:
            print("MySQL database already contains records; skipping duplicate migration.")
            return

        # 1. software_product
        for r in s_cur.execute(
            "SELECT product_id, product_name, vendor, category, version FROM software_product"
        ).fetchall():
            m_cur.execute(
                """
                INSERT INTO software_product (product_id, product_name, vendor, category, version)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (r["product_id"], r["product_name"], r["vendor"], r["category"], r["version"]),
            )

        # 2. software_metadata
        for r in s_cur.execute("SELECT product_id, description FROM software_metadata").fetchall():
            m_cur.execute(
                "INSERT INTO software_metadata (product_id, description) VALUES (%s, %s)",
                (r["product_id"], r["description"]),
            )

        # 3. department
        for r in s_cur.execute("SELECT department_id, department_name FROM department").fetchall():
            m_cur.execute(
                "INSERT INTO department (department_id, department_name) VALUES (%s, %s)",
                (r["department_id"], r["department_name"]),
            )

        # 4. employee
        for r in s_cur.execute(
            "SELECT employee_id, employee_name, email, department_id FROM employee"
        ).fetchall():
            m_cur.execute(
                """
                INSERT INTO employee (employee_id, employee_name, email, department_id)
                VALUES (%s, %s, %s, %s)
                """,
                (r["employee_id"], r["employee_name"], r["email"], r["department_id"]),
            )

        # 5. license
        for r in s_cur.execute(
            "SELECT license_id, product_id, purchased_qty, purchase_date, expiry_date, cost FROM license"
        ).fetchall():
            m_cur.execute(
                """
                INSERT INTO license (license_id, product_id, purchased_qty, purchase_date, expiry_date, cost)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (
                    r["license_id"],
                    r["product_id"],
                    r["purchased_qty"],
                    r["purchase_date"] or None,
                    r["expiry_date"] or None,
                    r["cost"] if r["cost"] is not None else 0,
                ),
            )

        # 6. license_metadata
        for r in s_cur.execute(
            "SELECT license_id, license_type, license_reference, status FROM license_metadata"
        ).fetchall():
            m_cur.execute(
                """
                INSERT INTO license_metadata (license_id, license_type, license_reference, status)
                VALUES (%s, %s, %s, %s)
                """,
                (r["license_id"], r["license_type"], r["license_reference"], r["status"]),
            )

        # 7. license_assignment
        for r in s_cur.execute(
            "SELECT assignment_id, license_id, employee_id, department_id, quantity, status FROM license_assignment"
        ).fetchall():
            m_cur.execute(
                """
                INSERT INTO license_assignment (assignment_id, license_id, employee_id, department_id, quantity, status)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (
                    r["assignment_id"],
                    r["license_id"],
                    r["employee_id"],
                    r["department_id"],
                    r["quantity"],
                    r["status"],
                ),
            )

        # 8. usage_record
        for r in s_cur.execute(
            "SELECT usage_id, assignment_id, usage_count, reporting_period, last_used, licenses_used FROM usage_record"
        ).fetchall():
            m_cur.execute(
                """
                INSERT INTO usage_record (usage_id, assignment_id, usage_count, reporting_period, last_used, licenses_used)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (
                    r["usage_id"],
                    r["assignment_id"],
                    r["usage_count"],
                    r["reporting_period"],
                    r["last_used"] or None,
                    r["licenses_used"],
                ),
            )

        # 9. system_user
        for r in s_cur.execute(
            "SELECT user_id, username, password_hash, role, department_id, is_active, created_at FROM system_user"
        ).fetchall():
            m_cur.execute(
                """
                INSERT INTO system_user (user_id, full_name, username, password_hash, role, department_id, is_active, created_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    r["user_id"],
                    r["username"],
                    r["username"],
                    r["password_hash"],
                    r["role"],
                    r["department_id"],
                    r["is_active"],
                    r["created_at"],
                ),
            )

        mysql_conn.commit()
        print("Legacy SQLite data migrated to MySQL successfully!")
    except Exception:
        mysql_conn.rollback()
        raise
    finally:
        sqlite_conn.close()
        mysql_conn.close()


if __name__ == "__main__":
    migrate_sqlite_to_mysql()
