"""MySQL integrity constraint verification script."""

import pymysql
from database.connection import get_connection, is_constraint_error


def test_constraints():
    connection = get_connection()
    cursor = connection.cursor()

    print("\nDATABASE DATA INTEGRITY TEST (MYSQL)")
    print("=" * 50)

    try:
        cursor.execute("SAVEPOINT integrity_test")

        cursor.execute(
            "INSERT INTO department (department_name) VALUES ('Integrity Test Department')"
        )
        department_id = cursor.lastrowid

        cursor.execute(
            """
            INSERT INTO software_product (product_name, vendor, category, version)
            VALUES ('Integrity Test Software', 'Test Vendor', 'Testing', '1.0')
            """
        )
        product_id = cursor.lastrowid

        cursor.execute(
            """
            INSERT INTO license (product_id, purchased_qty, purchase_date, expiry_date)
            VALUES (%s, 2, '2026-01-01', '2027-01-01')
            """,
            (product_id,),
        )
        license_id = cursor.lastrowid

        # Test 1: Negative purchased quantity
        try:
            cursor.execute(
                "INSERT INTO license (product_id, purchased_qty) VALUES (%s, -5)",
                (product_id,),
            )
            print("Test 1 FAILED: Negative quantity accepted")
        except pymysql.MySQLError as exc:
            if is_constraint_error(exc):
                print("Test 1 PASSED: Negative quantity rejected")
            else:
                raise

        # Test 2: Zero assignment quantity
        try:
            cursor.execute(
                """
                INSERT INTO license_assignment (license_id, department_id, quantity)
                VALUES (%s, %s, 0)
                """,
                (license_id, department_id),
            )
            print("Test 2 FAILED: Zero assignment accepted")
        except pymysql.MySQLError as exc:
            if is_constraint_error(exc):
                print("Test 2 PASSED: Zero assignment rejected")
            else:
                raise

        # Test 3: Duplicate department name
        try:
            cursor.execute(
                "INSERT INTO department (department_name) VALUES ('Integrity Test Department')"
            )
            print("Test 3 FAILED: Duplicate department accepted")
        except pymysql.MySQLError as exc:
            if is_constraint_error(exc):
                print("Test 3 PASSED: Duplicate department rejected")
            else:
                raise

        # Test 4: Over-allocation
        try:
            cursor.execute(
                """
                INSERT INTO license_assignment (license_id, department_id, quantity)
                VALUES (%s, %s, 3)
                """,
                (license_id, department_id),
            )
            print("Test 4 FAILED: Over-allocation accepted")
        except pymysql.MySQLError as exc:
            if is_constraint_error(exc):
                print("Test 4 PASSED: Over-allocation rejected")
            else:
                raise

    except pymysql.MySQLError as error:
        print("TEST ERROR:", error)
    finally:
        cursor.execute("ROLLBACK TO SAVEPOINT integrity_test")
        cursor.execute("RELEASE SAVEPOINT integrity_test")
        connection.close()

    print("=" * 50)
    print("DATABASE INTEGRITY TEST COMPLETED")


if __name__ == "__main__":
    test_constraints()
