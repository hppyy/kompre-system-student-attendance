"""Test REST API rekap dan laporan periode."""

import pytest


@pytest.fixture()
def seeded(client):
    """Dua kelas, tiga siswa, empat absensi pada November 2026."""
    seventh = client.post("/api/classes", json={"class_name": "VII-A"}).get_json()["id"]
    eighth = client.post("/api/classes", json={"class_name": "VII-B"}).get_json()["id"]

    ayu = client.post(
        "/api/students",
        json={"full_name": "Ayu", "nis": "1", "gender": "P", "class_id": seventh},
    ).get_json()["id"]
    budi = client.post(
        "/api/students",
        json={"full_name": "Budi", "nis": "2", "gender": "L", "class_id": seventh},
    ).get_json()["id"]
    citra = client.post(
        "/api/students",
        json={"full_name": "Citra", "nis": "3", "gender": "P", "class_id": eighth},
    ).get_json()["id"]

    rows = [
        (ayu, seventh, "2026-11-01", "hadir"),
        (ayu, seventh, "2026-11-02", "izin"),
        (budi, seventh, "2026-11-02", "sakit"),
        (citra, eighth, "2026-11-03", "alpa"),
    ]
    for student_id, class_id, day, status in rows:
        response = client.post(
            "/api/attendance",
            json={
                "student_id": student_id,
                "class_id": class_id,
                "attendance_date": day,
                "status": status,
            },
        )
        assert response.status_code == 201

    return {
        "seventh": seventh,
        "eighth": eighth,
        "ayu": ayu,
        "budi": budi,
        "citra": citra,
    }


# ---------------------------------------------------------------- rekap


def test_recap_returns_expected_shape(client, seeded):
    body = client.get(
        "/api/attendance/recap?start_date=2026-11-01&end_date=2026-11-03"
    ).get_json()

    assert set(body) == {
        "start_date",
        "end_date",
        "class_id",
        "student_id",
        "total",
        "by_status",
        "percentage",
        "by_student",
    }
    assert body["start_date"] == "2026-11-01"
    assert body["end_date"] == "2026-11-03"
    assert body["class_id"] is None
    assert body["student_id"] is None


def test_recap_statuses_sum_to_total(client, seeded):
    body = client.get(
        "/api/attendance/recap?start_date=2026-11-01&end_date=2026-11-03"
    ).get_json()

    assert body["total"] == 4
    assert body["by_status"] == {"hadir": 1, "izin": 1, "sakit": 1, "alpa": 1}
    assert sum(body["by_status"].values()) == body["total"]
    assert body["percentage"] == {
        "hadir": 25.0, "izin": 25.0, "sakit": 25.0, "alpa": 25.0
    }


def test_recap_boundaries_are_inclusive(client, seeded):
    body = client.get(
        "/api/attendance/recap?start_date=2026-11-01&end_date=2026-11-01"
    ).get_json()
    assert body["total"] == 1

    body = client.get(
        "/api/attendance/recap?start_date=2026-11-03&end_date=2026-11-03"
    ).get_json()
    assert body["total"] == 1

    # Di luar rentang tidak terhitung.
    body = client.get(
        "/api/attendance/recap?start_date=2026-11-02&end_date=2026-11-02"
    ).get_json()
    assert body["total"] == 2


def test_recap_by_student_rows_carry_percentages(client, seeded):
    body = client.get(
        "/api/attendance/recap?start_date=2026-11-01&end_date=2026-11-03"
    ).get_json()

    by_name = {row["full_name"]: row for row in body["by_student"]}
    assert set(by_name) == {"Ayu", "Budi", "Citra"}

    ayu = by_name["Ayu"]
    assert ayu["hadir"] == 1
    assert ayu["izin"] == 1
    assert ayu["sakit"] == 0
    assert ayu["alpa"] == 0
    assert ayu["total"] == 2
    assert ayu["percentage"] == {
        "hadir": 50.0, "izin": 50.0, "sakit": 0.0, "alpa": 0.0
    }
    assert ayu["class_name"] == "VII-A"


def test_recap_filters_by_class(client, seeded):
    body = client.get(
        "/api/attendance/recap?start_date=2026-11-01&end_date=2026-11-03"
        f"&class_id={seeded['seventh']}"
    ).get_json()

    assert body["total"] == 3
    assert {row["full_name"] for row in body["by_student"]} == {"Ayu", "Budi"}


