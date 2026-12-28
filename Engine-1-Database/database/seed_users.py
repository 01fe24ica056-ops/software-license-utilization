"""Idempotent setup script for the four role-based LicenseHub user accounts in MySQL."""

import os
from pathlib import Path
import sys
from werkzeug.security import generate_password_hash

_ENGINE_1_ROOT = Path(__file__).resolve().parents[1]
if str(_ENGINE_1_ROOT) not in sys.path:
    sys.path.insert(0, str(_ENGINE_1_ROOT))

from database.connection import get_connection


def get_default_passwords():
    """Return the fixed local development/demo passwords for the four role accounts."""
    return {
        "admin": os.environ.get("SEED_ADMIN_PASSWORD", "Admin@2026Hub"),
        "licensemanager": os.environ.get("SEED_LICENSEMANAGER_PASSWORD", "License@2026Hub"),
        "departmenthead": os.environ.get("SEED_DEPARTMENTHEAD_PASSWORD", "Dept@2026Hub"),
        "management": os.environ.get("SEED_MANAGEMENT_PASSWORD", "Manage@2026Hub"),
    }


DEFAULT_PASSWORDS = get_default_passwords()


def seed_role_users():
    """
    Ensure all four role-based accounts exist with consistent credentials, roles,
    and active status without creating duplicate records.
    """
    passwords = get_default_passwords()
    connection = get_connection(dict_cursor=True)
    try:
        with connection.cursor() as cursor:
            # Ensure at least one department exists for Department Head
            cursor.execute(
                "SELECT department_id, department_name FROM department ORDER BY department_id LIMIT 1"
            )
            dept = cursor.fetchone()
            if dept is None:
                cursor.execute(
                    "INSERT INTO department (department_name) VALUES (%s)",
                    ("Testing Department",),
                )
                default_department_id = cursor.lastrowid
            else:
                default_department_id = dept["department_id"]

            # 1. Handle Administrator account (rename legacy 'monika' if 'admin' does not exist)
            cursor.execute(
                "SELECT user_id, username, full_name FROM system_user WHERE username = %s",
                ("monika",),
            )
            monika_user = cursor.fetchone()

            cursor.execute(
                "SELECT user_id, full_name FROM system_user WHERE username = %s",
                ("admin",),
            )
            admin_user = cursor.fetchone()
            admin_hash = generate_password_hash(passwords["admin"])

            if monika_user and not admin_user:
                new_full_name = (
                    "Administrator"
                    if not monika_user["full_name"] or monika_user["full_name"] == "monika"
                    else monika_user["full_name"]
                )
                cursor.execute(
                    """
                    UPDATE system_user
                    SET username = %s,
                        full_name = %s,
                        password_hash = %s,
                        role = 'Administrator',
                        department_id = NULL,
                        is_active = 1
                    WHERE user_id = %s
                    """,
                    ("admin", new_full_name, admin_hash, monika_user["user_id"]),
                )
                print("Renamed existing user 'monika' to 'admin' and updated password hash.")
            elif admin_user:
                new_full_name = admin_user["full_name"] or "Administrator"
                cursor.execute(
                    """
                    UPDATE system_user
                    SET full_name = %s,
                        password_hash = %s,
                        role = 'Administrator',
                        department_id = NULL,
                        is_active = 1
                    WHERE user_id = %s
                    """,
                    (new_full_name, admin_hash, admin_user["user_id"]),
                )
                print("Updated existing 'admin' (Administrator) password hash.")
            else:
                cursor.execute(
                    """
                    INSERT INTO system_user
                        (full_name, username, password_hash, role, department_id, is_active)
                    VALUES (%s, %s, %s, %s, %s, 1)
                    """,
                    (
                        "Administrator",
                        "admin",
                        admin_hash,
                        "Administrator",
                        None,
                    ),
                )
                print("Created 'admin' (Administrator) account.")

            # 2. Ensure the remaining three role accounts exist and stay consistent without duplicates
            target_users = [
                {
                    "username": "licensemanager",
                    "full_name": "License Manager",
                    "role": "License Manager",
                    "requires_department": False,
                },
                {
                    "username": "departmenthead",
                    "full_name": "Department Head",
                    "role": "Department Head",
                    "requires_department": True,
                },
                {
                    "username": "management",
                    "full_name": "Management",
                    "role": "Management",
                    "requires_department": False,
                },
            ]

            for account in target_users:
                cursor.execute(
                    """
                    SELECT user_id, full_name, role, department_id
                    FROM system_user
                    WHERE username = %s
                    """,
                    (account["username"],),
                )
                existing = cursor.fetchone()
                password_hash = generate_password_hash(passwords[account["username"]])

                if account["requires_department"]:
                    dept_id = (
                        existing["department_id"]
                        if existing and existing["department_id"] is not None
                        else default_department_id
                    )
                else:
                    dept_id = None

                if existing:
                    full_name = existing["full_name"] or account["full_name"]
                    cursor.execute(
                        """
                        UPDATE system_user
                        SET full_name = %s,
                            password_hash = %s,
                            role = %s,
                            department_id = %s,
                            is_active = 1
                        WHERE user_id = %s
                        """,
                        (
                            full_name,
                            password_hash,
                            account["role"],
                            dept_id,
                            existing["user_id"],
                        ),
                    )
                    print(
                        f"Updated existing '{account['username']}' ({account['role']}) password hash."
                    )
                else:
                    cursor.execute(
                        """
                        INSERT INTO system_user
                            (full_name, username, password_hash, role, department_id, is_active)
                        VALUES (%s, %s, %s, %s, %s, 1)
                        """,
                        (
                            account["full_name"],
                            account["username"],
                            password_hash,
                            account["role"],
                            dept_id,
                        ),
                    )
                    print(
                        f"Created '{account['username']}' ({account['role']}) account."
                    )

        connection.commit()
        print("Role-based user setup completed without duplicates.")
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


if __name__ == "__main__":
    seed_role_users()
