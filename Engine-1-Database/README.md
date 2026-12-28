# Engine 1 – Database (MySQL)

## Purpose
Engine 1 owns the relational database layer for the **Software License Utilization Reporting System (LicenseHub)**. It provides MySQL connectivity, schema creation, triggers, constraints, CRUD operations, and database reporting queries.

## Files
- `database/schema.sql` – Complete MySQL schema (9 tables, constraints, triggers, and indexes).
- `database/connection.py` – Environment-variable-based MySQL connection pool/helper (`PyMySQL`) and custom database exceptions.
- `database/setup_db.py` – Creates the MySQL database and applies `schema.sql`.
- `database/crud.py` – Parameterized CRUD and aggregation functions used by Engine 2 and Engine 3.
- `database/migrate_sqlite_to_mysql.py` – One-time migration utility for legacy SQLite data.
- `database/check_tables.py`, `database/database_summary.py`, `database/inspect_database.py` – Database inspection utilities.
- `database/report_queries.py`, `database/department_report.py`, `database/usage_report.py`, `database/expired_license_report.py` – CLI query utilities.
- `database/test_database.py`, `database/test_constraints.py`, `database/test_allocation.py` – MySQL constraint and trigger verification scripts.

## Environment Variables
Configure credentials in `.env` at the repository root (never hardcode passwords):
```env
DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_NAME=licensehub_db
```

## Setup Command
```powershell
python Engine-1-Database/database/setup_db.py
```
