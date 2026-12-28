"""Print license utilization summary query from MySQL."""

from database.connection import get_connection


def main():
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT
                    l.license_id,
                    p.product_name,
                    l.purchased_qty,
                    COALESCE(SUM(
                        CASE
                            WHEN a.status = 'Active' THEN a.quantity
                            ELSE 0
                        END
                    ), 0) AS allocated_qty,
                    l.purchased_qty - COALESCE(SUM(
                        CASE
                            WHEN a.status = 'Active' THEN a.quantity
                            ELSE 0
                        END
                    ), 0) AS available_qty
                FROM license l
                JOIN software_product p
                    ON l.product_id = p.product_id
                LEFT JOIN license_assignment a
                    ON l.license_id = a.license_id
                GROUP BY l.license_id, p.product_name, l.purchased_qty
                ORDER BY l.license_id
            """)
            reports = cursor.fetchall()

        print("\nLICENSE ALLOCATION REPORT (MYSQL)")
        print("=" * 75)
        for report in reports:
            print("License ID:", report[0])
            print("Product Name:", report[1])
            print("Purchased Quantity:", report[2])
            print("Allocated Quantity:", report[3])
            print("Available Quantity:", report[4])
            print("-" * 75)
    finally:
        connection.close()


if __name__ == "__main__":
    main()
