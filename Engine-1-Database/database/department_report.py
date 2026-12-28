"""Print department-wise license report from MySQL."""

from database.crud import get_department_report


def main():
    reports = get_department_report()
    print("\nDEPARTMENT-WISE LICENSE REPORT")
    print("=" * 60)
    for report in reports:
        print("Department:", report["department_name"])
        print("Total Assignments:", report["total_assignments"])
        print("Active Allocated Licenses:", report["allocated_qty"])
        print("-" * 60)


if __name__ == "__main__":
    main()
