"""Shared configuration and path setup for LicenseHub."""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent

# Load environment variables from .env if present
load_dotenv(BASE_DIR / ".env")

# Register engine package roots so all engines import cleanly
ENGINE_1_ROOT = BASE_DIR / "Engine-1-Database"
ENGINE_2_ROOT = BASE_DIR / "Engine-2-Logic"
ENGINE_3_ROOT = BASE_DIR / "Engine-3-Interface"

for engine_root in (ENGINE_1_ROOT, ENGINE_2_ROOT, ENGINE_3_ROOT):
    root_str = str(engine_root)
    if root_str not in sys.path:
        sys.path.insert(0, root_str)


def get_db_config():
    """Return MySQL connection settings from environment variables."""
    port_raw = os.environ.get("DB_PORT", "3306")
    try:
        port = int(port_raw)
    except ValueError:
        port = 3306

    return {
        "host": os.environ.get("DB_HOST", "127.0.0.1"),
        "port": port,
        "user": os.environ.get("DB_USER", "root"),
        "password": os.environ.get("DB_PASSWORD", ""),
        "database": os.environ.get("DB_NAME", "licensehub_db"),
        "charset": "utf8mb4",
    }


def get_flask_config():
    """Return Flask application settings from environment variables."""
    secret_key = os.environ.get("FLASK_SECRET_KEY") or os.environ.get("SECRET_KEY")
    if not secret_key:
        secret_key = "dev-licensehub-secret-change-in-production"

    debug_value = os.environ.get("FLASK_DEBUG", "true").strip().lower()
    return {
        "SECRET_KEY": secret_key,
        "DEBUG": debug_value in ("1", "true", "yes", "on"),
        "HOST": os.environ.get("FLASK_HOST", "127.0.0.1"),
        "PORT": int(os.environ.get("FLASK_PORT", "5000")),
    }
