"""Fixture bersama untuk seluruh test.

Setiap test memakai file SQLite baru di direktori temporer sehingga test
tidak pernah menyentuh database pengembang.
"""

import sqlite3

import pytest

from app import create_app
from app.config import TestConfig
from app.database import get_db, init_db, utcnow_iso


@pytest.fixture()
def database_path(tmp_path):
    """Lokasi file database khusus satu test."""
    return str(tmp_path / "test.db")


@pytest.fixture()
def app(database_path):
    """Aplikasi dengan konfigurasi test dan database sementara."""

    class TestingConfig(TestConfig):
        DATABASE = database_path

    application = create_app(TestingConfig)

    with application.app_context():
        init_db()

    yield application


@pytest.fixture()
def client(app):
    """Flask test client."""
    return app.test_client()


@pytest.fixture()
def db(app):
    """Koneksi SQLite untuk assertion di level database."""
    with app.app_context():
        connection = get_db()
        yield connection


@pytest.fixture()
def make_class(db):
    """Membuat satu kelas dan mengembalikan id-nya.

    Nama default dibuat unik otomatis (VII-A, VII-B, ...) agar satu test
    boleh membuat beberapa kelas tanpa melanggar unique constraint.
    """
    counter = {"n": 0}

    def _make_class(class_name: str | None = None, is_active: int = 1) -> int:
        if class_name is None:
            counter["n"] += 1
            class_name = f"VII-{chr(ord('A') + counter['n'] - 1)}"

        now = utcnow_iso()
        cursor = db.execute(
            "INSERT INTO classes (class_name, is_active, created_at, updated_at)"
            " VALUES (?, ?, ?, ?)",
            (class_name, is_active, now, now),
        )
        db.commit()
        return cursor.lastrowid

    return _make_class


@pytest.fixture()
def make_student(db, make_class):
    """Membuat satu siswa pada kelas tertentu dan mengembalikan id-nya."""

    def _make_student(
        full_name: str = "Ayu Lestari",
        nis: str | None = "2026001",
        gender: str | None = "P",
        class_id: int | None = None,
        is_active: int = 1,
    ) -> int:
        if class_id is None:
            class_id = make_class()
        now = utcnow_iso()
        cursor = db.execute(
            "INSERT INTO students"
            " (nis, full_name, gender, class_id, is_active, created_at, updated_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            (nis, full_name, gender, class_id, is_active, now, now),
        )
        db.commit()
        return cursor.lastrowid

    return _make_student


@pytest.fixture()
def make_attendance(db):
    """Membuat satu record absensi dan mengembalikan id-nya.

    Bila ``class_id`` tidak diberikan, kelas diambil dari data siswa
    sehingga test tidak perlu menebak id kelas.
    """

    def _make_attendance(
        student_id: int,
        class_id: int | None = None,
        attendance_date: str = "2026-12-02",
        status: str = "hadir",
        notes: str | None = None,
    ) -> int:
        if class_id is None:
            class_id = db.execute(
                "SELECT class_id FROM students WHERE id = ?", (student_id,)
            ).fetchone()["class_id"]

        now = utcnow_iso()
        cursor = db.execute(
            "INSERT INTO attendance"
            " (student_id, class_id, attendance_date, status, notes, created_at, updated_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            (student_id, class_id, attendance_date, status, notes, now, now),
        )
        db.commit()
        return cursor.lastrowid

    return _make_attendance


@pytest.fixture()
def raw_connection(app, database_path):
    """Koneksi mentah tanpa row factory, untuk menguji constraint SQLite.

    Bergantung pada ``app`` agar skema sudah dibuat di file database.
    """
    connection = sqlite3.connect(database_path)
    connection.execute("PRAGMA foreign_keys = ON")
    yield connection
    connection.close()
