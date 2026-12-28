"""License expiry status and 30-day warning tracking for Engine 2."""

from datetime import date, datetime


DEFAULT_EXPIRY_WARNING_DAYS = 30

EXPIRY_STATUS_LABELS = {
    "expired": "Expired",
    "expiring_soon": "Expiring Soon",
    "active": "Active",
    "no_expiry": "No Expiry",
}


def get_expiry_status(expiry_date, as_of=None, warning_days=DEFAULT_EXPIRY_WARNING_DAYS):
    """Evaluate license expiry status and remaining days (30-day default warning period)."""
    if as_of is None:
        as_of = date.today()

    if (
        isinstance(warning_days, bool)
        or not isinstance(warning_days, int)
        or warning_days < 0
    ):
        raise ValueError("Warning days must be a non-negative integer.")

    # Handle missing or blank expiry dates
    if expiry_date is None or (isinstance(expiry_date, str) and not expiry_date.strip()):
        return {
            "expiry_status": "no_expiry",
            "expiry_label": EXPIRY_STATUS_LABELS["no_expiry"],
            "days_to_expiry": None,
        }

    if isinstance(expiry_date, str):
        try:
            expiry_date = date.fromisoformat(expiry_date.strip())
        except ValueError as exc:
            raise ValueError("Invalid expiry date format.") from exc
    elif isinstance(expiry_date, datetime):
        expiry_date = expiry_date.date()
    elif not isinstance(expiry_date, date):
        raise ValueError("Invalid expiry date format.")

    if isinstance(as_of, str):
        try:
            as_of = date.fromisoformat(as_of.strip())
        except ValueError as exc:
            raise ValueError("Reference date must be a valid date.") from exc
    elif isinstance(as_of, datetime):
        as_of = as_of.date()

    if not isinstance(as_of, date):
        raise ValueError("Reference date must be a valid date.")

    days_remaining = (expiry_date - as_of).days

    if days_remaining < 0:
        status = "expired"
    elif days_remaining <= warning_days:
        status = "expiring_soon"
    else:
        status = "active"

    return {
        "expiry_status": status,
        "expiry_label": EXPIRY_STATUS_LABELS[status],
        "days_to_expiry": days_remaining,
    }


def track_expirations(records, as_of=None, warning_days=DEFAULT_EXPIRY_WARNING_DAYS):
    """Annotate a list of license records with expiry status and days remaining."""
    expiry_records = []

    for record in records:
        expiry_result = get_expiry_status(
            record.get("expiry_date"),
            as_of=as_of,
            warning_days=warning_days,
        )
        updated_record = record.copy()
        updated_record.update(expiry_result)
        expiry_records.append(updated_record)

    return expiry_records
