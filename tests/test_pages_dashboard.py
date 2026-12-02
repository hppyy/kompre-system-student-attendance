"""Smoke test halaman dashboard."""

from datetime import date, timedelta

import pytest


def today_iso() -> str:
    return date.today().isoformat()


def yesterday_iso() -> str:
    return (date.today() - timedelta(days=1)).isoformat()


@pytest.fixture()
def seeded(client):
    class_id = client.post("/api/classes", json={"class_name": "VII-A"}).get_json()["id"]
    other_class = client.post("/api/classes", json={"class_name": "VII-B"}).get_json()["id"]

    ayu = client.post(
        "/api/students",
        json={"full_name": "Ayu Lestari", "nis": "2026001", "gender": "P",
              "class_id": class_id},
    ).get_json()["id"]
    client.post(
        "/api/students",
        json={"full_name": "Budi Santoso", "nis": "2026002", "gender": "L",
              "class_id": class_id},
    )
    # absensi hanya untuk Ayu; Budi dan siswa kelas lain belum tercatat
    client.post(
        "/api/attendance",
        json={"student_id": ayu, "class_id": class_id,
              "attendance_date": today_iso(), "status": "hadir"},
    )

    return {"class_id": class_id, "other_class": other_class, "ayu": ayu}


def test_dashboard_page_renders(client, seeded):
    response = client.get("/")

    assert response.status_code == 200
    assert b"Dashboard" in response.data


def test_dashboard_page_shows_class_and_student_counts(client, seeded):
    body = client.get("/").data.decode()

    assert "Kelas aktif" in body
    assert "Siswa aktif" in body
    # Dua kelas dan dua siswa aktif, masing-masing dengan total yang sama.
    assert "dari 2 kelas" in body
    assert "dari 2 siswa" in body


def test_dashboard_page_marks_period_as_today_by_default(client, seeded):
    body = client.get("/").data.decode()

    assert f"pada {today_iso()}" in body


def test_dashboard_page_shows_all_four_statuses(client, seeded):
    body = client.get("/").data.decode()

    for status in ("hadir", "izin", "sakit", "alpa"):
        assert f"badge-status-{status}" in body


def test_dashboard_page_shows_percentage_column(client, seeded):
    body = client.get("/").data.decode()

    assert "Persentase" in body
    assert "100.0%" in body


def test_dashboard_page_lists_unrecorded_students(client, seeded):
    body = client.get("/").data.decode()

    assert "Siswa belum tercatat" in body
    assert "Budi Santoso" in body


def test_dashboard_page_does_not_list_recorded_students_as_unrecorded(client, seeded):
    body = client.get("/").data.decode()
    section = body.split("Siswa belum tercatat")[1]

    # Ayu sudah tercatat; namanya hanya boleh muncul sebagai bagian dari
    # tabel absensi lain, bukan di daftar belum tercatat.
    assert "Ayu Lestari" not in section


def test_dashboard_page_links_unrecorded_student_to_entry_form(client, seeded):
    body = client.get("/").data.decode()
    section = body.split("Siswa belum tercatat")[1]

    assert f"class_id={seeded['class_id']}" in section
    assert f"date={today_iso()}" in section
    assert "Isi absensi" in section


def test_dashboard_page_says_all_recorded_when_empty(client):
    class_id = client.post("/api/classes", json={"class_name": "VII-A"}).get_json()["id"]
    student = client.post(
        "/api/students",
        json={"full_name": "Ayu", "nis": "1", "gender": "P", "class_id": class_id},
    ).get_json()["id"]
    client.post(
        "/api/attendance",
        json={"student_id": student, "class_id": class_id,
              "attendance_date": today_iso(), "status": "hadir"},
    )

    response = client.get("/")

    assert response.status_code == 200
    assert b"Semua siswa aktif sudah punya absensi" in response.data


def test_dashboard_page_accepts_date_parameter(client, seeded):
    response = client.get(f"/?date={yesterday_iso()}")

    assert response.status_code == 200
    assert yesterday_iso().encode() in response.data


def test_dashboard_page_range_mode_hides_unrecorded_section(client, seeded):
    response = client.get(f"/?start_date={yesterday_iso()}&end_date={today_iso()}")
    body = response.data.decode()

    assert response.status_code == 200
    assert "Siswa belum tercatat" not in body
    assert "tidak berlaku untuk rentang" in body


def test_dashboard_page_shows_error_for_invalid_range(client, seeded):
    response = client.get("/?start_date=2026-12-31&end_date=2026-12-01")

    assert response.status_code == 200
    assert b"flash is-error" in response.data


def test_dashboard_page_falls_back_to_today_after_invalid_input(client, seeded):
    body = client.get("/?date=bukan-tanggal").data.decode()

    assert "flash is-error" in body
    assert today_iso() in body


def test_nav_links_to_dashboard(client):
    body = client.get("/classes").data.decode()

    assert 'href="/"' in body
    assert "Dashboard" in body