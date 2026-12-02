"""Konfigurasi aplikasi.

Semua nilai yang sensitif dibaca dari environment variable agar tidak ada
secret yang masuk ke repository.
"""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


class Config:
    """Konfigurasi default untuk pengembangan lokal."""

    # Kunci sesi Flask. Nilai fallback hanya untuk development.
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-jangan-dipakai-di-produksi")

    # Lokasi file SQLite. Bisa dioverride lewat DATABASE.
    DATABASE = os.environ.get("DATABASE") or str(BASE_DIR / "instance" / "attendance.db")

    # Batas ukuran body request (1 MB) cukup untuk satu roster kelas.
    MAX_CONTENT_LENGTH = 1024 * 1024


class TestConfig(Config):
    """Konfigurasi pytest: database sementara dan error tidak ditelan."""

    TESTING = True
    SECRET_KEY = "test-secret-key"
    DATABASE = os.environ.get("TEST_DATABASE") or ":memory:"
