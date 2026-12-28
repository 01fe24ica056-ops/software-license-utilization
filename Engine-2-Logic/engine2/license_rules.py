"""Business rules for identifying unused and underutilized licenses."""

try:
    from .calculations import calculate_utilization
except ImportError:
    from calculations import calculate_utilization


DEFAULT_UNDERUTILIZATION_THRESHOLD = 50.0


def identify_unused_licenses(records):
    """Return calculated records that have unused licenses (purchased - in_use > 0)."""
    unused_records = []

    for record in records:
        result = calculate_utilization(record)
        if result["unused_licenses"] > 0:
            unused_records.append(result)

    return unused_records


def identify_underutilized_licenses(records, threshold=DEFAULT_UNDERUTILIZATION_THRESHOLD):
    """Return calculated records whose utilization percentage is below threshold (default 50%)."""
    if (
        isinstance(threshold, bool)
        or not isinstance(threshold, (int, float))
        or threshold < 0
        or threshold > 100
    ):
        raise ValueError("Underutilization threshold must be between 0 and 100.")

    underutilized_records = []

    for record in records:
        result = calculate_utilization(record)
        if result["utilization_percentage"] < threshold:
            underutilized_records.append(result)

    return underutilized_records