def test_recap_filters_by_student(client, seeded):
    body = client.get(
        "/api/attendance/recap?start_date=2026-11-01&end_date=2026-11-03"
        f"&student_id={seeded['ayu']}"
    ).get_json()

    assert body["total"] == 2
    assert [row["full_name"] for row in body["by_student"]] == ["Ayu"]


def test_recap_by_class_uses_attendance_snapshot(client, seeded):
    # Ayu pindah ke VII-B; absensi lamanya tetap tercatat atas VII-A.
    moved = client.put(
        f"/api/students/{seeded['ayu']}", json={"class_id": seeded["eighth"]}
    )
    assert moved.status_code == 200

    old_class = client.get(
        "/api/attendance/recap?start_date=2026-11-01&end_date=2026-11-03"
        f"&class_id={seeded['seventh']}"
    ).get_json()
    new_class = client.get(
        "/api/attendance/recap?start_date=2026-11-01&end_date=2026-11-03"
        f"&class_id={seeded['eighth']}"
    ).get_json()

    assert old_class["total"] == 3
    assert new_class["total"] == 1


def test_recap_without_data_returns_zero_not_error(client):
    response = client.get(
        "/api/attendance/recap?start_date=2026-11-01&end_date=2026-11-30"
    )

    assert response.status_code == 200
    body = response.get_json()
    assert body["total"] == 0
    assert body["by_status"] == {"hadir": 0, "izin": 0, "sakit": 0, "alpa": 0}
    assert body["percentage"] == {
        "hadir": 0.0, "izin": 0.0, "sakit": 0.0, "alpa": 0.0
    }
    assert body["by_student"] == []


def test_recap_empty_class_filter_is_ignored(client, seeded):
    body = client.get(
        "/api/attendance/recap?start_date=2026-11-01&end_date=2026-11-03&class_id="
    ).get_json()

    assert body["total"] == 4
    assert body["class_id"] is None


def test_recap_rejects_non_numeric_class_filter(client, seeded):
    response = client.get(
        "/api/attendance/recap?start_date=2026-11-01&end_date=2026-11-03"
        "&class_id=abc"
    )

    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "validation_error"


def test_recap_requires_both_bounds(client, seeded):
    missing_end = client.get("/api/attendance/recap?start_date=2026-11-01")
    missing_start = client.get("/api/attendance/recap?end_date=2026-11-03")

    assert missing_end.status_code == 400
    assert missing_start.status_code == 400
    assert missing_end.get_json()["error"]["code"] == "invalid_range"


def test_recap_rejects_reversed_range(client, seeded):
    response = client.get(
        "/api/attendance/recap?start_date=2026-11-03&end_date=2026-11-01"
    )

    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "invalid_range"


def test_recap_rejects_invalid_date(client, seeded):
    response = client.get(
        "/api/attendance/recap?start_date=2026-02-30&end_date=2026-11-03"
    )

    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "validation_error"


# ---------------------------------------------------------------- laporan


def test_report_returns_expected_shape(client, seeded):
    body = client.get(
        "/api/attendance/report?period=monthly&date=2026-11-15"
    ).get_json()

    assert set(body) == {
        "period",
        "start_date",
        "end_date",
        "class_id",
        "totals",
        "percentage",
        "by_class",
        "by_status",
    }
    assert body["period"] == "monthly"
    assert body["start_date"] == "2026-11-01"
    assert body["end_date"] == "2026-11-30"
    assert body["totals"]["recorded"] == 4


def test_report_weekly_starts_monday_and_ends_sunday(client, seeded):
    # 2026-11-04 adalah Rabu; minggunya 2026-11-02 (Senin) .. 2026-11-08.
    body = client.get(
        "/api/attendance/report?period=weekly&date=2026-11-04"
    ).get_json()

    assert body["start_date"] == "2026-11-02"
    assert body["end_date"] == "2026-11-08"
    # absensi 2026-11-01 (Minggu sebelumnya) tidak ikut.
    assert body["totals"]["recorded"] == 3


