import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pytest

from app import create_app
from app.config import TestConfig
from app.extensions import db as _db
from app.services.rules_data import seed_rate_master, seed_eligibility_grid
from app.services.settings_service import ensure_defaults


@pytest.fixture()
def app():
    application = create_app(TestConfig)
    with application.app_context():
        _db.create_all()
        seed_rate_master(_db)
        seed_eligibility_grid(_db)
        ensure_defaults()
        yield application
        _db.session.remove()
        _db.drop_all()


@pytest.fixture()
def db(app):
    return _db


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def seeded_app(app):
    """The full A-R demo dataset, loaded inside the test's app context."""
    from scripts.seed_demo import seed
    seed()
    return app
