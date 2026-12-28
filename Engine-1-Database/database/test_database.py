"""MySQL basic insert & constraint check script (rolls back temporary records)."""

import pymysql
from database.connection import get_connection, is_constraint_error


def run_database_checks():
    connection = get_connection()
    cursor = connection.cursor()
    print("DATABASE TESTING STARTED (MYSQL)")

    try:
        cursor.execute("SAVEPOINT db_test")

        cursor.execute(
            """
            INSERT INTO software_product (product_name, vendor, category, version)
            VALUES (%s, %s, %s, %s)
            """,
            ("Test Office", "Microsoft", "Office", "2024"),
        )
        product_id = cursor.lastrowid
        print("Test 1: Valid product inserted successfully")

        cursor.execute(
            """
            INSERT INTO license (product_id, purchased_qty, purchase_date, expiry_date, cost)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (product_id, 10, "2026-01-01", "2027-01-01", 5000),
        )
        print("Test 2: Valid license inserted successfully")

        try:
            cursor.execute(
                """
                INSERT INTO license (product_id, purchased_qty, purchase_date, expiry_date)
                VALUES (%s, %s, %s, %s)
                """,
                (product_id, -5, "2026-01-01", "2027-01-01"),
            )
            print("Test 3: ERROR - Negative quantity accepted")
        except pymysql.MySQLError as exc:
            if is_constraint_error(exc):
                print("Test 3: Negative quantity rejected successfully")
            else:
                raise

        try:
            cursor.execute(
                """
                INSERT INTO license (product_id, purchased_qty, purchase_date, expiry_date)
                VALUES (%s, %s, %s, %s)
                """,
                (product_id, 5, "2027-01-01", "2026-01-01"),
            )
            print("Test 4: ERROR - Invalid date accepted")
        except pymysql.MySQLError as exc:
            if is_constraint_error(exc):
                print("Test 4: Invalid date rejected successfully")
            else:
                raise

    finally:
        cursor.execute("ROLLBACK TO SAVEPOINT db_test")
        cursor.execute("RELEASE SAVEPOINT db_test")
        connection.close()

    print("DATABASE TESTING COMPLETED")


if __name__ == "__main__":
    run_database_checks()
