"""Smoke test halaman absensi dan riwayat."""

from datetime import date

import pytest


def today_iso() -> str:
    return date.today().isoformat()


@pytest.fixture()
def seeded(client):
    class_id = client.post("/api/classes", json={"class_name": "VII-A"}).get_json()["id"]
    student_id = client.post(
        "/api/students",
        json={"full_name": "Ayu Lestari", "nis": "2026001", "gender": "P",
              "class_id": class_id},
    ).get_json()["id"]
    return class_id, student_id


def test_entry_page_renders_without_selection(client, seeded):
    response = client.get("/attendance")

    assert response.status_code == 200
    assert b"Input Absensi" in response.data
    assert b"Pilih kelas" in response.data


def test_entry_page_lists_active_classes(client, seeded):
    response = client.get("/attendance")

    assert b"VII-A" in response.data


def test_entry_page_shows_roster_for_class_and_date(client, seeded):
    class_id, _ = seeded

    response = client.get(f"/attendance?class_id={class_id}&date={today_iso()}")

    assert response.status_code == 200
    assert b"Ayu Lestari" in response.data
    assert b"Simpan absensi" in response.data


def test_entry_page_shows_four_status_options(client, seeded):
    class_id, _ = seeded

    body = client.get(
        f"/attendance?class_id={class_id}&date={today_iso()}"
    ).data.decode()

    for status in ("hadir", "izin", "sakit", "alpa"):
        assert f'value="{status}"' in body


def test_entry_page_marks_existing_status(client, seeded):
    class_id, student_id = seeded
    client.post(
        "/api/attendance",
        json={"student_id": student_id, "class_id": class_id,
              "attendance_date": today_iso(), "status": "sakit"},
    )

    body = client.get(
        f"/attendance?class_id={class_id}&date={today_iso()}"
    ).data.decode()

    assert "tersimpan" in body

    # Radio untuk status tersimpan harus tercentang.
    sakit_block = body.split('value="sakit"')[1]
    assert "checked" in sakit_block.split(">")[0]


def test_entry_page_empty_roster(client):
    class_id = client.post("/api/classes", json={"class_name": "Kosong"}).get_json()["id"]

    response = client.get(f"/attendance?class_id={class_id}&date={today_iso()}")

    assert response.status_code == 200
    assert b"belum memiliki siswa aktif" in response.data


def test_entry_page_rejects_future_date(client, seeded):
    class_id, _ = seeded
    future = date.today().replace(year=date.today().year + 1).isoformat()

    response = client.get(f"/attendance?class_id={class_id}&date={future}")

    assert response.status_code == 200
    assert b"flash is-error" in response.data


def test_history_page_renders_without_filters(client, seeded):
    response = client.get("/attendance/history")

    assert response.status_code == 200
    assert b"Riwayat Absensi" in response.data
    assert b"Pilih filter" in response.data


def test_history_page_lists_records(client, seeded):
    class_id, student_id = seeded
    client.post(
        "/api/attendance",
        json={"student_id": student_id, "class_id": class_id,
              "attendance_date": today_iso(), "status": "hadir"},
    )

    response = client.get(
        f"/attendance/history?start_date={today_iso()}&end_date={today_iso()}"
    )

    assert response.status_code == 200
    assert b"Ayu Lestari" in response.data
    assert b"hadir" in response.data


def test_history_page_filters_by_status(client, seeded):
    class_id, student_id = seeded
    client.post(
        "/api/attendance",
        json={"student_id": student_id, "class_id": class_id,
              "attendance_date": today_iso(), "status": "alpa"},
    )

    matching = client.get(
        f"/attendance/history?start_date={today_iso()}&end_date={today_iso()}&status=alpa"
    )
    other = client.get(
        f"/attendance/history?start_date={today_iso()}&end_date={today_iso()}&status=hadir"
    )

    assert b"Ayu Lestari" in matching.data
    assert b"Tidak ada absensi" in other.data


def test_history_page_shows_error_for_invalid_range(client, seeded):
    response = client.get(
        "/attendance/history?start_date=2026-12-31&end_date=2026-12-01"
    )

    assert response.status_code == 200
    assert b"flash is-error" in response.data


def test_nav_links_to_attendance(client):
    body = client.get("/classes").data.decode()

    assert "/attendance" in body
    assert "/attendance/history" in body
