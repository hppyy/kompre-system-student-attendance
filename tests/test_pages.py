"""Smoke test halaman kelas dan siswa."""

import pytest


@pytest.fixture()
def seeded(client):
    """Satu kelas dan satu siswa untuk halaman detail."""
    class_id = client.post("/api/classes", json={"class_name": "VII-A"}).get_json()["id"]
    student_id = client.post(
        "/api/students",
        json={
            "full_name": "Ayu Lestari",
            "nis": "2026001",
            "gender": "P",
            "class_id": class_id,
        },
    ).get_json()["id"]
    return class_id, student_id


def test_classes_page_renders(client):
    response = client.get("/classes")

    assert response.status_code == 200
    assert b"Data Kelas" in response.data


def test_classes_page_lists_class_and_count(client, seeded):
    response = client.get("/classes")

    assert b"VII-A" in response.data
    assert b"Siswa aktif" in response.data


def test_classes_page_empty_state(client):
    response = client.get("/classes")

    assert b"Belum ada kelas" in response.data


def test_classes_page_search_filters(client, seeded):
    client.post("/api/classes", json={"class_name": "VIII-B"})

    response = client.get("/classes?q=VIII")
    body = response.data.decode()

    # Placeholder form memuat "Contoh: VII-A", jadi periksa baris tabel saja.
    rows = body.split("<tbody>")[1].split("</tbody>")[0]

    assert "VIII-B" in rows
    assert "VII-A" not in rows


def test_class_detail_shows_roster(client, seeded):
    class_id, _ = seeded

    response = client.get(f"/classes/{class_id}")

    assert response.status_code == 200
    assert b"Ayu Lestari" in response.data
    assert b"Roster siswa" in response.data


def test_class_detail_unknown_returns_404_page(client):
    response = client.get("/classes/999999")

    assert response.status_code == 404
    assert b"tidak ditemukan" in response.data.lower()


def test_students_page_renders(client, seeded):
    response = client.get("/students")

    assert response.status_code == 200
    assert b"Data Siswa" in response.data
    assert b"Ayu Lestari" in response.data


def test_students_page_empty_state(client):
    response = client.get("/students")

    assert b"Belum ada siswa" in response.data


def test_students_page_filter_by_class(client, seeded):
    class_id, _ = seeded
    other = client.post("/api/classes", json={"class_name": "VIII-B"}).get_json()["id"]
    client.post(
        "/api/students", json={"full_name": "Budi", "class_id": other, "nis": "2"}
    )

    response = client.get(f"/students?class_id={class_id}")

    assert b"Ayu Lestari" in response.data
    assert b"Budi" not in response.data


def test_student_detail_shows_profile_and_summary(client, seeded, app):
    _, student_id = seeded
    with app.app_context():
        from app.database import get_db

        db = get_db()
        db.execute(
            "INSERT INTO attendance (student_id, class_id, attendance_date,"
            " status, created_at, updated_at) VALUES (?, 1, '2026-12-02',"
            " 'hadir', '2026-12-02T00:00:00Z', '2026-12-02T00:00:00Z')",
            (student_id,),
        )
        db.commit()

    response = client.get(f"/students/{student_id}")

    assert response.status_code == 200
    assert b"2026001" in response.data
    assert b"Ringkasan absensi" in response.data
    assert b"100.0%" in response.data


def test_student_detail_without_attendance(client, seeded):
    _, student_id = seeded

    response = client.get(f"/students/{student_id}")

    assert b"Belum ada catatan absensi" in response.data


def test_student_detail_unknown_returns_404_page(client):
    response = client.get("/students/999999")

    assert response.status_code == 404


def test_static_css_is_served(client):
    response = client.get("/static/css/app.css")

    assert response.status_code == 200
    assert b"--accent" in response.data


def test_static_js_is_served(client):
    response = client.get("/static/js/app.js")

    assert response.status_code == 200
    assert b"callApi" in response.data
