
from datetime import date
from reports import generate_report, get_dashboard_summary


records = [
    {
        "license_id": 1,
        "software_name": "Microsoft Office",
        "vendor": "Microsoft",
        "department": "IT",
        "quantity_purchased": 100,
        "quantity_assigned": 70,
        "quantity_in_use": 60,
        "expiry_date": "2026-11-15"
    },
    {
        "license_id": 2,
        "software_name": "Adobe Photoshop",
        "vendor": "Adobe",
        "department": "Design",
        "quantity_purchased": 100,
        "quantity_assigned": 50,
        "quantity_in_use": 30,
        "expiry_date": "2026-12-05"
    },
    {
        "license_id": 3,
        "software_name": "AutoCAD",
        "vendor": "Autodesk",
        "department": "Engineering",
        "quantity_purchased": 50,
        "quantity_assigned": 20,
        "quantity_in_use": 10,
        "expiry_date": "2027-03-15"
    },
    {
        "license_id": 4,
        "software_name": "Antivirus",
        "vendor": "Security",
        "department": "IT",
        "quantity_purchased": 50,
        "quantity_assigned": 40,
        "quantity_in_use": 40,
        "expiry_date": None
    }
]


print("SOFTWARE LICENSE REPORT")
print("========================")

report = generate_report(
    records,
    as_of=date(2026, 11, 22),
    warning_days=30,
    underutilized_threshold=50.0
)


print("\nDASHBOARD SUMMARY")
print("-----------------")

for key, value in report["summary"].items():
    print(key, ":", value)


print("\nINDIVIDUAL LICENSE DETAILS")
print("--------------------------")

for item in report["records"]:
    print(
        item["software_name"],
        "| Utilization:",
        item["utilization_percentage"],
        "%",
        "| Expiry:",
        item["expiry_status"]
    )


print("\nDASHBOARD SUMMARY FUNCTION")
print("--------------------------")

dashboard = get_dashboard_summary(
    records,
    as_of=date(2026, 11, 22)
)

print(dashboard)

print("\nFILTERED REPORT")
print("----------------")

filtered_report = generate_report(
    records,
    filters={"department": "IT"},
    as_of=date(2026, 11, 22)
)

for item in filtered_report["records"]:
    print(
        item["software_name"],
        "| Department:",
        item["department"],
        "| Expiry:",
        item["expiry_status"]
    )
