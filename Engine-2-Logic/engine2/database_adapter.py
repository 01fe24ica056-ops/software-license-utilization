"""Engine 2 database adapter backed by Engine 1 (MySQL)."""

import sys
from pathlib import Path

# Ensure Engine-1-Database is importable even when Engine 2 is invoked standalone
_ENGINE1_ROOT = Path(__file__).resolve().parents[2] / "Engine-1-Database"
if _ENGINE1_ROOT.exists() and str(_ENGINE1_ROOT) not in sys.path:
    sys.path.insert(0, str(_ENGINE1_ROOT))

from database.crud import fetch_license_records_raw


def fetch_license_records(department_id=None):
    """Fetch normalized license records from MySQL via Engine 1."""
    return fetch_license_records_raw(department_id=department_id)
