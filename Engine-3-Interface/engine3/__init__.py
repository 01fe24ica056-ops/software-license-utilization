"""Engine 3 Blueprint initialization."""

from .routes import engine3_bp


def init_app(app):
    """Register the Engine 3 web interface blueprint on the Flask app."""
    app.register_blueprint(engine3_bp)
