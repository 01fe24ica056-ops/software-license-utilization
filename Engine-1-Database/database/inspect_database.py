"""Inspect all primary tables in MySQL."""

from database.connection import get_connection


QUERIES = {
    "SOFTWARE PRODUCTS": "SELECT * FROM software_product",
    "DEPARTMENTS": "SELECT * FROM department",
    "EMPLOYEES": "SELECT * FROM employee",
    "LICENSE DETAILS": "SELECT * FROM license",
    "LICENSE ASSIGNMENTS": "SELECT * FROM license_assignment",
    "USAGE RECORDS": "SELECT * FROM usage_record",
    "SYSTEM USERS": "SELECT user_id, full_name, username, role, department_id, is_active FROM system_user",
}


def inspect_database():
    connection = get_connection(dict_cursor=True)
    try:
        with connection.cursor() as cursor:
            for title, query in QUERIES.items():
                print("\n" + title)
                print("=" * 60)
                cursor.execute(query)
                records = cursor.fetchall()
                if records:
                    print("Columns:", list(records[0].keys()))
                    for record in records:
                        print(record)
                else:
                    print("No records found.")
    finally:
        connection.close()


if __name__ == "__main__":
    inspect_database()
