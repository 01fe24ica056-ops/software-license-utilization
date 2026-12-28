"""Print software usage report from MySQL."""

from database.crud import get_all_usage_records


def main():
    reports = get_all_usage_records()
    print("\nSOFTWARE USAGE REPORT")
    print("=" * 65)
    if reports:
        for report in reports:
            print("Software:", report["product_name"])
            print("Assignment ID:", report["assignment_id"])
            print("Assigned Quantity:", report["assigned_quantity"])
            print("Reporting Period:", report["reporting_period"])
            print("Usage Count:", report["usage_count"])
            print("Licenses Used:", report["licenses_used"])
            print("Last Used:", report["last_used"])
            print("-" * 65)
    else:
        print("No usage records found.")


if __name__ == "__main__":
    main()
