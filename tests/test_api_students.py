"""Test REST API siswa."""

import pytest


@pytest.fixture()
def class_id(client):
    return client.post("/api/classes", json={"class_name": "VII-A"}).get_json()["id"]


def create(client, class_id, name="Ayu Lestari", nis="2026001", gender="P"):
    return client.post(
        "/api/students",
        json={"full_name": name, "class_id": class_id, "nis": nis, "gender": gender},
    )


def test_list_returns_array_with_class_name(client, class_id):
    create(client, class_id)

    body = client.get("/api/students").get_json()

    assert len(body) == 1
    assert body[0]["class_name"] == "VII-A"
    assert body[0]["gender"] == "P"


def test_list_filters_by_class(client, class_id):
    other = client.post("/api/classes", json={"class_name": "VIII-B"}).get_json()["id"]
    create(client, class_id, name="Ayu", nis="1")
    create(client, other, name="Budi", nis="2")

    body = client.get(f"/api/students?class_id={class_id}").get_json()

    assert [row["full_name"] for row in body] == ["Ayu"]


def test_list_searches_by_name_and_nis(client, class_id):
    create(client, class_id, name="Ayu Lestari", nis="2026001")
    create(client, class_id, name="Budi Santoso", nis="2026002")

    assert len(client.get("/api/students?q=ayu").get_json()) == 1
    assert len(client.get("/api/students?q=2026002").get_json()) == 1


def test_create_returns_201(client, class_id):
    response = create(client, class_id)

    assert response.status_code == 201
    body = response.get_json()
    assert body["full_name"] == "Ayu Lestari"
    assert body["nis"] == "2026001"
    assert body["class_id"] == class_id


def test_create_duplicate_nis_returns_409(client, class_id):
    create(client, class_id, nis="2026001")

    response = create(client, class_id, name="Budi", nis="2026001")

    assert response.status_code == 409
    assert response.get_json()["error"]["code"] == "duplicate_nis"


def test_create_invalid_gender_returns_400(client, class_id):
    response = create(client, class_id, gender="X")

    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "invalid_gender"


def test_create_with_unknown_class_returns_400(client):
    response = client.post(
        "/api/students", json={"full_name": "Ayu", "class_id": 999999}
    )

    assert response.status_code == 400
    assert "class_id" in response.get_json()["error"]["fields"]


def test_get_detail_returns_student(client, class_id):
    created = create(client, class_id).get_json()

    response = client.get(f"/api/students/{created['id']}")

    assert response.status_code == 200
    assert response.get_json()["full_name"] == "Ayu Lestari"


def test_get_unknown_returns_404(client):
    response = client.get("/api/students/999999")

    assert response.status_code == 404
    assert response.get_json()["error"]["code"] == "not_found"


def test_update_moves_student_to_another_class(client, class_id):
    created = create(client, class_id).get_json()
    other = client.post("/api/classes", json={"class_name": "VIII-B"}).get_json()["id"]

    response = client.put(
        f"/api/students/{created['id']}", json={"class_id": other}
    )

    assert response.status_code == 200
    assert response.get_json()["class_name"] == "VIII-B"


def test_update_unknown_returns_404(client):
    response = client.put("/api/students/999999", json={"full_name": "Ayu"})

    assert response.status_code == 404


def test_delete_without_history_returns_deleted(client, class_id):
    created = create(client, class_id).get_json()

    response = client.delete(f"/api/students/{created['id']}")

    assert response.status_code == 200
    assert response.get_json() == {"id": created["id"], "deleted": True}


def test_delete_with_history_returns_conflict(client, class_id, app):
    created = create(client, class_id).get_json()
    with app.app_context():
        from app.database import get_db

        db = get_db()
        db.execute(
            "INSERT INTO attendance (student_id, class_id, attendance_date,"
            " status, created_at, updated_at) VALUES (?, ?, '2026-12-02',"
            " 'hadir', '2026-12-02T00:00:00Z', '2026-12-02T00:00:00Z')",
            (created["id"], class_id),
        )
        db.commit()

    response = client.delete(f"/api/students/{created['id']}")

    assert response.status_code == 409
    assert response.get_json()["error"]["code"] == "student_has_attendance"
    assert client.get(f"/api/students/{created['id']}").get_json()["is_active"] is True


def test_delete_unknown_returns_404(client):
    response = client.delete("/api/students/999999")

    assert response.status_code == 404
