"""Smoke test halaman rekap dan laporan."""

from datetime import date

import pytest


def today_iso() -> str:
    return date.today().isoformat()


def month_start_iso() -> str:
    return date.today().replace(day=1).isoformat()


@pytest.fixture()
def seeded(client):
    class_id = client.post("/api/classes", json={"class_name": "VII-A"}).get_json()["id"]
    student_id = client.post(
        "/api/students",
        json={"full_name": "Ayu Lestari", "nis": "2026001", "gender": "P",
              "class_id": class_id},
    ).get_json()["id"]

    response = client.post(
        "/api/attendance",
        json={"student_id": student_id, "class_id": class_id,
              "attendance_date": "2026-11-02", "status": "hadir"},
    )
    assert response.status_code == 201

    return {"class_id": class_id, "student_id": student_id}


# ---------------------------------------------------------------- rekap


def test_recap_page_renders(client, seeded):
    response = client.get("/recap")

    assert response.status_code == 200
    assert b"Rekap Absensi" in response.data


def test_recap_page_defaults_to_current_month(client, seeded):
    body = client.get("/recap").data.decode()

    assert month_start_iso() in body
    assert today_iso() in body


def test_recap_page_shows_totals_and_four_statuses(client, seeded):
    body = client.get(
        "/recap?start_date=2026-11-01&end_date=2026-11-30"
    ).data.decode()

    assert "Total per status" in body
    for status in ("hadir", "izin", "sakit", "alpa"):
        assert f"badge-status-{status}" in body
    assert "Rekap per siswa" in body


def test_recap_page_lists_student_rows(client, seeded):
    body = client.get(
        "/recap?start_date=2026-11-01&end_date=2026-11-30"
    ).data.decode()

    assert "Ayu Lestari" in body
    assert "2026001" in body
    assert "VII-A" in body


def test_recap_page_filters_by_class(client, seeded):
    with_class = client.get(
        "/recap?start_date=2026-11-01&end_date=2026-11-30"
        f"&class_id={seeded['class_id']}"
    ).data.decode()
    other_class = client.get(
        "/recap?start_date=2026-11-01&end_date=2026-11-30"
        f"&class_id={seeded['class_id'] + 999}"
    ).data.decode()

    # Nama siswa juga muncul di dropdown filter, jadi yang diperiksa adalah
    # bagian tabel hasil rekap saja.
    assert "Ayu Lestari" in with_class.split("Rekap per siswa")[1]
    assert "Ayu Lestari" not in other_class.split("Rekap per siswa")[1]


def test_recap_page_filters_by_student(client, seeded):
    body = client.get(
        "/recap?start_date=2026-11-01&end_date=2026-11-30"
        f"&student_id={seeded['student_id']}"
    ).data.decode()

    assert "Ayu Lestari" in body


def test_recap_page_shows_empty_state(client):
    response = client.get(
        "/recap?start_date=2026-11-01&end_date=2026-11-30"
    )

    assert response.status_code == 200
    assert b"Tidak ada absensi pada rentang ini" in response.data


def test_recap_page_shows_error_and_falls_back_for_invalid_range(client, seeded):
    response = client.get("/recap?start_date=2026-12-31&end_date=2026-12-01")
    body = response.data.decode()

    assert response.status_code == 200
    assert "flash is-error" in body
    # Fallback memakai bulan berjalan, bukan input yang salah.
    assert month_start_iso() in body


def test_recap_page_ignores_blank_class_filter(client, seeded):
    response = client.get(
        "/recap?start_date=2026-11-01&end_date=2026-11-30&class_id="
    )

    assert response.status_code == 200
    assert b"Ayu Lestari" in response.data


# ---------------------------------------------------------------- laporan


def test_report_page_renders(client, seeded):
    response = client.get("/report")

    assert response.status_code == 200
    assert b"Laporan Periode" in response.data


def test_report_page_defaults_to_monthly(client, seeded):
    body = client.get("/report").data.decode()

    assert "Laporan Bulanan" in body
    assert month_start_iso() in body


def test_report_page_weekly(client, seeded):
    body = client.get("/report?period=weekly&date=2026-11-04").data.decode()

    assert "Laporan Mingguan" in body
    assert "2026-11-02" in body
    assert "2026-11-08" in body


def test_report_page_custom_range(client, seeded):
    body = client.get(
        "/report?period=custom&start_date=2026-11-02&end_date=2026-11-02"
    ).data.decode()

    assert "Laporan Kustom" in body
    assert "2026-11-02" in body


def test_report_page_custom_without_dates_shows_error_and_falls_back(client, seeded):
    response = client.get("/report?period=custom")
    body = response.data.decode()

    assert response.status_code == 200
    assert "flash is-error" in body
    assert "Laporan Bulanan" in body


def test_report_page_shows_per_class_table(client, seeded):
    body = client.get("/report?period=monthly&date=2026-11-15").data.decode()

    assert "Per kelas" in body
    assert "VII-A" in body
    assert "Recorded" in body


def test_report_page_shows_empty_state(client):
    response = client.get("/report?period=monthly&date=2027-01-15")

    assert response.status_code == 200
    assert b"Tidak ada absensi pada periode ini" in response.data


def test_report_page_has_print_button_and_hides_it_from_print(client, seeded):
    body = client.get("/report").data.decode()

    assert 'id="print-report"' in body
    assert "no-print" in body


def test_report_page_names_selected_class(client, seeded):
    body = client.get(
        f"/report?period=monthly&date=2026-11-15&class_id={seeded['class_id']}"
    ).data.decode()

    assert "kelas VII-A" in body


def test_nav_links_to_recap_and_report(client):
    body = client.get("/classes").data.decode()

    assert 'href="/recap"' in body
    assert 'href="/report"' in body
    assert "Rekap" in body
    assert "Laporan" in body