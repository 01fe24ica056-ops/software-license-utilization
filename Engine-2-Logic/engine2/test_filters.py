
from filters import filter_licenses


records = [
    {
        "license_id": 1,
        "software_name": "Microsoft Office",
        "vendor": "Microsoft",
        "department": "IT",
        "quantity_purchased": 100,
        "quantity_assigned": 70,
        "quantity_in_use": 60
    },
    {
        "license_id": 2,
        "software_name": "Adobe Photoshop",
        "vendor": "Adobe",
        "department": "Design",
        "quantity_purchased": 100,
        "quantity_assigned": 50,
        "quantity_in_use": 30
    },
    {
        "license_id": 3,
        "software_name": "AutoCAD",
        "vendor": "Autodesk",
        "department": "Engineering",
        "quantity_purchased": 50,
        "quantity_assigned": 20,
        "quantity_in_use": 10
    }
]


print("FILTER BY SOFTWARE NAME")
print("-----------------------")

results = filter_licenses(records, software_name="Adobe")

for item in results:
    print(item["software_name"])


print("\nFILTER BY VENDOR")
print("----------------")

results = filter_licenses(records, vendor="Microsoft")

for item in results:
    print(item["software_name"])


print("\nFILTER BY DEPARTMENT")
print("--------------------")

results = filter_licenses(records, department="Engineering")

for item in results:
    print(item["software_name"])


print("\nFILTER BY UTILIZATION")
print("---------------------")

results = filter_licenses(
    records,
    min_utilization=50,
    max_utilization=70
)

for item in results:
    print(
        item["software_name"],
        ":",
        item["utilization_percentage"],
        "%"
    )

print("\nMULTIPLE FILTER CONDITIONS")
print("--------------------------")

results = filter_licenses(
    records,
    vendor="Microsoft",
    department="IT"
)

for item in results:
    print(
        item["software_name"],
        "| Vendor:",
        item["vendor"],
        "| Department:",
        item["department"]
    )

