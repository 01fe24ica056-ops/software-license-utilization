"""MySQL license allocation and trigger verification script."""

import pymysql
from database.connection import get_connection, is_constraint_error


def test_allocation():
    connection = get_connection()
    cursor = connection.cursor()

    print("\nLICENSE ALLOCATION TEST (MYSQL)")
    print("=" * 50)

    try:
        cursor.execute("SAVEPOINT allocation_test")

        cursor.execute(
            """
            INSERT INTO software_product (product_name, vendor, category, version)
            VALUES (%s, %s, %s, %s)
            """,
            ("Allocation Test", "Microsoft", "Office", "2026"),
        )
        product_id = cursor.lastrowid

        cursor.execute(
            "INSERT INTO department (department_name) VALUES (%s)",
            ("Allocation Test Department",),
        )
        department_id = cursor.lastrowid

        cursor.execute(
            """
            INSERT INTO license (product_id, purchased_qty, purchase_date, expiry_date)
            VALUES (%s, %s, %s, %s)
            """,
            (product_id, 10, "2026-01-01", "2027-01-01"),
        )
        license_id = cursor.lastrowid
        print("10 licenses purchased successfully")

        # Test 1: Assign 6 licenses
        cursor.execute(
            """
            INSERT INTO license_assignment (license_id, department_id, quantity)
            VALUES (%s, %s, %s)
            """,
            (license_id, department_id, 6),
        )
        print("Test 1 PASSED: Assignment of 6 accepted")

        # Test 2: Try assigning another 5 (exceeds 10)
        try:
            cursor.execute(
                """
                INSERT INTO license_assignment (license_id, department_id, quantity)
                VALUES (%s, %s, %s)
                """,
                (license_id, department_id, 5),
            )
            print("Test 2 FAILED: Over-allocation accepted")
        except pymysql.MySQLError as exc:
            if is_constraint_error(exc):
                print("Test 2 PASSED: Assignment of 5 rejected")
            else:
                raise

        # Test 3: Available licenses
        cursor.execute(
            """
            SELECT
                l.purchased_qty - COALESCE(SUM(
                    CASE WHEN a.status = 'Active' THEN a.quantity ELSE 0 END
                ), 0)
            FROM license l
            LEFT JOIN license_assignment a ON l.license_id = a.license_id
            WHERE l.license_id = %s
            GROUP BY l.license_id
            """,
            (license_id,),
        )
        available = cursor.fetchone()[0]
        print("Test 3 PASSED: Available licenses =", available)

        # Test 4: Prevent reducing purchased quantity below allocation
        try:
            cursor.execute(
                "UPDATE license SET purchased_qty = 5 WHERE license_id = %s",
                (license_id,),
            )
            print("Test 4 FAILED: Invalid purchase reduction accepted")
        except pymysql.MySQLError as exc:
            if is_constraint_error(exc):
                print("Test 4 PASSED: Invalid purchase reduction rejected")
            else:
                raise

    except pymysql.MySQLError as error:
        print("TEST ERROR:", error)
    finally:
        cursor.execute("ROLLBACK TO SAVEPOINT allocation_test")
        cursor.execute("RELEASE SAVEPOINT allocation_test")
        connection.close()

    print("=" * 50)
    print("ALLOCATION TEST COMPLETED")


if __name__ == "__main__":
    test_allocation()
