import os
from flask import Flask

from app.config import Config, TestConfig
from app.db import db


def create_app(config_class=None):
    """Application factory.

    Passing config_class lets tests use TestConfig without touching prod config.
    """
    app = Flask(__name__)

    # Pick config: explicit argument > TESTING env var > default Config.
    if config_class is None:
        if os.environ.get("TESTING") == "1":
            config_class = TestConfig
        else:
            config_class = Config
    app.config.from_object(config_class)

    db.init_app(app)

    # Import models so SQLAlchemy registers them before first use.
    from app import models  # noqa: F401

    # Register routes (all HTTP endpoints live in app/routes.py).
    from app.routes import bp as routes_bp
    app.register_blueprint(routes_bp)

    return app
