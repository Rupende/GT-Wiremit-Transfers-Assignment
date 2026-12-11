
import os


class Config:
    """Base configuration — reads everything from environment variables."""
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        "postgresql://wiremit:wiremit@localhost:5432/wiremit"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JSON_SORT_KEYS = False


class TestConfig(Config):
    """Used by pytest — points at a separate test database."""
    TESTING = True
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "TEST_DATABASE_URL",
        "postgresql://wiremit:wiremit@localhost:5432/wiremit_test"
    )
