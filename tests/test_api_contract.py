"""Audit kontrak REST API: filter kosong, urutan, PUT kosong, dan error HTTP.

Test di file ini menegakkan aturan yang sebelumnya hanya tersirat di
`docs/api-specification.md`, sehingga perilaku nyata dan dokumen tidak
bisa menyimpang tanpa ada test yang gagal.
"""

from datetime import date

import pytest


@pytest.fixture()
def samples(client):
    """Satu kelas, satu siswa, dua absensi dengan urutan tanggal terbalik."""
    class_id = client.post(
        "/api/classes", json={"class_name": "VII-A"}
    ).get_json()["id"]
    student_id = client.post(
        "/api/students",
        json={"full_name": "Ayu", "nis": "1", "gender": "P", "class_id": class_id},
    ).get_json()["id"]

    newer = client.post(
        "/api/attendance",
        json={
            "student_id": student_id,
            "class_id": class_id,
            "attendance_date": "2026-11-03",
            "status": "hadir",
        },
    ).get_json()
    client.post(
        "/api/attendance",
        json={
            "student_id": student_id,
            "class_id": class_id,
            "attendance_date": "2026-11-02",
            "status": "izin",
        },
    )

    return {
        "class_id": class_id,
        "student_id": student_id,
        "attendance_id": newer["id"],
    }


# ---------------------------------------------------------------- filtering


def test_attendance_blank_filters_are_ignored(client, samples):
    response = client.get(
        "/api/attendance?date=&class_id=&student_id=&status="
        "&start_date=&end_date="
    )

    assert response.status_code == 200
    assert len(response.get_json()) == 2


def test_attendance_blank_date_does_not_conflict_with_range(client, samples):
    response = client.get(
        "/api/attendance?date=&start_date=2026-11-01&end_date=2026-11-30"
    )

    assert response.status_code == 200
    assert len(response.get_json()) == 2


def test_students_blank_class_filter_is_ignored(client, samples):
    response = client.get("/api/students?class_id=")

    assert response.status_code == 200
    assert [row["full_name"] for row in response.get_json()] == ["Ayu"]


def test_dashboard_blank_date_uses_today(client):
    response = client.get("/api/dashboard?date=")

    assert response.status_code == 200
    assert response.get_json()["date"] == date.today().isoformat()


def test_dashboard_blank_date_does_not_conflict_with_range(client):
    response = client.get(
        "/api/dashboard?date=&start_date=2026-11-01&end_date=2026-11-30"
    )

    assert response.status_code == 200
    assert response.get_json()["date"] is None


# ---------------------------------------------------------------- urutan


def test_attendance_list_orders_by_date_then_id(client, samples):
    body = client.get("/api/attendance").get_json()

    assert [row["attendance_date"] for row in body] == [
        "2026-11-02",
        "2026-11-03",
    ]
    assert body[0]["id"] > body[1]["id"]


# ---------------------------------------------------------------- PUT kosong


def test_put_empty_body_is_accepted_and_changes_nothing(client, samples):
    updated_class = client.put(f"/api/classes/{samples['class_id']}", json={})
    updated_student = client.put(f"/api/students/{samples['student_id']}", json={})
    updated_attendance = client.put(
        f"/api/attendance/{samples['attendance_id']}", json={}
    )

    assert updated_class.status_code == 200
    assert updated_student.status_code == 200
    assert updated_attendance.status_code == 200

    assert updated_class.get_json()["class_name"] == "VII-A"
    assert updated_student.get_json()["full_name"] == "Ayu"
    assert updated_attendance.get_json()["status"] == "hadir"


# ---------------------------------------------------------------- error HTTP


def test_invalid_json_with_json_content_type_is_400(client):
    response = client.post(
        "/api/classes", data="{", content_type="application/json"
    )

    assert response.status_code == 400
    assert response.is_json
    assert response.get_json()["error"]["code"] == "validation_error"


def test_oversized_payload_returns_413_json(client):
    response = client.post(
        "/api/classes",
        data=b"x" * (1024 * 1024 + 1),
        content_type="application/json",
    )

    assert response.status_code == 413
    assert response.is_json
    assert response.get_json()["error"]["code"] == "payload_too_large"


def test_non_numeric_path_id_returns_404_json(client):
    response = client.get("/api/classes/abc")

    assert response.status_code == 404
    assert response.is_json
    assert response.get_json()["error"]["code"] == "not_found"


def test_path_id_zero_is_validation_error_not_404(client):
    response = client.get("/api/classes/0")

    assert response.status_code == 400
    assert response.is_json
    assert response.get_json()["error"]["code"] == "validation_error"