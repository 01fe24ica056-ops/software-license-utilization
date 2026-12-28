# Documentation – Software License Utilization Reporting System (LicenseHub)

## Architecture Overview
LicenseHub follows a modular four-engine architecture wired together by `app.py` and `config.py`:

1. **Engine 1 (`Engine-1-Database/`)**: MySQL relational database (`licensehub_db`), schema (`9` tables, `3` triggers, `6` indexes), environment-configured connection pool/helpers, and parameterized CRUD operations.
2. **Engine 2 (`Engine-2-Logic/`)**: Business rules, license utilization formulas, underutilization detection (`< 50%`), expiry tracking (`30`-day warning window), multi-criteria filtering, and report generation.
3. **Engine 3 (`Engine-3-Interface/`)**: Flask web UI, session authentication (`werkzeug.security` password hashing), role-based access control across 4 roles (`Administrator`, `License Manager`, `Department Head`, `Management`), and Excel export.
4. **Engine 4 (`Engine-4-Testing/`)**: Reserved for formal test-case preparation and validation.

## Core Formulas
- `Utilization (%) = (In-use licenses / Purchased licenses) × 100`
- `Unused licenses = Purchased licenses − In-use licenses`
- `Available licenses = Purchased licenses − Assigned licenses`
- `Underutilization threshold = < 50%`
- `License expiry warning period = 30 days`
