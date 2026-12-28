"""Main Flask entry point integrating Engine 1 (MySQL), Engine 2 (Logic), and Engine 3 (Interface)."""

from flask import Flask, render_template, session

import config  # Loads .env and registers Engine 1, 2, 3 paths
from database.connection import DatabaseError
from engine3 import init_app
from engine3.database import initialize_engine3_tables


def create_app():
    """Create and configure the integrated LicenseHub Flask application."""
    flask_app = Flask(__name__)
    flask_cfg = config.get_flask_config()
    flask_app.config["SECRET_KEY"] = flask_cfg["SECRET_KEY"]

    # Ensure MySQL tables exist on startup when database is reachable
    try:
        initialize_engine3_tables()
    except DatabaseError as exc:
        print(f"Warning: Could not verify MySQL schema on startup: {exc}")

    init_app(flask_app)

    @flask_app.errorhandler(403)
    def handle_forbidden(error):
        return render_template(
            "403.html",
            required_roles=("Authorized Role",),
            current_role=session.get("role", "Guest"),
        ), 403

    return flask_app


app = create_app()


if __name__ == "__main__":
    cfg = config.get_flask_config()
    app.run(host=cfg["HOST"], port=cfg["PORT"], debug=cfg["DEBUG"])
