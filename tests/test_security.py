"""Test dasar keamanan: SQL injection, mass assignment, dan escaping HTML.

Test ini menegakkan klaim keamanan yang selama ini hanya tersirat:
nilai dari klien tidak pernah masuk ke string SQL, field yang dikelola
server tidak bisa ditimpa lewat payload, dan teks pengguna di-escape saat
dirender ke HTML.
"""

import pytest


@pytest.fixture()
def class_id(client):
    return client.post(
        "/api/classes", json={"class_name": "VII-A"}
    ).get_json()["id"]


@pytest.fixture()
def student_id(client, class_id):
    return client.post(
        "/api/students", json={"full_name": "Ayu", "class_id": class_id}
    ).get_json()["id"]


# ---------------------------------------------------------------- SQL injection


def test_class_search_does_not_bypass_filter(client, class_id):
    response = client.get("/api/classes", query_string={"q": "' OR '1'='1"})

    assert response.status_code == 200
    assert response.get_json() == []


def test_student_search_does_not_bypass_filter(client, class_id, student_id):
    response = client.get("/api/students", query_string={"q": "' OR '1'='1"})

    assert response.status_code == 200
    assert response.get_json() == []


def test_student_class_filter_payload_is_rejected(client, class_id):
    response = client.get("/api/students", query_string={"class_id": "1 OR 1=1"})

    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "validation_error"


def test_attendance_status_payload_is_rejected(client):
    response = client.get(
        "/api/attendance", query_string={"status": "' OR '1'='1"}
    )

    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "invalid_status"


def test_attendance_date_payload_is_rejected(client):
    response = client.get(
        "/api/attendance", query_string={"date": "2026-11-02' OR '1'='1"}
    )

    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "validation_error"


def test_sql_payload_in_class_name_is_stored_literally(client):
    payload = "x'); DROP TABLE classes; --"

    created = client.post("/api/classes", json={"class_name": payload})

    assert created.status_code == 201
    body = created.get_json()
    assert body["class_name"] == payload

    listed = client.get("/api/classes")
    assert listed.status_code == 200
    assert [row["class_name"] for row in listed.get_json()] == [payload]
    assert client.get(f"/api/classes/{body['id']}").status_code == 200


# ---------------------------------------------------------------- mass assignment


def test_create_class_ignores_client_supplied_id_and_status(client):
    body = client.post(
        "/api/classes",
        json={"class_name": "VII-A", "id": 999, "is_active": False},
    ).get_json()

    assert body["id"] != 999
    assert body["is_active"] is True


def test_create_student_ignores_server_managed_fields(client, class_id):
    body = client.post(
        "/api/students",
        json={
            "full_name": "Ayu",
            "class_id": class_id,
            "is_active": False,
            "created_at": "1999-01-01T00:00:00Z",
        },
    ).get_json()

    assert body["is_active"] is True
    assert body["created_at"] != "1999-01-01T00:00:00Z"


def test_update_does_not_change_attendance_id(client, class_id, student_id):
    created = client.post(
        "/api/attendance",
        json={
            "student_id": student_id,
            "class_id": class_id,
            "attendance_date": "2026-11-02",
            "status": "hadir",
        },
    ).get_json()

    updated = client.put(
        f"/api/attendance/{created['id']}",
        json={"id": 4242, "status": "izin"},
    ).get_json()

    assert updated["id"] == created["id"]
    assert updated["status"] == "izin"


# ---------------------------------------------------------------- XSS


def test_student_name_is_escaped_in_html(client, class_id):
    name = '<script>alert("x")</script>'

    created = client.post(
        "/api/students", json={"full_name": name, "class_id": class_id}
    )

    assert created.status_code == 201
    body = client.get("/students").data.decode()
    assert "<script>alert" not in body
    assert "&lt;script&gt;" in body