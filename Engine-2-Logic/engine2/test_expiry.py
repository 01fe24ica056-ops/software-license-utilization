
from datetime import date

from expiry import get_expiry_status


today = date(2026, 11, 22)

test_records = [
    {
        "software_name": "Microsoft Office",
        "expiry_date": "2026-11-15"
    },
    {
        "software_name": "Adobe Photoshop",
        "expiry_date": "2026-12-05"
    },
    {
        "software_name": "AutoCAD",
        "expiry_date": "2027-03-15"
    },
    {
        "software_name": "Antivirus",
        "expiry_date": None
    }
]

print("LICENSE EXPIRY REPORT")
print("---------------------")

for record in test_records:

    result = get_expiry_status(
        record["expiry_date"],
        as_of=today,
        warning_days=30
    )

    print(
        record["software_name"],
        ":",
        result["expiry_status"],
        "| Days remaining:",
        result["days_to_expiry"]
    )
