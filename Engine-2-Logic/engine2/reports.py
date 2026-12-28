"""Report generation and dashboard summary calculations for Engine 2."""

try:
    from .calculations import calculate_utilization
    from .license_rules import (
        DEFAULT_UNDERUTILIZATION_THRESHOLD,
        identify_unused_licenses,
        identify_underutilized_licenses,
    )
    from .expiry import DEFAULT_EXPIRY_WARNING_DAYS, get_expiry_status
    from .filters import filter_licenses
except ImportError:
    from calculations import calculate_utilization
    from license_rules import (
        DEFAULT_UNDERUTILIZATION_THRESHOLD,
        identify_unused_licenses,
        identify_underutilized_licenses,
    )
    from expiry import DEFAULT_EXPIRY_WARNING_DAYS, get_expiry_status
    from filters import filter_licenses


def generate_report(
    records,
    filters=None,
    as_of=None,
    warning_days=DEFAULT_EXPIRY_WARNING_DAYS,
    underutilized_threshold=DEFAULT_UNDERUTILIZATION_THRESHOLD,
):
    """Generate complete utilization, unused/underutilized, expiry, and expenditure reports."""
    if filters:
        selected_records = filter_licenses(records, **filters)
    else:
        selected_records = [record.copy() for record in records]

    report_records = []

    for record in selected_records:
        result = calculate_utilization(record)
        expiry_result = get_expiry_status(
            record.get("expiry_date"),
            as_of=as_of,
            warning_days=warning_days,
        )

        updated_record = record.copy()
        updated_record.update(result)
        updated_record.update(expiry_result)
        updated_record["is_unused"] = result["unused_licenses"] > 0
        updated_record["is_underutilized"] = (
            result["utilization_percentage"] < underutilized_threshold
        )
        report_records.append(updated_record)

    total_purchased = sum(item["quantity_purchased"] for item in report_records)
    total_assigned = sum(item["quantity_assigned"] for item in report_records)
    total_in_use = sum(item["quantity_in_use"] for item in report_records)
    total_unused = total_purchased - total_in_use
    total_available = total_purchased - total_assigned
    total_expenditure = round(sum(item.get("cost", 0.0) for item in report_records), 2)

    overall_utilization = (
        (total_in_use / total_purchased) * 100
        if total_purchased > 0
        else 0.0
    )

    unused_records = identify_unused_licenses(report_records)
    underutilized_records = identify_underutilized_licenses(
        report_records,
        threshold=underutilized_threshold,
    )
    unused_and_underutilized = [
        item for item in report_records
        if item["is_unused"] or item["is_underutilized"]
    ]

    summary = {
        "total_licenses": len(report_records),
        "total_purchased": total_purchased,
        "total_assigned": total_assigned,
        "total_in_use": total_in_use,
        "total_unused": total_unused,
        "total_available": total_available,
        "overall_utilization_percentage": round(overall_utilization, 2),
        "unused_license_count": len(unused_records),
        "underutilized_license_count": len(underutilized_records),
        "expired_license_count": sum(
            1 for item in report_records if item["expiry_status"] == "expired"
        ),
        "expiring_soon_license_count": sum(
            1 for item in report_records if item["expiry_status"] == "expiring_soon"
        ),
        "active_license_count": sum(
            1 for item in report_records if item["expiry_status"] == "active"
        ),
        "total_expenditure": total_expenditure,
    }

    return {
        "summary": summary,
        "records": report_records,
        "unused_and_underutilized": unused_and_underutilized,
    }


def get_dashboard_summary(
    records,
    as_of=None,
    warning_days=DEFAULT_EXPIRY_WARNING_DAYS,
    underutilized_threshold=DEFAULT_UNDERUTILIZATION_THRESHOLD,
):
    """Return only the aggregated summary metrics for dashboard display."""
    report = generate_report(
        records,
        as_of=as_of,
        warning_days=warning_days,
        underutilized_threshold=underutilized_threshold,
    )
    return report["summary"]
