"""Test handler error JSON untuk jalur /api."""

import pytest

from app import create_app
from app.config import TestConfig
from app.errors import ApiError


@pytest.fixture()
def api_app(database_path):
    """Aplikasi TESTING dengan satu route tambahan untuk memicu error."""

    class TestingConfig(TestConfig):
        DATABASE = database_path

    application = create_app(TestingConfig)

    @application.get("/api/_boom")
    def boom():
        raise ApiError("duplicate_attendance", "Sudah tercatat.", http_status=409)

    @application.get("/api/_ping")
    def ping():
        return {"ok": True}

    return application


def test_api_error_returns_structured_json(api_app):
    response = api_app.test_client().get("/api/_boom")

    assert response.status_code == 409
    assert response.is_json
    assert response.get_json()["error"]["code"] == "duplicate_attendance"


def test_unknown_api_route_returns_json_404(api_app):
    response = api_app.test_client().get("/api/tidak-ada")

    assert response.status_code == 404
    assert response.is_json
    assert response.get_json()["error"]["code"] == "not_found"


def test_api_404_body_has_no_traceback(api_app):
    response = api_app.test_client().get("/api/tidak-ada")

    assert "Traceback" not in response.get_data(as_text=True)


def test_method_not_allowed_returns_json(api_app):
    response = api_app.test_client().post("/api/_ping")

    assert response.status_code == 405
    assert response.is_json
    assert response.get_json()["error"]["code"] == "method_not_allowed"


def test_http_404_message_is_indonesian(api_app):
    body = api_app.test_client().get("/api/tidak-ada").get_json()

    assert body["error"]["message"] == "Alamat yang diminta tidak ditemukan."


def test_http_405_message_is_indonesian(api_app):
    body = api_app.test_client().post("/api/_ping").get_json()

    assert body["error"]["message"] == "Method tidak didukung untuk alamat ini."


def test_non_api_404_stays_html(api_app):
    response = api_app.test_client().get("/halaman-tidak-ada")

    assert response.status_code == 404
    assert not response.is_json
