"""Test rekap, laporan periode, dashboard, dan persentase."""

from datetime import date, timedelta

import pytest

from app.errors import ApiError
from app.services.report_service import ReportService, percentage, with_percentages


def service(db):
    return ReportService(db)


def make_class(db, class_name: str = "VII-A") -> int:
    from app.database import utcnow_iso

    now = utcnow_iso()
    cursor = db.execute(
        "INSERT INTO classes (class_name, is_active, created_at, updated_at)"
        " VALUES (?, 1, ?, ?)",
        (class_name, now, now),
    )
    db.commit()
    return cursor.lastrowid


# ---------------------------------------------------------------- persentase


def test_percentage_rounds_to_two_decimals():
    assert percentage(25, 30) == 83.33
    assert percentage(1, 3) == 33.33
    assert percentage(2, 3) == 66.67


def test_percentage_of_zero_total_is_zero_not_nan():
    assert percentage(0, 0) == 0.0
    assert percentage(5, 0) == 0.0


def test_with_percentages_returns_all_four_statuses():
    result = with_percentages({"hadir": 3, "izin": 1, "sakit": 0, "alpa": 0, "total": 4})

    assert result == {"hadir": 75.0, "izin": 25.0, "sakit": 0.0, "alpa": 0.0}


# ---------------------------------------------------------------- rentang


def test_single_day_range_is_valid(db):
    start, end = service(db).resolve_range("2026-12-02", "2026-12-02")

    assert start == end == "2026-12-02"


def test_reversed_range_is_rejected(db):
    with pytest.raises(ApiError) as error:
        service(db).resolve_range("2026-12-31", "2026-12-01")

    assert error.value.code == "invalid_range"


@pytest.mark.parametrize(
    "start,end",
    [(None, "2026-12-01"), ("2026-12-01", None), (None, None)],
)
def test_range_requires_both_bounds(db, start, end):
    with pytest.raises(ApiError) as error:
        service(db).resolve_range(start, end)

    assert error.value.code == "invalid_range"


def test_range_rejects_invalid_date_format(db):
    with pytest.raises(ApiError):
        service(db).resolve_range("01-12-2026", "2026-12-31")


# ---------------------------------------------------------------- preset


def test_weekly_period_starts_monday_and_ends_sunday(db):
    # 2026-12-02 adalah hari Rabu.
    name, start, end = service(db).resolve_period("weekly", "2026-12-02")

    assert name == "weekly"
    assert start == "2026-11-30"
    assert end == "2026-12-06"
    assert date.fromisoformat(start).weekday() == 0
    assert date.fromisoformat(end).weekday() == 6


def test_weekly_period_when_date_is_sunday(db):
    name, start, end = service(db).resolve_period("weekly", "2026-12-06")

    assert (start, end) == ("2026-11-30", "2026-12-06")


def test_monthly_period_covers_whole_month(db):
    name, start, end = service(db).resolve_period("monthly", "2026-12-15")

    assert name == "monthly"
    assert (start, end) == ("2026-12-01", "2026-12-31")


def test_monthly_period_handles_leap_february(db):
    name, start, end = service(db).resolve_period("monthly", "2028-02-10")

    assert (start, end) == ("2028-02-01", "2028-02-29")


def test_monthly_period_handles_december_rollover(db):
    name, start, end = service(db).resolve_period("monthly", "2026-12-31")

    assert (start, end) == ("2026-12-01", "2026-12-31")


def test_monthly_period_handles_december_year_9999(db):
    name, start, end = service(db).resolve_period("monthly", "9999-12-31")

    assert (start, end) == ("9999-12-01", "9999-12-31")


def test_weekly_period_rejects_calendar_boundary(db):
    with pytest.raises(ApiError) as error:
        service(db).resolve_period("weekly", "9999-12-31")

    assert error.value.code == "validation_error"
    assert error.value.http_status == 400


def test_custom_period_uses_given_range(db):
    name, start, end = service(db).resolve_period(
        "custom", None, "2026-12-01", "2026-12-10"
    )

    assert (name, start, end) == ("custom", "2026-12-01", "2026-12-10")


def test_unknown_period_is_rejected(db):
    with pytest.raises(ApiError) as error:
        service(db).resolve_period("yearly")

    assert error.value.http_status == 400


# ---------------------------------------------------------------- rekap


def test_recap_totals_and_percentages(db, make_student, make_attendance):
    class_id = make_class(db)
    student_id = make_student(class_id=class_id)

    for day, status in [
        ("2026-12-01", "hadir"),
        ("2026-12-02", "hadir"),
        ("2026-12-03", "hadir"),
        ("2026-12-04", "alpa"),
    ]:
        make_attendance(student_id, class_id, attendance_date=day, status=status)

    recap = service(db).recap("2026-12-01", "2026-12-31")

    assert recap["total"] == 4
    assert recap["by_status"] == {"hadir": 3, "izin": 0, "sakit": 0, "alpa": 1}
    assert recap["percentage"]["hadir"] == 75.0
    assert recap["percentage"]["alpa"] == 25.0


