
from calculations import calculate_utilization

record = {
    "license_id": 1,
    "software_name": "Microsoft Office",
    "vendor": "Microsoft",
    "quantity_purchased": 100,
    "quantity_assigned": 70,
    "quantity_in_use": 60
}

result = calculate_utilization(record)

print("LICENSE UTILIZATION REPORT")
print("-------------------------")

for key, value in result.items():
    print(key, ":", value)
