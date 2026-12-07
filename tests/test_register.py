# Registration tests (Step 2).
#
# IMPORTANT: never `import app` at module level. Importing app.py runs
# init_db() / seed_db() against the real expense_tracker.db. The `app`
# fixture below patches database.db.DB_PATH to a temp file first.

import importlib
import os
import re

import pytest
from werkzeug.security import check_password_hash

from database import db

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", str(tmp_path / "test.db"))
    app_module = importlib.import_module("app")
    # The module is cached after the first import, so seed explicitly.
    db.init_db()
    db.seed_db()
    app_module.app.config.update(TESTING=True)
    return app_module.app


def count_users():
    conn = db.get_db()
    try:
        return conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    finally:
        conn.close()


def get_row(email):
    conn = db.get_db()
    try:
        return conn.execute(
            "SELECT * FROM users WHERE email = ?", (email,)
        ).fetchone()
    finally:
        conn.close()


def post(client, follow_redirects=False, **overrides):
    data = {"name": "New User", "email": "new@example.com", "password": "password123"}
    data.update(overrides)
    return client.post("/register", data=data, follow_redirects=follow_redirects)


# ------------------------------------------------------------------ #
# DB helpers                                                          #
# ------------------------------------------------------------------ #

def test_create_user_returns_id(app):
    user_id = db.create_user("A", "a@example.com", "password123")
    assert isinstance(user_id, int)
    assert get_row("a@example.com")["id"] == user_id


def test_create_user_duplicate_returns_none(app):
    assert db.create_user("X", "demo@spendly.com", "password123") is None
    assert count_users() == 1


def test_get_user_by_email(app):
    assert db.get_user_by_email("demo@spendly.com")["name"] == "Demo User"
    assert db.get_user_by_email("nobody@example.com") is None


def test_isolated_from_real_db(app, tmp_path):
    assert db.DB_PATH.startswith(str(tmp_path))


# ------------------------------------------------------------------ #
# Route                                                               #
# ------------------------------------------------------------------ #

def test_secret_key_set(app):
    assert app.secret_key


def test_get_register_renders_form(client):
    resp = client.get("/register")
    assert resp.status_code == 200
    assert b"Create your account" in resp.data
    assert b"auth-error" not in resp.data


def test_valid_registration_creates_one_user(client):
    post(client, name="  New User  ")
    assert count_users() == 2
    row = get_row("new@example.com")
    assert row["name"] == "New User"
    assert row["password_hash"] != "password123"
    assert check_password_hash(row["password_hash"], "password123")


def test_success_redirects_to_login(client):
    resp = post(client)
    assert resp.status_code == 302
    assert resp.headers["Location"].endswith("/login")


def test_success_flash_shown_on_login(client):
    resp = post(client, follow_redirects=True)
    assert resp.request.path == "/login"
    assert b"Account created. Please sign in." in resp.data
    assert b"auth-success" in resp.data


def test_email_normalised(client):
    post(client, email="  New@Example.com ")
    assert get_row("new@example.com") is not None


@pytest.mark.parametrize(
    "email", ["demo@spendly.com", "DEMO@Spendly.COM", " demo@spendly.com "]
)
def test_duplicate_email_rejected(client, email):
    resp = post(client, email=email)
    assert resp.status_code == 200
    assert b"already registered" in resp.data
    assert count_users() == 1


@pytest.mark.parametrize(
    "field,value",
    [("name", ""), ("email", ""), ("password", ""), ("name", "   "), ("email", "   ")],
)
def test_empty_fields_rejected(client, field, value):
    resp = post(client, **{field: value})
    assert resp.status_code == 200
    assert b"Please fill in your name, email and password." in resp.data
    assert count_users() == 1


@pytest.mark.parametrize(
    "email", ["nitish@", "@example.com", "nitish", "a@@b.com", "nitish@example"]
)
def test_invalid_email_rejected(client, email):
    resp = post(client, email=email)
    assert b"Please enter a valid email address." in resp.data
    assert count_users() == 1


def test_short_password_rejected(client):
    resp = post(client, password="short12")
    assert b"Password must be at least 8 characters." in resp.data
    assert count_users() == 1


def test_eight_char_password_accepted(client):
    resp = post(client, password="exactly8")
    assert resp.status_code == 302
    assert count_users() == 2


def test_fields_preserved_password_cleared(client):
    resp = post(client, name="Nitish", email="nitish@example.com", password="secret1")
    assert b'value="Nitish"' in resp.data
    assert b'value="nitish@example.com"' in resp.data
    assert b"secret1" not in resp.data


def test_validation_order(client):
    resp = post(client, email="nitish@", password="short")
    assert b"valid email" in resp.data
    resp = post(client, email="demo@spendly.com", password="short")
    assert b"at least 8 characters" in resp.data


def test_race_on_insert_shows_duplicate_error(app, client, monkeypatch):
    app_module = importlib.import_module("app")
    monkeypatch.setattr(app_module, "get_user_by_email", lambda email: None)
    resp = post(client, email="demo@spendly.com")
    assert b"already registered" in resp.data
    assert count_users() == 1


# ------------------------------------------------------------------ #
# Source checks                                                       #
# ------------------------------------------------------------------ #

def test_register_template_uses_url_for():
    with open(os.path.join(PROJECT_ROOT, "templates", "register.html"), encoding="utf-8") as f:
        src = f.read()
    assert "url_for('register')" in src
    assert 'action="/register"' not in src


def test_auth_success_css_has_no_hex():
    with open(os.path.join(PROJECT_ROOT, "static", "css", "style.css"), encoding="utf-8") as f:
        css = f.read()
    match = re.search(r"\.auth-success\s*\{[^}]*\}", css)
    assert match is not None
    assert "#" not in match.group(0)
