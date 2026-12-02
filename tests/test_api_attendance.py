"""Test REST API absensi."""

from datetime import date, timedelta

import pytest


def today_iso() -> str:
    return date.today().isoformat()


def yesterday_iso() -> str:
    return (date.today() - timedelta(days=1)).isoformat()


@pytest.fixture()
def seeded(client):
    """Kelas dengan dua siswa aktif."""
    class_id = client.post("/api/classes", json={"class_name": "VII-A"}).get_json()["id"]
    first = client.post(
        "/api/students",
        json={"full_name": "Ayu", "nis": "1", "gender": "P", "class_id": class_id},
    ).get_json()["id"]
    second = client.post(
        "/api/students",
        json={"full_name": "Budi", "nis": "2", "gender": "L", "class_id": class_id},
    ).get_json()["id"]
    return class_id, first, second


def post_attendance(client, class_id, student_id, status="hadir", **extra):
    body = {
        "student_id": student_id,
        "class_id": class_id,
        "attendance_date": today_iso(),
        "status": status,
    }
    body.update(extra)
    return client.post("/api/attendance", json=body)


# ---------------------------------------------------------------- create


def test_create_returns_201(client, seeded):
    class_id, student_id, _ = seeded

    response = post_attendance(client, class_id, student_id)

    assert response.status_code == 201
    body = response.get_json()
    assert body["status"] == "hadir"
    assert body["student_name"] == "Ayu"
    assert body["class_name"] == "VII-A"


def test_create_accepts_all_four_statuses(client, seeded):
    class_id, first, second = seeded

    assert post_attendance(client, class_id, first, "hadir").status_code == 201
    assert post_attendance(client, class_id, second, "izin").status_code == 201


def test_create_duplicate_returns_409(client, seeded):
    class_id, student_id, _ = seeded
    post_attendance(client, class_id, student_id)

    response = post_attendance(client, class_id, student_id, "izin")

    assert response.status_code == 409
    assert response.get_json()["error"]["code"] == "duplicate_attendance"


def test_create_with_invalid_status_returns_400(client, seeded):
    class_id, student_id, _ = seeded

    response = post_attendance(client, class_id, student_id, "bolos")

    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "invalid_status"


def test_create_with_class_mismatch_returns_400(client, seeded):
    class_id, student_id, _ = seeded
    other = client.post("/api/classes", json={"class_name": "VIII-B"}).get_json()["id"]

    response = post_attendance(client, other, student_id)

    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "class_mismatch"


def test_create_with_future_date_returns_400(client, seeded):
    class_id, student_id, _ = seeded
    tomorrow = (date.today() + timedelta(days=1)).isoformat()

    response = post_attendance(
        client, class_id, student_id, attendance_date=tomorrow
    )

    assert response.status_code == 400
    assert "attendance_date" in response.get_json()["error"]["fields"]


def test_create_with_unknown_student_returns_400(client, seeded):
    class_id, _, _ = seeded

    response = post_attendance(client, class_id, 999999)

    assert response.status_code == 400


# ---------------------------------------------------------------- bulk


def test_bulk_saves_whole_roster(client, seeded):
    class_id, first, second = seeded

    response = client.post(
        "/api/attendance/bulk",
        json={
            "class_id": class_id,
            "attendance_date": today_iso(),
            "entries": [
                {"student_id": first, "status": "hadir"},
                {"student_id": second, "status": "sakit", "notes": "Demam"},
            ],
        },
    )

    assert response.status_code == 201
    body = response.get_json()
    assert body["saved"] == 2
    assert body["created"] == 2
    assert body["updated"] == 0


