import os

import pytest

from app import create_app
from app.config import TestConfig
from app.db import db as _db
from app.models import Customer, Recipient, Transfer
g

@pytest.fixture(scope="session")
def app():
    """Create the Flask app once per test session using TestConfig."""
    os.environ["TESTING"] = "1"
    application = create_app(config_class=TestConfig)

    with application.app_context():
        yield application


@pytest.fixture()
def client(app):
    """Flask test client — used to make HTTP requests in tests."""
    return app.test_client()


@pytest.fixture(autouse=True)
def clean_db(app):
    """Wipe all rows and re-seed before every test."""
    with app.app_context():
        _db.session.query(Transfer).delete()
        _db.session.query(Recipient).delete()
        _db.session.query(Customer).delete()
        _db.session.commit()

        _db.session.add_all([
            Customer(id=1, name="Test Alice", email="alice@test.local"),
            Customer(id=2, name="Test Brian", email="brian@test.local"),
            Customer(id=3, name="Test Carol", email="carol@test.local"),
        ])
        _db.session.flush()

        _db.session.add_all([
            Recipient(id=1, customer_id=1, name="Rec One",   account_number="ACC-1"),
            Recipient(id=2, customer_id=1, name="Rec Two",   account_number="ACC-2"),
            Recipient(id=3, customer_id=2, name="Rec Three", account_number="ACC-3"),
        ])
        _db.session.commit()

        yield
