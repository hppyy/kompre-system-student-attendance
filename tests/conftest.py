"""Fixture bersama untuk seluruh test."""

import pytest

from app import create_app
from app.config import TestConfig


@pytest.fixture()
def app():
    """Aplikasi dengan konfigurasi test (database sementara)."""
    return create_app(TestConfig)


@pytest.fixture()
def client(app):
    """Flask test client."""
    return app.test_client()
