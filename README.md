<<<<<<< HEAD
# Software License Utilization Reporting System (LicenseHub)

A centralized web application for tracking software products, license purchases, department/employee allocations, actual usage, utilization rates, expenditure, and upcoming expirations with role-based access control.

## Project Structure
- `app.py` – Integrated Flask application entry point.
- `config.py` – Shared `.env` configuration loader and engine path registration.
- `Engine-1-Database/` – MySQL schema, connection management, CRUD operations, and database utilities.
- `Engine-2-Logic/` – Business logic, utilization/unused/available formulas, underutilization (`< 50%`) and expiry (`30`-day warning) rules, filtering, and reporting.
- `Engine-3-Interface/` – Flask routes, templates, CSS, login/authentication, and role-based access control.
- `Engine-4-Testing/` – Reserved for testing and validation.
- `Documentation/` – System architecture and formula documentation.

## Prerequisites
- Python 3.10+
- MySQL 8.0+ or MariaDB 10.4+ (e.g., XAMPP MySQL)

## Quick Start
1. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
2. Configure environment variables:
   Copy `.env.example` to `.env` and set your MySQL credentials (`DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`).
3. Initialize the MySQL database:
   ```powershell
   python Engine-1-Database/database/setup_db.py
   ```
4. Run the application:
   ```powershell
   python app.py
   ```
5. Open `http://127.0.0.1:5000` in your browser.
   - If no users exist yet, visit `http://127.0.0.1:5000/setup-admin` to create the initial Administrator account.
=======
# software-license-utilization
software-license-utilization
>>>>>>> 3b47cd7af3b35577caea50545d0edbd74da89f67
