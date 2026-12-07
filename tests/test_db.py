import re
import sqlite3
from datetime import date

import pytest
from werkzeug.security import check_password_hash

from database import db


@pytest.fixture
def fresh_db(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", str(tmp_path / "test.db"))
    db.init_db()
    db.seed_db()
    yield


def query(sql, params=()):
    conn = db.get_db()
    try:
        return conn.execute(sql, params).fetchall()
    finally:
        conn.close()


def test_tables_exist(fresh_db):
    names = {r["name"] for r in query("SELECT name FROM sqlite_master WHERE type = 'table'")}
    assert {"users", "expenses"} <= names


def test_init_db_idempotent(fresh_db):
    db.init_db()
    db.init_db()


def test_seed_idempotent(fresh_db):
    db.seed_db()
    db.seed_db()
    assert query("SELECT COUNT(*) FROM users")[0][0] == 1
    assert query("SELECT COUNT(*) FROM expenses")[0][0] == 8


def test_all_categories_present(fresh_db):
    categories = {r["category"] for r in query("SELECT DISTINCT category FROM expenses")}
    assert categories == set(db.CATEGORIES)


def test_expenses_linked_to_demo_user(fresh_db):
    user_id = query("SELECT id FROM users WHERE email = ?", ("demo@spendly.com",))[0]["id"]
    rows = query("SELECT user_id FROM expenses")
    assert all(r["user_id"] == user_id for r in rows)


def test_dates_in_current_month(fresh_db):
    prefix = date.today().strftime("%Y-%m")
    for r in query("SELECT date FROM expenses"):
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", r["date"])
        assert r["date"].startswith(prefix)


def test_amount_is_real(fresh_db):
    types = {r[0] for r in query("SELECT typeof(amount) FROM expenses")}
    assert types == {"real"}


def test_password_hashed(fresh_db):
    row = query("SELECT password_hash FROM users WHERE email = ?", ("demo@spendly.com",))[0]
    assert row["password_hash"] != "demo123"
    assert check_password_hash(row["password_hash"], "demo123")


def test_row_factory_dict_access(fresh_db):
    row = query("SELECT name, email FROM users")[0]
    assert row["name"] == "Demo User"
    assert row["email"] == "demo@spendly.com"


def test_foreign_keys_pragma_on(fresh_db):
    assert query("PRAGMA foreign_keys")[0][0] == 1


def test_duplicate_email_raises(fresh_db):
    conn = db.get_db()
    try:
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
                ("Someone", "demo@spendly.com", "x"),
            )
    finally:
        conn.close()


def test_invalid_user_id_raises(fresh_db):
    conn = db.get_db()
    try:
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO expenses (user_id, amount, category, date) VALUES (?, ?, ?, ?)",
                (9999, 100.0, "Food", date.today().isoformat()),
            )
    finally:
        conn.close()