def test_recap_statuses_sum_to_total(db, make_student, make_attendance):
    class_id = make_class(db)
    student_id = make_student(class_id=class_id)

    for day, status in [
        ("2026-12-01", "hadir"),
        ("2026-12-02", "izin"),
        ("2026-12-03", "sakit"),
        ("2026-12-04", "alpa"),
        ("2026-12-05", "hadir"),
    ]:
        make_attendance(student_id, class_id, attendance_date=day, status=status)

    recap = service(db).recap("2026-12-01", "2026-12-31")
    by_status = recap["by_status"]

    assert sum(by_status.values()) == recap["total"] == 5


def test_recap_without_data_returns_zeros(db):
    recap = service(db).recap("2026-12-01", "2026-12-31")

    assert recap["total"] == 0
    assert recap["by_status"] == {"hadir": 0, "izin": 0, "sakit": 0, "alpa": 0}
    assert recap["percentage"] == {
        "hadir": 0.0, "izin": 0.0, "sakit": 0.0, "alpa": 0.0
    }
    assert recap["by_student"] == []


def test_recap_includes_both_boundary_days(db, make_student, make_attendance):
    class_id = make_class(db)
    student_id = make_student(class_id=class_id)
    make_attendance(student_id, class_id, attendance_date="2026-12-01", status="hadir")
    make_attendance(student_id, class_id, attendance_date="2026-12-10", status="hadir")
    make_attendance(student_id, class_id, attendance_date="2026-12-11", status="hadir")

    recap = service(db).recap("2026-12-01", "2026-12-10")

    assert recap["total"] == 2


def test_recap_by_student_rows(db, make_student, make_attendance):
    class_id = make_class(db)
    first = make_student(nis="1", full_name="Ayu", class_id=class_id)
    second = make_student(nis="2", full_name="Budi", class_id=class_id)
    make_attendance(first, class_id, attendance_date="2026-12-01", status="hadir")
    make_attendance(second, class_id, attendance_date="2026-12-01", status="alpa")

    recap = service(db).recap("2026-12-01", "2026-12-31")
    by_name = {row["full_name"]: row for row in recap["by_student"]}

    assert by_name["Ayu"]["hadir"] == 1
    assert by_name["Ayu"]["total"] == 1
    assert by_name["Ayu"]["percentage"]["hadir"] == 100.0
    assert by_name["Budi"]["alpa"] == 1
    assert by_name["Budi"]["percentage"]["alpa"] == 100.0


def test_recap_filters_by_student(db, make_student, make_attendance):
    class_id = make_class(db)
    first = make_student(nis="1", full_name="Ayu", class_id=class_id)
    second = make_student(nis="2", full_name="Budi", class_id=class_id)
    make_attendance(first, class_id, attendance_date="2026-12-01", status="hadir")
    make_attendance(second, class_id, attendance_date="2026-12-01", status="alpa")

    recap = service(db).recap("2026-12-01", "2026-12-31", student_id=first)

    assert recap["total"] == 1
    assert len(recap["by_student"]) == 1


def test_recap_by_class_uses_snapshot_after_class_move(db, make_student, make_attendance):
    old_class = make_class(db, "VII-A")
    new_class = make_class(db, "VIII-B")
    student_id = make_student(class_id=old_class)
    make_attendance(student_id, old_class, attendance_date="2026-12-01", status="hadir")

    db.execute("UPDATE students SET class_id = ? WHERE id = ?", (new_class, student_id))
    db.commit()

    old_recap = service(db).recap("2026-12-01", "2026-12-31", class_id=old_class)
    new_recap = service(db).recap("2026-12-01", "2026-12-31", class_id=new_class)

    assert old_recap["total"] == 1
    assert new_recap["total"] == 0


# ---------------------------------------------------------------- laporan


def test_report_totals_per_class(db, make_student, make_attendance):
    first_class = make_class(db, "VII-A")
    second_class = make_class(db, "VIII-B")
    first = make_student(nis="1", full_name="Ayu", class_id=first_class)
    second = make_student(nis="2", full_name="Budi", class_id=second_class)
    make_attendance(first, first_class, attendance_date="2026-12-01", status="hadir")
    make_attendance(second, second_class, attendance_date="2026-12-01", status="alpa")

    report = service(db).report("custom", None, "2026-12-01", "2026-12-31")

    assert report["totals"]["recorded"] == 2
    assert report["totals"]["hadir"] == 1
    assert report["totals"]["alpa"] == 1
    assert len(report["by_class"]) == 2
    assert {row["class_name"] for row in report["by_class"]} == {"VII-A", "VIII-B"}


def test_report_monthly_period_is_inclusive(db, make_student, make_attendance):
    class_id = make_class(db)
    student_id = make_student(class_id=class_id)
    make_attendance(student_id, class_id, attendance_date="2026-12-01", status="hadir")
    make_attendance(student_id, class_id, attendance_date="2026-12-31", status="hadir")

    report = service(db).report("monthly", "2026-12-15")

    assert report["start_date"] == "2026-12-01"
    assert report["end_date"] == "2026-12-31"
    assert report["totals"]["recorded"] == 2


