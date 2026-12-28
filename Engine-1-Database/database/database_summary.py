"""Print record counts for all MySQL tables."""

from database.connection import get_connection


TABLES = [
    "software_product",
    "software_metadata",
    "department",
    "employee",
    "license",
    "license_metadata",
    "license_assignment",
    "usage_record",
    "system_user",
]


def print_summary():
    connection = get_connection()
    try:
        print("\nDATABASE SUMMARY REPORT (MYSQL)")
        print("=" * 50)
        with connection.cursor() as cursor:
            for table in TABLES:
                cursor.execute(f"SELECT COUNT(*) FROM `{table}`")
                count = cursor.fetchone()[0]
                print(f"{table}: {count} records")
        print("=" * 50)
        print("Total database tables:", len(TABLES))
    finally:
        connection.close()


if __name__ == "__main__":
    print_summary()
