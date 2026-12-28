"""Filtering helpers for Engine 2 license reports."""

from datetime import date, datetime

try:
    from .calculations import calculate_utilization
    from .expiry import get_expiry_status
except ImportError:
    from calculations import calculate_utilization
    from expiry import get_expiry_status


def _parse_iso_date(value, label="date"):
    """Parse an optional ISO date string or date/datetime into a date object."""
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        try:
            return date.fromisoformat(value.strip())
        except ValueError as exc:
            raise ValueError(f"Invalid {label} format. Use YYYY-MM-DD.") from exc
    raise ValueError(f"Invalid {label} value.")


def _matches_department(record, target_department):
    """Check if a record belongs to the requested department (single or comma-separated)."""
    target = target_department.strip().lower()
    if not target or target == "all":
        return True

    dept_list = record.get("departments")
    if isinstance(dept_list, (list, tuple, set)):
        return any((d or "").strip().lower() == target for d in dept_list)

    raw_dept = (record.get("department") or "").strip()
    if not raw_dept:
        return False

    tokens = [part.strip().lower() for part in raw_dept.split(",") if part.strip()]
    return target in tokens or raw_dept.lower() == target


def filter_licenses(
    records,
    software_name=None,
    vendor=None,
    department=None,
    min_utilization=None,
    max_utilization=None,
    from_date=None,
    to_date=None,
    expiry_status=None,
):
    """Filter license records by software, vendor, department, utilization range, dates, or expiry status."""
    if min_utilization is not None and (
        isinstance(min_utilization, bool)
        or not isinstance(min_utilization, (int, float))
        or min_utilization < 0
        or min_utilization > 100
    ):
        raise ValueError("Minimum utilization must be between 0 and 100.")

    if max_utilization is not None and (
        isinstance(max_utilization, bool)
        or not isinstance(max_utilization, (int, float))
        or max_utilization < 0
        or max_utilization > 100
    ):
        raise ValueError("Maximum utilization must be between 0 and 100.")

    if (
        min_utilization is not None
        and max_utilization is not None
        and min_utilization > max_utilization
    ):
        raise ValueError("Minimum utilization cannot exceed maximum utilization.")

    parsed_from = _parse_iso_date(from_date, "from_date")
    parsed_to = _parse_iso_date(to_date, "to_date")
    if parsed_from and parsed_to and parsed_from > parsed_to:
        raise ValueError("From Date cannot be later than To Date.")

    filtered_records = []

    for record in records:
        result = calculate_utilization(record)

        if software_name is not None and software_name.strip().lower() not in ("", "all"):
            rec_software = (record.get("software_name") or "").lower()
            if software_name.strip().lower() not in rec_software:
                continue

        if vendor is not None and vendor.strip().lower() not in ("", "all"):
            rec_vendor = (record.get("vendor") or "").lower()
            if vendor.strip().lower() not in rec_vendor:
                continue

        if department is not None and department.strip().lower() not in ("", "all"):
            if not _matches_department(record, department):
                continue

        if min_utilization is not None and result["utilization_percentage"] < min_utilization:
            continue

        if max_utilization is not None and result["utilization_percentage"] > max_utilization:
            continue

        if parsed_from or parsed_to:
            # Filter against purchase_date when available, else expiry_date
            candidate_date = _parse_iso_date(
                record.get("purchase_date") or record.get("expiry_date"),
                "record date",
            )
            if candidate_date is None:
                continue
            if parsed_from and candidate_date < parsed_from:
                continue
            if parsed_to and candidate_date > parsed_to:
                continue

        if expiry_status is not None and expiry_status.strip():
            exp_info = get_expiry_status(record.get("expiry_date"))
            if exp_info["expiry_status"] != expiry_status.strip().lower():
                continue

        updated_record = record.copy()
        updated_record.update(result)
        filtered_records.append(updated_record)

    return filtered_records
