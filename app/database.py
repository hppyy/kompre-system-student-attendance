"""Akses koneksi SQLite dan inisialisasi skema."""

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from flask import current_app, g

SCHEMA_PATH = Path(__file__).with_name("schema.sql")


def utcnow_iso() -> str:
    """Timestamp UTC berformat ISO 8601 dengan akhiran ``Z``.

    Dipakai untuk kolom ``created_at`` dan ``updated_at`` agar seluruh
    aplikasi memakai satu format waktu.
    """
    return (
        datetime.now(timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )


def get_db() -> sqlite3.Connection:
    """Mengembalikan koneksi SQLite untuk request/app context aktif.

    Koneksi dibuat sekali per app context lalu disimpan di ``g``.
    Foreign key diaktifkan di setiap koneksi baru karena pragma ini
    bersifat per-koneksi dan default-nya mati di SQLite.
    """
    if "db" not in g:
        database = current_app.config["DATABASE"]

        if database != ":memory:":
            Path(database).parent.mkdir(parents=True, exist_ok=True)

        connection = sqlite3.connect(database)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        g.db = connection

    return g.db


def close_db(exception: BaseException | None = None) -> None:
    """Menutup koneksi pada akhir app context."""
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


def init_db() -> None:
    """Membuat seluruh tabel dan index dari ``schema.sql``.

    Aman dijalankan berulang kali karena semua statement memakai
    ``IF NOT EXISTS``.
    """
    connection = get_db()
    connection.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    connection.commit()


def init_app(app) -> None:
    """Mendaftarkan teardown dan perintah CLI database."""
    app.teardown_appcontext(close_db)

    @app.cli.command("init-db")
    def init_db_command() -> None:
        """Membuat skema database."""
        init_db()
        print(f"Database diinisialisasi: {app.config['DATABASE']}")
