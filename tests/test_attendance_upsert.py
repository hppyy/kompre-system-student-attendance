"""Test upsert roster dan riwayat absensi."""

from datetime import date, timedelta

import pytest

from app.errors import ApiError
from app.services.attendance_service import AttendanceService


def service(db):
    return AttendanceService(db)


def today_iso() -> str:
    return date.today().isoformat()


def yesterday_iso() -> str:
    return (date.today() - timedelta(days=1)).isoformat()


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


# ---------------------------------------------------------------- upsert


def test_save_roster_creates_new_records(db, make_student):
    class_id = make_class(db)
    first = make_student(nis="1", full_name="Ayu", class_id=class_id)
    second = make_student(nis="2", full_name="Budi", class_id=class_id)

    result = service(db).save_roster(
        {
            "class_id": class_id,
            "attendance_date": today_iso(),
            "entries": [
                {"student_id": first, "status": "hadir"},
                {"student_id": second, "status": "sakit"},
            ],
        }
    )

    assert result["created"] == 2
    assert result["updated"] == 0
    assert result["saved"] == 2


def test_save_roster_updates_existing_record_in_place(db, make_student):
    class_id = make_class(db)
    student_id = make_student(class_id=class_id)

    first = service(db).save_roster(
        {
            "class_id": class_id,
            "attendance_date": today_iso(),
            "entries": [{"student_id": student_id, "status": "hadir"}],
        }
    )
    original_id = first["records"][0]["id"]
    original_created = first["records"][0]["created_at"]

    second = service(db).save_roster(
        {
            "class_id": class_id,
            "attendance_date": today_iso(),
            "entries": [{"student_id": student_id, "status": "alpa"}],
        }
    )

    assert second["created"] == 0
    assert second["updated"] == 1
    assert second["records"][0]["id"] == original_id
    assert second["records"][0]["created_at"] == original_created
    assert second["records"][0]["status"] == "alpa"
    assert db.execute("SELECT COUNT(*) FROM attendance").fetchone()[0] == 1


def test_save_roster_mixes_insert_and_update(db, make_student):
    class_id = make_class(db)
    first = make_student(nis="1", full_name="Ayu", class_id=class_id)
    second = make_student(nis="2", full_name="Budi", class_id=class_id)

    service(db).save_roster(
        {
            "class_id": class_id,
            "attendance_date": today_iso(),
            "entries": [{"student_id": first, "status": "hadir"}],
        }
    )

    result = service(db).save_roster(
        {
            "class_id": class_id,
            "attendance_date": today_iso(),
            "entries": [
                {"student_id": first, "status": "izin"},
                {"student_id": second, "status": "hadir"},
            ],
        }
    )

    assert result["updated"] == 1
    assert result["created"] == 1
    assert db.execute("SELECT COUNT(*) FROM attendance").fetchone()[0] == 2


def test_save_roster_keeps_other_dates_untouched(db, make_student):
    class_id = make_class(db)
    student_id = make_student(class_id=class_id)

    service(db).save_roster(
        {
            "class_id": class_id,
            "attendance_date": yesterday_iso(),
            "entries": [{"student_id": student_id, "status": "hadir"}],
        }
    )
    service(db).save_roster(
        {
            "class_id": class_id,
            "attendance_date": today_iso(),
            "entries": [{"student_id": student_id, "status": "alpa"}],
        }
    )

    rows = db.execute(
        "SELECT attendance_date, status FROM attendance ORDER BY attendance_date"
    ).fetchall()

    assert [(row["attendance_date"], row["status"]) for row in rows] == [
        (yesterday_iso(), "hadir"),
        (today_iso(), "alpa"),
    ]


def test_save_roster_rejects_invalid_entry_and_saves_nothing(db, make_student):
    class_id = make_class(db)
    first = make_student(nis="1", full_name="Ayu", class_id=class_id)
    second = make_student(nis="2", full_name="Budi", class_id=class_id)

    with pytest.raises(ApiError):
        service(db).save_roster(
            {
                "class_id": class_id,
                "attendance_date": today_iso(),
                "entries": [
                    {"student_id": first, "status": "hadir"},
                    {"student_id": second, "status": "bolos"},
                ],
            }
        )

    assert db.execute("SELECT COUNT(*) FROM attendance").fetchone()[0] == 0


