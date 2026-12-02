"""Smoke test Phase 2: aplikasi bisa dibuat dan health check merespons."""

from app import create_app
from app.config import TestConfig


def test_create_app_uses_given_config():
    app = create_app(TestConfig)
    assert app.config["TESTING"] is True


def test_health_returns_json_ok(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.is_json
    assert response.get_json() == {"status": "ok", "service": "student-attendance"}
