"""Test REST API dashboard."""

from datetime import date, timedelta

import pytest


def today_iso() -> str:
    return date.today().isoformat()


def tomorrow_iso() -> str:
    return (date.today() + timedelta(days=1)).isoformat()


@pytest.fixture()
def seeded(client):
    """Dua kelas, tiga siswa aktif, satu siswa nonaktif, dua absensi hari ini."""
    first_class = client.post("/api/classes", json={"class_name": "VII-A"}).get_json()["id"]
    second_class = client.post("/api/classes", json={"class_name": "VII-B"}).get_json()["id"]

    ayu = client.post(
        "/api/students",
        json={"full_name": "Ayu", "nis": "1", "gender": "P", "class_id": first_class},
    ).get_json()["id"]
    budi = client.post(
        "/api/students",
        json={"full_name": "Budi", "nis": "2", "gender": "L", "class_id": first_class},
    ).get_json()["id"]
    citra = client.post(
        "/api/students",
        json={"full_name": "Citra", "nis": "3", "gender": "P", "class_id": second_class},
    ).get_json()["id"]
    dedi = client.post(
        "/api/students",
        json={"full_name": "Dedi", "nis": "4", "gender": "L", "class_id": second_class},
    ).get_json()["id"]

    client.post(
        "/api/attendance",
        json={"student_id": ayu, "class_id": first_class,
              "attendance_date": today_iso(), "status": "hadir"},
    )
    client.post(
        "/api/attendance",
        json={"student_id": citra, "class_id": second_class,
              "attendance_date": today_iso(), "status": "sakit"},
    )

    # Dedi diberi absensi kemarin lalu dihapus: karena punya histori, ia
    # menjadi NONAKTIF (bukan hard delete) sehingga tidak boleh muncul di
    # daftar belum tercatat hari ini.
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    client.post(
        "/api/attendance",
        json={"student_id": dedi, "class_id": second_class,
              "attendance_date": yesterday, "status": "hadir"},
    )
    response = client.put(f"/api/students/{dedi}", json={"is_active": False})
    assert response.status_code == 200

    return {
        "classes": [first_class, second_class],
        "students": [ayu, budi, citra, dedi],
    }


# ---------------------------------------------------------------- bentuk JSON


def test_dashboard_returns_expected_shape(client, seeded):
    body = client.get("/api/dashboard").get_json()

    assert set(body) == {
        "date",
        "start_date",
        "end_date",
        "classes",
        "students",
        "attendance",
        "unrecorded_students",
        "percentage",
    }
    assert body["date"] == today_iso()
    assert body["classes"] == {"total": 2, "active": 2}
    assert body["students"] == {"total": 4, "active": 3}
    assert set(body["attendance"]) == {
        "hadir", "izin", "sakit", "alpa", "recorded", "unrecorded"
    }


def test_dashboard_counts_match_persisted_records(client, seeded):
    body = client.get("/api/dashboard").get_json()

    assert body["attendance"]["hadir"] == 1
    assert body["attendance"]["sakit"] == 1
    assert body["attendance"]["izin"] == 0
    assert body["attendance"]["alpa"] == 0
    assert body["attendance"]["recorded"] == 2
    # satu siswa aktif (Budi) belum tercatat; Dedi nonaktif tidak dihitung
    assert body["attendance"]["unrecorded"] == 1

    persisted = client.get(f"/api/attendance?date={today_iso()}").get_json()
    assert len(persisted) == body["attendance"]["recorded"]


def test_dashboard_lists_exactly_the_unrecorded_active_students(client, seeded):
    body = client.get("/api/dashboard").get_json()

    assert [row["full_name"] for row in body["unrecorded_students"]] == ["Budi"]
    assert body["attendance"]["unrecorded"] == len(body["unrecorded_students"])


def test_dashboard_unrecorded_list_excludes_inactive_students(client, seeded):
    names = [row["full_name"] for row in client.get("/api/dashboard").get_json()["unrecorded_students"]]

    assert "Dedi" not in names


def test_dashboard_unrecorded_list_includes_student_and_class(client, seeded):
    row = client.get("/api/dashboard").get_json()["unrecorded_students"][0]

    assert row["nis"] == "2"
    assert row["full_name"] == "Budi"
    assert row["class_name"] == "VII-A"
    assert row["class_id"] == seeded["classes"][0]


def test_dashboard_percentages_sum_to_100_when_records_exist(client, seeded):
    body = client.get("/api/dashboard").get_json()

    assert body["percentage"]["hadir"] == 50.0
    assert body["percentage"]["sakit"] == 50.0
    assert sum(body["percentage"].values()) == pytest.approx(100.0)


def test_dashboard_empty_database_has_zero_percentages(client):
    body = client.get("/api/dashboard").get_json()

    assert body["attendance"]["recorded"] == 0
    assert body["attendance"]["unrecorded"] == 0
    assert body["unrecorded_students"] == []
    assert body["percentage"] == {"hadir": 0.0, "izin": 0.0, "sakit": 0.0, "alpa": 0.0}


# ---------------------------------------------------------------- filter tanggal


def test_dashboard_accepts_explicit_date(client, seeded):
    body = client.get("/api/dashboard?date=2026-11-15").get_json()

    assert body["date"] == "2026-11-15"
    assert body["attendance"]["recorded"] == 0
    assert body["attendance"]["unrecorded"] == 3


def test_dashboard_counts_records_on_a_historical_date(client, seeded):
    yesterday = (date.today() - timedelta(days=1)).isoformat()

    body = client.get(f"/api/dashboard?date={yesterday}").get_json()

    # hanya absensi Dedi (kemarin) yang terhitung; Dedi sudah nonaktif
    # sehingga tidak masuk daftar belum tercatat.
    assert body["attendance"]["recorded"] == 1
    assert body["attendance"]["unrecorded"] == 3


def test_dashboard_range_mode_has_no_unrecorded_count_or_list(client, seeded):
    body = client.get(
        "/api/dashboard?start_date=2026-12-01&end_date=2026-12-31"
    ).get_json()

    assert body["date"] is None
    assert body["start_date"] == "2026-12-01"
    assert body["end_date"] == "2026-12-31"
    assert body["attendance"]["unrecorded"] is None
    assert body["unrecorded_students"] == []


def test_dashboard_range_is_inclusive(client, seeded):
    body = client.get(
        f"/api/dashboard?start_date={today_iso()}&end_date={today_iso()}"
    ).get_json()

    assert body["attendance"]["recorded"] == 2


def test_dashboard_rejects_invalid_date(client):
    response = client.get("/api/dashboard?date=2026-02-30")

    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "validation_error"


def test_dashboard_allows_future_date_because_it_only_reads(client, seeded):
    # Aturan "tanggal masa depan ditolak" berlaku untuk PENCATATAN absensi.
    # Dashboard hanya membaca, jadi melihat tanggal besok sah dan bernilai nol.
    body = client.get(f"/api/dashboard?date={tomorrow_iso()}").get_json()

    assert body["date"] == tomorrow_iso()
    assert body["attendance"]["recorded"] == 0
    assert body["attendance"]["unrecorded"] == 3


def test_dashboard_rejects_reversed_range(client):
    response = client.get("/api/dashboard?start_date=2026-12-31&end_date=2026-12-01")

    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "invalid_range"


def test_dashboard_rejects_half_range(client):
    response = client.get("/api/dashboard?start_date=2026-12-01")

    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "invalid_range"


def test_dashboard_rejects_date_and_range_together(client):
    response = client.get(
        f"/api/dashboard?date={today_iso()}&start_date={today_iso()}"
    )

    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "validation_error"
