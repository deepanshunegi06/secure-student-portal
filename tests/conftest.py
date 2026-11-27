import re

import pytest

from app import create_app, db as appdb
from app.config import TestConfig
from app.security import hash_password

STUDENT = {
    "full_name": "Asha Verma",
    "email": "asha.verma@college.edu",
    "roll_number": "21CSE00123",
    "branch": "CSE",
    "semester": "5",
    "gender": "Female",
    "phone": "9876543210",
    "password": "Str0ng!Passw0rd",
    "confirm_password": "Str0ng!Passw0rd",
}


@pytest.fixture
def make_app(tmp_path):
    def _make(**overrides):
        cfg = {"DATABASE": str(tmp_path / "test.db"), "LOG_DIR": tmp_path / "logs",
               "SECRET_KEY": "test-secret-key-not-for-production"}
        cfg.update(overrides)
        return create_app(TestConfig, cfg)
    return _make


@pytest.fixture
def app(make_app):
    return make_app()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def register(client):
    def _register(**changes):
        data = dict(STUDENT)
        data.update(changes)
        return client.post("/register", data=data)
    return _register


@pytest.fixture
def login(client):
    def _login(identifier=STUDENT["email"], password=STUDENT["password"], **extra):
        return client.post("/login", data={"identifier": identifier, "password": password, **extra})
    return _login


@pytest.fixture
def student(register):
    resp = register()
    assert resp.status_code == 302
    return STUDENT


@pytest.fixture
def admin_user(app):
    with app.app_context():
        appdb.create_user({"full_name": "Site Admin", "email": "admin@college.edu",
                           "roll_number": "ADMIN00001", "branch": "CSE", "semester": 1,
                           "gender": "Other"}, hash_password("Adm1n!Secure#Pass"), role="admin")
    return {"email": "admin@college.edu", "password": "Adm1n!Secure#Pass"}


def events(app, event_type=None):
    with app.app_context():
        return [dict(r) for r in appdb.recent_events(1000, event_type)]


def csrf_token_from(html: str) -> str:
    m = re.search(r'name="csrf_token" value="([^"]+)"', html)
    assert m, "csrf token not found in page"
    return m.group(1)