def test_save_roster_stores_notes(db, make_student):
    class_id = make_class(db)
    student_id = make_student(class_id=class_id)

    result = service(db).save_roster(
        {
            "class_id": class_id,
            "attendance_date": today_iso(),
            "entries": [
                {"student_id": student_id, "status": "sakit", "notes": "Demam"}
            ],
        }
    )

    assert result["records"][0]["notes"] == "Demam"


def test_save_roster_can_clear_notes(db, make_student):
    class_id = make_class(db)
    student_id = make_student(class_id=class_id)

    service(db).save_roster(
        {
            "class_id": class_id,
            "attendance_date": today_iso(),
            "entries": [
                {"student_id": student_id, "status": "sakit", "notes": "Demam"}
            ],
        }
    )
    result = service(db).save_roster(
        {
            "class_id": class_id,
            "attendance_date": today_iso(),
            "entries": [{"student_id": student_id, "status": "hadir", "notes": None}],
        }
    )

    assert result["records"][0]["notes"] is None


# ---------------------------------------------------------------- riwayat


def test_list_records_returns_all_when_unfiltered(db, make_student, make_attendance):
    class_id = make_class(db)
    student_id = make_student(class_id=class_id)
    make_attendance(student_id, class_id, attendance_date="2026-12-01")
    make_attendance(student_id, class_id, attendance_date="2026-12-02")

    assert len(service(db).list_records()) == 2


def test_list_records_filters_by_date(db, make_student, make_attendance):
    class_id = make_class(db)
    student_id = make_student(class_id=class_id)
    make_attendance(student_id, class_id, attendance_date="2026-12-01")
    make_attendance(student_id, class_id, attendance_date="2026-12-02")

    rows = service(db).list_records(date="2026-12-02")

    assert [row["attendance_date"] for row in rows] == ["2026-12-02"]


def test_list_records_filters_by_status(db, make_student, make_attendance):
    class_id = make_class(db)
    student_id = make_student(class_id=class_id)
    make_attendance(student_id, class_id, attendance_date="2026-12-01", status="hadir")
    make_attendance(student_id, class_id, attendance_date="2026-12-02", status="alpa")

    rows = service(db).list_records(status="alpa")

    assert len(rows) == 1
    assert rows[0]["status"] == "alpa"


def test_list_records_range_is_inclusive(db, make_student, make_attendance):
    class_id = make_class(db)
    student_id = make_student(class_id=class_id)
    for day in ("2026-11-30", "2026-12-01", "2026-12-10", "2026-12-11"):
        make_attendance(student_id, class_id, attendance_date=day)

    rows = service(db).list_records(start_date="2026-12-01", end_date="2026-12-10")

    assert [row["attendance_date"] for row in rows] == ["2026-12-01", "2026-12-10"]


def test_list_records_rejects_date_and_range_together(db):
    with pytest.raises(ApiError) as error:
        service(db).list_records(date="2026-12-01", start_date="2026-12-01")

    assert error.value.http_status == 400


def test_list_records_rejects_reversed_range(db):
    with pytest.raises(ApiError) as error:
        service(db).list_records(start_date="2026-12-31", end_date="2026-12-01")

    assert error.value.code == "invalid_range"


def test_list_records_rejects_invalid_status(db):
    with pytest.raises(ApiError) as error:
        service(db).list_records(status="bolos")

    assert error.value.code == "invalid_status"


def test_get_unknown_record_returns_404(db):
    with pytest.raises(ApiError) as error:
        service(db).get(999999)

    assert error.value.http_status == 404


def test_get_returns_record_with_student_and_class(db, make_student, make_attendance):
    class_id = make_class(db)
    student_id = make_student(full_name="Ayu Lestari", class_id=class_id)
    attendance_id = make_attendance(student_id, class_id)

    record = service(db).get(attendance_id)

    assert record["student_name"] == "Ayu Lestari"
    assert record["class_name"] == "VII-A"
