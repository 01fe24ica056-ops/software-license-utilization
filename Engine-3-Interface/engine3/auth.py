"""Authentication and role-based access control helpers for Engine 3."""

from functools import wraps
from flask import redirect, render_template, session, url_for

from database.connection import DatabaseError
from database.crud import get_user_by_id


VALID_ROLES = (
    "Administrator",
    "License Manager",
    "Department Head",
    "Management",
)


def role_required(*allowed_roles):
    """Restrict routes to authenticated active users whose role is in allowed_roles."""

    def decorator(function):
        @wraps(function)
        def wrapper(*args, **kwargs):
            user_id = session.get("user_id")
            if not user_id:
                session.clear()
                return redirect(url_for("engine3.login"))

            try:
                active_user = get_user_by_id(user_id)
            except DatabaseError:
                active_user = None

            if not active_user:
                session.clear()
                return redirect(url_for("engine3.login"))

            user_role = active_user["role"]
            session["role"] = user_role
            session["department_id"] = active_user["department_id"]

            if user_role not in VALID_ROLES or user_role not in allowed_roles:
                return render_template(
                    "403.html",
                    required_roles=allowed_roles,
                    current_role=user_role,
                ), 403

            return function(*args, **kwargs)

        return wrapper

    return decorator


def get_scoped_department_id():
    """Return the user's department_id when role is Department Head, else None."""
    if session.get("role") == "Department Head":
        return session.get("department_id")
    return None
