"""Test konfigurasi koneksi dan inisialisasi skema."""

import sqlite3

import pytest

from app.database import get_db, init_db, utcnow_iso


def test_foreign_keys_enabled_on_every_connection(app):
    with app.app_context():
        assert get_db().execute("PRAGMA foreign_keys").fetchone()[0] == 1


def test_foreign_keys_enabled_on_second_connection(app):
    with app.app_context():
        first = get_db()
        first.close()

    with app.app_context():
        second = get_db()
        assert second.execute("PRAGMA foreign_keys").fetchone()[0] == 1


def test_schema_creates_all_tables(db):
    names = {
        row["name"]
        for row in db.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
    }

    assert {"classes", "students", "attendance"} <= names


def test_schema_creates_indexes(db):
    names = {
        row["name"]
        for row in db.execute("SELECT name FROM sqlite_master WHERE type = 'index'")
    }

    assert {
        "ux_classes_name",
        "ux_students_nis",
        "ix_students_class",
        "ix_attendance_date_class",
        "ix_attendance_class",
    } <= names


def test_user_version_is_set(db):
    assert db.execute("PRAGMA user_version").fetchone()[0] == 1


def test_init_db_is_idempotent(app):
    with app.app_context():
        init_db()
        init_db()
        count = get_db().execute(
            "SELECT COUNT(*) FROM sqlite_master WHERE type = 'table'"
        ).fetchone()[0]

    assert count >= 3


def test_utcnow_iso_format():
    value = utcnow_iso()

    assert value.endswith("Z")
    assert len(value) == 20
    assert value[4] == "-" and value[7] == "-" and value[10] == "T"