def test_report_weekly_when_anchor_is_sunday(client, seeded):
    # 2026-11-08 adalah Minggu; minggunya tetap 2026-11-02 .. 2026-11-08.
    body = client.get(
        "/api/attendance/report?period=weekly&date=2026-11-08"
    ).get_json()

    assert body["start_date"] == "2026-11-02"
    assert body["end_date"] == "2026-11-08"


def test_report_monthly_covers_leap_february(client, seeded):
    body = client.get(
        "/api/attendance/report?period=monthly&date=2028-02-10"
    ).get_json()

    assert body["start_date"] == "2028-02-01"
    assert body["end_date"] == "2028-02-29"


def test_report_monthly_handles_december_rollover(client, seeded):
    body = client.get(
        "/api/attendance/report?period=monthly&date=2026-12-15"
    ).get_json()

    assert body["start_date"] == "2026-12-01"
    assert body["end_date"] == "2026-12-31"


def test_report_custom_uses_given_range(client, seeded):
    body = client.get(
        "/api/attendance/report?period=custom"
        "&start_date=2026-11-02&end_date=2026-11-03"
    ).get_json()

    assert body["period"] == "custom"
    assert body["totals"]["recorded"] == 3


def test_report_by_class_totals(client, seeded):
    body = client.get(
        "/api/attendance/report?period=monthly&date=2026-11-15"
    ).get_json()

    by_name = {row["class_name"]: row for row in body["by_class"]}
    assert by_name["VII-A"]["totals"]["recorded"] == 3
    assert by_name["VII-A"]["totals"]["hadir"] == 1
    assert by_name["VII-B"]["totals"]["recorded"] == 1
    assert by_name["VII-B"]["totals"]["alpa"] == 1


def test_report_filters_by_class(client, seeded):
    body = client.get(
        "/api/attendance/report?period=monthly&date=2026-11-15"
        f"&class_id={seeded['seventh']}"
    ).get_json()

    assert body["totals"]["recorded"] == 3
    assert [row["class_name"] for row in body["by_class"]] == ["VII-A"]


def test_report_totals_agree_with_status_sum(client, seeded):
    body = client.get(
        "/api/attendance/report?period=monthly&date=2026-11-15"
    ).get_json()

    recorded = body["totals"]["recorded"]
    assert recorded == sum(body["totals"][status] for status in body["by_status"])
    assert body["by_status"] == {"hadir": 1, "izin": 1, "sakit": 1, "alpa": 1}


def test_report_percentages_match_totals(client, seeded):
    body = client.get(
        "/api/attendance/report?period=monthly&date=2026-11-15"
    ).get_json()

    assert body["percentage"] == {
        "hadir": 25.0, "izin": 25.0, "sakit": 25.0, "alpa": 25.0
    }
    assert sum(body["percentage"].values()) == pytest.approx(100.0)


def test_report_for_empty_period_returns_zeros(client, seeded):
    response = client.get(
        "/api/attendance/report?period=monthly&date=2027-01-15"
    )

    assert response.status_code == 200
    body = response.get_json()
    assert body["totals"]["recorded"] == 0
    assert body["by_class"] == []
    assert body["percentage"] == {
        "hadir": 0.0, "izin": 0.0, "sakit": 0.0, "alpa": 0.0
    }


def test_report_rejects_unknown_period(client, seeded):
    response = client.get("/api/attendance/report?period=yearly")

    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "validation_error"


def test_report_custom_requires_both_bounds(client, seeded):
    response = client.get("/api/attendance/report?period=custom")

    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "invalid_range"


def test_report_rejects_non_numeric_class_filter(client, seeded):
    response = client.get(
        "/api/attendance/report?period=monthly&date=2026-11-15&class_id=abc"
    )

    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "validation_error"


def test_report_without_parameters_defaults_to_custom_and_requires_range(client):
    response = client.get("/api/attendance/report")

    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "invalid_range"


def test_report_weekly_at_calendar_boundary_returns_400(client):
    response = client.get(
        "/api/attendance/report?period=weekly&date=9999-12-31"
    )

    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "validation_error"


def test_report_monthly_at_calendar_boundary_returns_200(client):
    response = client.get(
        "/api/attendance/report?period=monthly&date=9999-12-31"
    )

    assert response.status_code == 200
    body = response.get_json()
    assert (body["start_date"], body["end_date"]) == ("9999-12-01", "9999-12-31")