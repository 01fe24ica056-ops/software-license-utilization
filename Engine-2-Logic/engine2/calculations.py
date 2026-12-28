"""Core license utilization, unused, and available calculations for Engine 2."""


def calculate_utilization(record):
    """Calculate license utilization metrics and validate input quantities."""
    if not isinstance(record, dict):
        raise ValueError("License record must be a dictionary.")

    required_keys = ("quantity_purchased", "quantity_assigned", "quantity_in_use")
    for key in required_keys:
        if key not in record:
            raise ValueError(f"Missing required license field: {key}")

    purchased = record["quantity_purchased"]
    assigned = record["quantity_assigned"]
    in_use = record["quantity_in_use"]

    for quantity in (purchased, assigned, in_use):
        if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity < 0:
            raise ValueError("License quantities must be non-negative integers.")

    if assigned > purchased:
        raise ValueError("Assigned licenses cannot exceed purchased licenses.")

    if in_use > assigned:
        raise ValueError("In-use licenses cannot exceed assigned licenses.")

    raw_cost = record.get("cost", 0.0)
    if raw_cost is None:
        raw_cost = 0.0
    if isinstance(raw_cost, bool) or not isinstance(raw_cost, (int, float)) or raw_cost < 0:
        raise ValueError("License cost must be a non-negative number.")

    cost = round(float(raw_cost), 2)

    # Project formulas:
    # Unused licenses = Purchased - In-use
    # Available licenses = Purchased - Assigned
    # Utilization = (In-use / Purchased) * 100
    unused = purchased - in_use
    available = purchased - assigned

    if purchased == 0:
        utilization_percentage = 0.0
        assignment_percentage = 0.0
        cost_per_license = 0.0
    else:
        utilization_percentage = (in_use / purchased) * 100
        assignment_percentage = (assigned / purchased) * 100
        cost_per_license = cost / purchased

    return {
        "license_id": record.get("license_id"),
        "software_name": record.get("software_name"),
        "vendor": record.get("vendor"),
        "quantity_purchased": purchased,
        "quantity_assigned": assigned,
        "quantity_in_use": in_use,
        "unused_licenses": unused,
        "available_licenses": available,
        "utilization_percentage": round(utilization_percentage, 2),
        "assignment_percentage": round(assignment_percentage, 2),
        "cost": cost,
        "cost_per_license": round(cost_per_license, 2),
    }
