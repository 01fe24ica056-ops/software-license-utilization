
from license_rules import (
    identify_unused_licenses,
    identify_underutilized_licenses
)

records = [
    {
        "license_id": 1,
        "software_name": "Microsoft Office",
        "vendor": "Microsoft",
        "quantity_purchased": 100,
        "quantity_assigned": 70,
        "quantity_in_use": 60
    },
    {
        "license_id": 2,
        "software_name": "Adobe Photoshop",
        "vendor": "Adobe",
        "quantity_purchased": 100,
        "quantity_assigned": 50,
        "quantity_in_use": 30
    },
    {
        "license_id": 3,
        "software_name": "AutoCAD",
        "vendor": "Autodesk",
        "quantity_purchased": 50,
        "quantity_assigned": 20,
        "quantity_in_use": 0
    }
]

print("UNUSED LICENSES")
print("----------------")

unused = identify_unused_licenses(records)

for item in unused:
    print(item["software_name"], ":", item["unused_licenses"])

print("\nUNDER-UTILIZED LICENSES")
print("------------------------")

underutilized = identify_underutilized_licenses(records)

for item in underutilized:
    print(
        item["software_name"],
        ":",
        item["utilization_percentage"],
        "%"
    )
