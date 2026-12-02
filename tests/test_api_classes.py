"""Test REST API kelas."""

import json


def create(client, name="VII-A"):
    return client.post("/api/classes", json={"class_name": name})


def test_list_returns_array(client):
    create(client, "VII-A")
    create(client, "VIII-B")

    response = client.get("/api/classes")

    assert response.status_code == 200
    assert response.is_json
    body = response.get_json()
    assert [row["class_name"] for row in body] == ["VII-A", "VIII-B"]


def test_list_includes_student_count(client, app):
    from app.database import get_db

    create(client, "VII-A")
    with app.app_context():
        db = get_db()
        db.execute(
            "INSERT INTO students (nis, full_name, gender, class_id, is_active,"
            " created_at, updated_at) VALUES ('1', 'Ayu', 'P', 1, 1,"
            " '2026-12-02T00:00:00Z', '2026-12-02T00:00:00Z')"
        )
        db.commit()

    body = client.get("/api/classes").get_json()

    assert body[0]["student_count"] == 1


def test_list_filters_by_search(client):
    create(client, "VII-A")
    create(client, "VIII-B")

    body = client.get("/api/classes?q=viii").get_json()

    assert [row["class_name"] for row in body] == ["VIII-B"]


def test_list_can_include_inactive(client):
    created = create(client, "VII-A").get_json()
    client.put(f"/api/classes/{created['id']}", json={"is_active": False})

    assert client.get("/api/classes").get_json() == []
    assert len(client.get("/api/classes?include_inactive=true").get_json()) == 1


def test_create_returns_201_and_body(client):
    response = create(client, "VII-A")

    assert response.status_code == 201
    body = response.get_json()
    assert body["class_name"] == "VII-A"
    assert body["is_active"] is True
    assert "created_at" in body


def test_create_duplicate_returns_409(client):
    create(client, "VII-A")

    response = create(client, "VII-A")

    assert response.status_code == 409
    assert response.get_json()["error"]["code"] == "duplicate_class"


def test_create_without_name_returns_400(client):
    response = client.post("/api/classes", json={})

    assert response.status_code == 400
    assert response.get_json()["error"]["fields"]["class_name"]


def test_create_with_non_json_body_returns_415(client):
    response = client.post(
        "/api/classes", data="class_name=VII-A", content_type="text/plain"
    )

    assert response.status_code == 415
    assert response.get_json()["error"]["code"] == "unsupported_media_type"


def test_get_detail_returns_class(client):
    created = create(client, "VII-A").get_json()

    response = client.get(f"/api/classes/{created['id']}")

    assert response.status_code == 200
    assert response.get_json()["class_name"] == "VII-A"


def test_get_unknown_returns_404_json(client):
    response = client.get("/api/classes/999999")

    assert response.status_code == 404
    assert response.get_json()["error"]["code"] == "not_found"


def test_get_oversized_id_returns_400_json(client):
    response = client.get("/api/classes/" + "9" * 30)

    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "validation_error"


def test_update_returns_updated_class(client):
    created = create(client, "VII-A").get_json()

    response = client.put(
        f"/api/classes/{created['id']}", json={"class_name": "VII-B"}
    )

    assert response.status_code == 200
    assert response.get_json()["class_name"] == "VII-B"


def test_update_unknown_returns_404(client):
    response = client.put("/api/classes/999999", json={"class_name": "VII-B"})

    assert response.status_code == 404


def test_update_cannot_deactivate_class_with_active_students(client):
    created = create(client, "VII-A").get_json()
    client.post(
        "/api/students",
        json={"full_name": "Ayu", "class_id": created["id"]},
    )

    response = client.put(
        f"/api/classes/{created['id']}", json={"is_active": False}
    )

    assert response.status_code == 409
    assert response.get_json()["error"]["code"] == "class_not_empty"


def test_delete_with_students_returns_409(client, app):
    created = create(client, "VII-A").get_json()
    with app.app_context():
        from app.database import get_db

        db = get_db()
        db.execute(
            "INSERT INTO students (nis, full_name, gender, class_id, is_active,"
            " created_at, updated_at) VALUES ('1', 'Ayu', 'P', ?, 1,"
            " '2026-12-02T00:00:00Z', '2026-12-02T00:00:00Z')",
            (created["id"],),
        )
        db.commit()

    response = client.delete(f"/api/classes/{created['id']}")

    assert response.status_code == 409
    assert response.get_json()["error"]["code"] == "class_not_empty"


def test_delete_empty_class_returns_deleted(client):
    created = create(client, "VII-A").get_json()

    response = client.delete(f"/api/classes/{created['id']}")

    assert response.status_code == 200
    assert response.get_json() == {"id": created["id"], "deleted": True}


def test_delete_class_with_history_returns_deactivated(client, app):
    created = create(client, "VII-A").get_json()
    with app.app_context():
        from app.database import get_db

        db = get_db()
        db.execute(
            "INSERT INTO students (nis, full_name, gender, class_id, is_active,"
            " created_at, updated_at) VALUES ('1', 'Ayu', 'P', ?, 1,"
            " '2026-12-02T00:00:00Z', '2026-12-02T00:00:00Z')",
            (created["id"],),
        )
        db.execute(
            "INSERT INTO attendance (student_id, class_id, attendance_date,"
            " status, created_at, updated_at) VALUES (1, ?, '2026-12-02',"
            " 'hadir', '2026-12-02T00:00:00Z', '2026-12-02T00:00:00Z')",
            (created["id"],),
        )
        db.execute("UPDATE students SET is_active = 0")
        db.commit()

    response = client.delete(f"/api/classes/{created['id']}")

    assert response.status_code == 200
    assert response.get_json() == {"id": created["id"], "deactivated": True}


def test_delete_unknown_returns_404(client):
    response = client.delete("/api/classes/999999")

    assert response.status_code == 404
