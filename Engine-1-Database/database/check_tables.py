"""Check all MySQL tables in the configured database."""

from database.connection import get_connection, get_db_settings


def check_tables():
    db_name = get_db_settings()["database"]
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = %s
                  AND table_type = 'BASE TABLE'
                ORDER BY table_name
                """,
                (db_name,),
            )
            tables = cursor.fetchall()

        print("MYSQL DATABASE TABLES")
        print("-" * 30)
        for (table_name,) in tables:
            print(table_name)
        print("-" * 30)
        print("Total tables:", len(tables))
    finally:
        connection.close()


if __name__ == "__main__":
    check_tables()
