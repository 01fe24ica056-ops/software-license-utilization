
from datetime import date
from expiry import track_expirations


records = [
    {
        "license_id": 1,
        "software_name": "Microsoft Office",
        "expiry_date": "2026-11-15"
    },
    {
        "license_id": 2,
        "software_name": "Adobe Photoshop",
        "expiry_date": "2026-12-05"
    },
    {
        "license_id": 3,
        "software_name": "AutoCAD",
        "expiry_date": "2027-03-15"
    },
    {
        "license_id": 4,
        "software_name": "Antivirus",
        "expiry_date": None
    }
]


results = track_expirations(
    records,
    as_of=date(2026, 11, 22),
    warning_days=30
)


print("COMPLETE EXPIRY TRACKING REPORT")
print("--------------------------------")

for record in results:

    print(
        record["software_name"],
        "| Status:",
        record["expiry_status"],
        "| Days remaining:",
        record["days_to_expiry"]
    )
