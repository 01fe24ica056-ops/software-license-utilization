# Engine 2 – Business Logic, Rules & Calculations

## Purpose
Engine 2 implements the core business rules, calculations, data structures, expiry tracking, filtering, and report generation for **LicenseHub**.

## Preserved Project Formulas & Thresholds
1. **Utilization (%)** = `(In-use licenses / Purchased licenses) × 100`
2. **Unused licenses** = `Purchased licenses − In-use licenses`
3. **Available licenses** = `Purchased licenses − Assigned licenses`
4. **Underutilization threshold** = `< 50%`
5. **License expiry warning period** = `30 days` (`0 <= days_to_expiry <= 30`)

## Files
- `engine2/calculations.py` – Utilization, unused, available, cost-per-license calculations and input validation.
- `engine2/license_rules.py` – Unused and underutilized (`< 50%`) identification rules.
- `engine2/expiry.py` – Expiry classification (`expired`, `expiring_soon`, `active`, `no_expiry`) and tracking.
- `engine2/filters.py` – Multi-criteria filtering (software, vendor, department, utilization range, date range, expiry status).
- `engine2/reports.py` – Consolidated report and dashboard summary generator.
- `engine2/database_adapter.py` – Adapter retrieving live license records from Engine 1 (MySQL).
- `engine2/test_*.py` – Existing standalone Engine 2 calculation and validation verification scripts.
