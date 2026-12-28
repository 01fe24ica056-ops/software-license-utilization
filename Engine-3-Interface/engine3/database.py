"""Engine 3 database initialization helper backed by Engine 1 (MySQL)."""

from database.setup_db import create_database


def initialize_engine3_tables():
    """Ensure Engine 1 & Engine 3 MySQL tables exist without altering existing records."""
    create_database()