def test_report_for_empty_period_returns_zeros(db):
    report = service(db).report("custom", None, "2026-12-01", "2026-12-31")

    assert report["totals"] == {
        "hadir": 0, "izin": 0, "sakit": 0, "alpa": 0, "recorded": 0
    }
    assert report["by_class"] == []
    assert report["percentage"]["hadir"] == 0.0


def test_report_percentage_matches_totals(db, make_student, make_attendance):
    class_id = make_class(db)
    student_id = make_student(class_id=class_id)
    for day in ("2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04"):
        make_attendance(student_id, class_id, attendance_date=day, status="hadir")
    make_attendance(student_id, class_id, attendance_date="2026-12-05", status="izin")

    report = service(db).report("custom", None, "2026-12-01", "2026-12-05")

    assert report["percentage"]["hadir"] == 80.0
    assert report["percentage"]["izin"] == 20.0


# ---------------------------------------------------------------- dashboard


def test_dashboard_counts_students_and_classes(db, make_student, make_attendance):
    class_id = make_class(db)
    student_id = make_student(class_id=class_id)
    make_attendance(student_id, class_id, attendance_date="2026-12-02", status="hadir")

    dashboard = service(db).dashboard("2026-12-02", today=date(2026, 12, 2))

    assert dashboard["classes"]["total"] == 1
    assert dashboard["students"]["total"] == 1
    assert dashboard["attendance"]["recorded"] == 1
    assert dashboard["attendance"]["hadir"] == 1


def test_dashboard_unrecorded_is_never_negative(db, make_student, make_attendance):
    class_id = make_class(db)
    student_id = make_student(class_id=class_id)
    make_attendance(student_id, class_id, attendance_date="2026-12-02", status="hadir")

    dashboard = service(db).dashboard("2026-12-02", today=date(2026, 12, 2))

    assert dashboard["attendance"]["unrecorded"] == 0


def test_dashboard_unrecorded_counts_active_students_without_record(
    db, make_student, make_attendance
):
    class_id = make_class(db)
    first = make_student(nis="1", full_name="Ayu", class_id=class_id)
    make_student(nis="2", full_name="Budi", class_id=class_id)
    make_attendance(first, class_id, attendance_date="2026-12-02", status="hadir")

    dashboard = service(db).dashboard("2026-12-02", today=date(2026, 12, 2))

    assert dashboard["attendance"]["unrecorded"] == 1


def test_dashboard_period_mode_has_no_unrecorded_count(db, make_student):
    make_student()

    dashboard = service(db).dashboard(
        start_date="2026-12-01", end_date="2026-12-31", today=date(2026, 12, 2)
    )

    assert dashboard["date"] is None
    assert dashboard["attendance"]["unrecorded"] is None


def test_dashboard_rejects_invalid_date_format(db):
    with pytest.raises(ApiError):
        service(db).dashboard("bukan-tanggal")


# ---------------------------------------------------------------- filter id


def test_recap_rejects_non_numeric_class_id(db):
    with pytest.raises(ApiError) as error:
        service(db).recap("2026-11-01", "2026-11-30", class_id="abc")

    assert error.value.code == "validation_error"
    assert error.value.http_status == 400


def test_recap_rejects_non_numeric_student_id(db):
    with pytest.raises(ApiError) as error:
        service(db).recap("2026-11-01", "2026-11-30", student_id="abc")

    assert error.value.code == "validation_error"


def test_recap_treats_blank_class_id_as_no_filter(db, make_student, make_attendance):
    class_id = make_class(db)
    student_id = make_student(class_id=class_id)
    make_attendance(student_id, class_id, attendance_date="2026-11-02")

    summary = service(db).recap("2026-11-01", "2026-11-30", class_id="")

    assert summary["class_id"] is None
    assert summary["total"] == 1


def test_report_rejects_non_numeric_class_id(db):
    with pytest.raises(ApiError) as error:
        service(db).report("monthly", "2026-11-15", class_id="abc")

    assert error.value.code == "validation_error"


def test_report_treats_blank_class_id_as_no_filter(db, make_student, make_attendance):
    class_id = make_class(db)
    student_id = make_student(class_id=class_id)
    make_attendance(student_id, class_id, attendance_date="2026-11-02")

    summary = service(db).report("monthly", "2026-11-15", class_id="")

    assert summary["class_id"] is None
    assert summary["totals"]["recorded"] == 1


def test_resolve_range_treats_blank_string_as_missing(db):
    with pytest.raises(ApiError) as error:
        service(db).resolve_range("", "2026-11-30")

    assert error.value.code == "invalid_range"


def test_resolve_period_treats_blank_date_as_today(db):
    name, start, end = service(db).resolve_period(
        "monthly", "", today=date(2026, 11, 15)
    )

    assert (name, start, end) == ("monthly", "2026-11-01", "2026-11-30")