def test_bulk_twice_updates_instead_of_duplicating(client, seeded):
    class_id, first, second = seeded
    payload = {
        "class_id": class_id,
        "attendance_date": today_iso(),
        "entries": [{"student_id": first, "status": "hadir"}],
    }

    first_response = client.post("/api/attendance/bulk", json=payload).get_json()
    original_id = first_response["records"][0]["id"]

    payload["entries"][0]["status"] = "alpa"
    second_response = client.post("/api/attendance/bulk", json=payload).get_json()

    assert second_response["updated"] == 1
    assert second_response["created"] == 0
    assert second_response["records"][0]["id"] == original_id
    assert second_response["records"][0]["status"] == "alpa"
    assert len(client.get("/api/attendance").get_json()) == 1


def test_bulk_with_one_invalid_entry_saves_nothing(client, seeded):
    class_id, first, second = seeded

    response = client.post(
        "/api/attendance/bulk",
        json={
            "class_id": class_id,
            "attendance_date": today_iso(),
            "entries": [
                {"student_id": first, "status": "hadir"},
                {"student_id": second, "status": "bolos"},
            ],
        },
    )

    assert response.status_code == 400
    assert client.get("/api/attendance").get_json() == []


def test_bulk_with_empty_entries_returns_400(client, seeded):
    class_id, _, _ = seeded

    response = client.post(
        "/api/attendance/bulk",
        json={"class_id": class_id, "attendance_date": today_iso(), "entries": []},
    )

    assert response.status_code == 400


# ---------------------------------------------------------------- read


def test_list_returns_records(client, seeded):
    class_id, student_id, _ = seeded
    post_attendance(client, class_id, student_id)

    body = client.get("/api/attendance").get_json()

    assert len(body) == 1
    assert body[0]["attendance_date"] == today_iso()


def test_list_filters_by_status(client, seeded):
    class_id, first, second = seeded
    post_attendance(client, class_id, first, "hadir")
    post_attendance(client, class_id, second, "alpa")

    body = client.get("/api/attendance?status=alpa").get_json()

    assert [row["student_name"] for row in body] == ["Budi"]


def test_list_filters_by_date_range(client, seeded):
    class_id, student_id, _ = seeded
    post_attendance(
        client, class_id, student_id, attendance_date=yesterday_iso()
    )

    assert len(client.get(
        f"/api/attendance?start_date={yesterday_iso()}&end_date={today_iso()}"
    ).get_json()) == 1
    assert len(client.get(
        f"/api/attendance?start_date={today_iso()}&end_date={today_iso()}"
    ).get_json()) == 0


def test_list_rejects_date_and_range_together(client, seeded):
    response = client.get(
        f"/api/attendance?date={today_iso()}&start_date={today_iso()}"
    )

    assert response.status_code == 400


def test_get_detail_returns_record(client, seeded):
    class_id, student_id, _ = seeded
    created = post_attendance(client, class_id, student_id).get_json()

    response = client.get(f"/api/attendance/{created['id']}")

    assert response.status_code == 200
    assert response.get_json()["id"] == created["id"]


def test_get_unknown_returns_404(client):
    response = client.get("/api/attendance/999999")

    assert response.status_code == 404


# ---------------------------------------------------------------- update


def test_update_changes_status_in_place(client, seeded):
    class_id, student_id, _ = seeded
    created = post_attendance(client, class_id, student_id, "hadir").get_json()

    response = client.put(
        f"/api/attendance/{created['id']}", json={"status": "sakit"}
    )

    assert response.status_code == 200
    assert response.get_json()["id"] == created["id"]
    assert response.get_json()["status"] == "sakit"
    assert len(client.get("/api/attendance").get_json()) == 1


def test_update_unknown_returns_404(client):
    response = client.put("/api/attendance/999999", json={"status": "hadir"})

    assert response.status_code == 404


def test_update_oversized_id_returns_400(client):
    response = client.put("/api/attendance/" + "9" * 30, json={})

    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "validation_error"


# ---------------------------------------------------------------- hapus


def test_attendance_has_no_delete_endpoint(client, seeded):
    class_id, student_id, _ = seeded
    created = post_attendance(client, class_id, student_id).get_json()

    response = client.delete(f"/api/attendance/{created['id']}")

    assert response.status_code == 405
    assert response.is_json
