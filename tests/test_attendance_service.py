"""Test aturan bisnis pencatatan absensi."""

import sqlite3
from datetime import date, timedelta

import pytest

from app.errors import ApiError
from app.services.attendance_service import AttendanceService


def service(db):
    return AttendanceService(db)


def class_of(db, student_id: int) -> int:
    """Kelas siswa dari database, agar test tidak menebak id kelas."""
    return db.execute(
        "SELECT class_id FROM students WHERE id = ?", (student_id,)
    ).fetchone()["class_id"]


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


def today_iso() -> str:
    return date.today().isoformat()


def yesterday_iso() -> str:
    return (date.today() - timedelta(days=1)).isoformat()


# ---------------------------------------------------------------- status


@pytest.mark.parametrize("raw", ["hadir", "Hadir", " HADIR ", " hadir "])
def test_status_is_normalized_to_lowercase(db, make_student, raw):
    student_id = make_student()
    record = service(db).create(
        {
            "student_id": student_id,
            "class_id": class_of(db, student_id),
            "attendance_date": today_iso(),
            "status": raw,
        }
    )

    assert record["status"] == "hadir"


@pytest.mark.parametrize("raw", ["bolos", "", "  ", None, 123])
def test_invalid_status_is_rejected(db, make_student, raw):
    student_id = make_student()

    with pytest.raises(ApiError) as error:
        service(db).create(
            {
                "student_id": student_id,
                "class_id": class_of(db, student_id),
                "attendance_date": today_iso(),
                "status": raw,
            }
        )

    assert error.value.http_status == 400


def test_all_four_statuses_are_accepted(db, make_student):
    student_id = make_student()
    statuses = ("hadir", "izin", "sakit", "alpa")

    for offset, status in enumerate(statuses):
        day = (date.today() - timedelta(days=offset + 1)).isoformat()
        record = service(db).create(
            {
                "student_id": student_id,
                "class_id": class_of(db, student_id),
                "attendance_date": day,
                "status": status,
            }
        )
        assert record["status"] == status


# ---------------------------------------------------------------- tanggal


def test_future_attendance_date_is_rejected(db, make_student):
    student_id = make_student()
    tomorrow = (date.today() + timedelta(days=1)).isoformat()

    with pytest.raises(ApiError) as error:
        service(db).create(
            {
                "student_id": student_id,
                "class_id": class_of(db, student_id),
                "attendance_date": tomorrow,
                "status": "hadir",
            }
        )

    assert error.value.http_status == 400
    assert "attendance_date" in error.value.fields


@pytest.mark.parametrize("raw", ["2026-02-30", "02-12-2026", "2026-13-01", "", None])
def test_invalid_date_is_rejected(db, make_student, raw):
    student_id = make_student()

    with pytest.raises(ApiError) as error:
        service(db).create(
            {
                "student_id": student_id,
                "class_id": class_of(db, student_id),
                "attendance_date": raw,
                "status": "hadir",
            }
        )

    assert error.value.http_status == 400


def test_leap_day_is_accepted(db, make_student):
    student_id = make_student()

    record = service(db).create(
        {
            "student_id": student_id,
            "class_id": class_of(db, student_id),
            "attendance_date": "2024-02-29",
            "status": "hadir",
        }
    )

    assert record["attendance_date"] == "2024-02-29"


def test_non_leap_day_is_rejected(db, make_student):
    student_id = make_student()

    with pytest.raises(ApiError):
        service(db).create(
            {
                "student_id": student_id,
                "class_id": class_of(db, student_id),
                "attendance_date": "2027-02-29",
                "status": "hadir",
            }
        )


# ---------------------------------------------------------------- relasi


def test_unknown_student_is_rejected(db, make_class):
    class_id = make_class()

    with pytest.raises(ApiError) as error:
        service(db).create(
            {
                "student_id": 999999,
                "class_id": class_id,
                "attendance_date": today_iso(),
                "status": "hadir",
            }
        )

    assert error.value.http_status == 400
    assert "student_id" in error.value.fields


def test_unknown_class_is_rejected(db, make_student):
    student_id = make_student()

    with pytest.raises(ApiError) as error:
        service(db).create(
            {
                "student_id": student_id,
                "class_id": 999999,
                "attendance_date": today_iso(),
                "status": "hadir",
            }
        )

    assert error.value.http_status == 400


def test_inactive_student_is_rejected(db, make_student):
    student_id = make_student(is_active=0)

    with pytest.raises(ApiError) as error:
        service(db).create(
            {
                "student_id": student_id,
                "class_id": class_of(db, student_id),
                "attendance_date": today_iso(),
                "status": "hadir",
            }
        )

    assert error.value.code == "inactive_reference"


def test_inactive_class_is_rejected(db, make_class, make_student):
    class_id = make_class(is_active=0)
    student_id = make_student(class_id=class_id)

    with pytest.raises(ApiError) as error:
        service(db).create(
            {
                "student_id": student_id,
                "class_id": class_id,
                "attendance_date": today_iso(),
                "status": "hadir",
            }
        )

    assert error.value.code == "inactive_reference"


def test_class_mismatch_is_rejected(db, make_class, make_student):
    own_class = make_class("VII-A")
    other_class = make_class("VIII-B")
    student_id = make_student(class_id=own_class)

    with pytest.raises(ApiError) as error:
        service(db).create(
            {
                "student_id": student_id,
                "class_id": other_class,
                "attendance_date": today_iso(),
                "status": "hadir",
            }
        )

    assert error.value.code == "class_mismatch"


# ---------------------------------------------------------------- duplikat


def test_duplicate_attendance_is_rejected(db, make_student):
    student_id = make_student()
    payload = {
        "student_id": student_id,
        "class_id": class_of(db, student_id),
        "attendance_date": today_iso(),
        "status": "hadir",
    }

    service(db).create(payload)

    with pytest.raises(ApiError) as error:
        service(db).create(payload)

    assert error.value.code == "duplicate_attendance"
    assert error.value.http_status == 409
    assert db.execute("SELECT COUNT(*) FROM attendance").fetchone()[0] == 1


def test_two_students_may_share_a_date(db, make_student):
    first = make_student(nis="1", full_name="Ayu")
    second = make_student(nis="2", full_name="Budi")

    for student_id in (first, second):
        service(db).create(
            {
                "student_id": student_id,
                "class_id": class_of(db, student_id),
                "attendance_date": today_iso(),
                "status": "hadir",
            }
        )

    assert db.execute("SELECT COUNT(*) FROM attendance").fetchone()[0] == 2


# ---------------------------------------------------------------- update


def test_update_changes_status_in_place(db, make_student):
    student_id = make_student()
    created = service(db).create(
        {
            "student_id": student_id,
            "class_id": class_of(db, student_id),
            "attendance_date": today_iso(),
            "status": "hadir",
        }
    )

    updated = service(db).update(created["id"], {"status": "sakit"})

    assert updated["id"] == created["id"]
    assert updated["status"] == "sakit"
    assert db.execute("SELECT COUNT(*) FROM attendance").fetchone()[0] == 1


def test_update_keeps_untouched_fields(db, make_student):
    student_id = make_student()
    created = service(db).create(
        {
            "student_id": student_id,
            "class_id": class_of(db, student_id),
            "attendance_date": today_iso(),
            "status": "hadir",
            "notes": "Hadir tepat waktu",
        }
    )

    updated = service(db).update(created["id"], {"status": "izin"})

    assert updated["notes"] == "Hadir tepat waktu"
    assert updated["attendance_date"] == today_iso()


def test_update_can_clear_notes_with_null(db, make_student):
    student_id = make_student()
    created = service(db).create(
        {
            "student_id": student_id,
            "class_id": class_of(db, student_id),
            "attendance_date": today_iso(),
            "status": "hadir",
            "notes": "Catatan",
        }
    )

    updated = service(db).update(created["id"], {"notes": None})

    assert updated["notes"] is None


def test_update_unknown_record_returns_404(db):
    with pytest.raises(ApiError) as error:
        service(db).update(999999, {"status": "hadir"})

    assert error.value.http_status == 404


def test_update_cannot_collide_with_other_record(db, make_student):
    student_id = make_student()
    first_date = (date.today() - timedelta(days=2)).isoformat()
    second_date = (date.today() - timedelta(days=1)).isoformat()

    first = service(db).create(
        {"student_id": student_id, "class_id": class_of(db, student_id),
         "attendance_date": first_date, "status": "hadir"}
    )
    service(db).create(
        {"student_id": student_id, "class_id": class_of(db, student_id),
         "attendance_date": second_date, "status": "izin"}
    )

    with pytest.raises(ApiError) as error:
        service(db).update(first["id"], {"attendance_date": second_date})

    assert error.value.code == "duplicate_attendance"


def test_update_rejects_class_mismatch(db, make_class, make_student):
    own_class = make_class("VII-A")
    other_class = make_class("VIII-B")
    student_id = make_student(class_id=own_class)
    created = service(db).create(
        {"student_id": student_id, "class_id": own_class,
         "attendance_date": today_iso(), "status": "hadir"}
    )

    with pytest.raises(ApiError) as error:
        service(db).update(created["id"], {"class_id": other_class})

    assert error.value.code == "class_mismatch"


# ---------------------------------------------------------------- roster


def test_save_roster_creates_all_entries(db, make_student):
    class_id = make_class(db)
    first = make_student(nis="1", full_name="Ayu", class_id=class_id)
    second = make_student(nis="2", full_name="Budi", class_id=class_id)

    result = service(db).save_roster(
        {
            "class_id": class_id,
            "attendance_date": today_iso(),
            "entries": [
                {"student_id": first, "status": "hadir"},
                {"student_id": second, "status": "sakit", "notes": "Demam"},
            ],
        }
    )

    assert result["saved"] == 2
    assert db.execute("SELECT COUNT(*) FROM attendance").fetchone()[0] == 2


def test_save_roster_is_all_or_nothing(db, make_student):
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


def test_save_roster_rejects_duplicate_student_in_payload(db, make_student):
    student_id = make_student()

    with pytest.raises(ApiError):
        service(db).save_roster(
            {
                "class_id": class_of(db, student_id),
                "attendance_date": today_iso(),
                "entries": [
                    {"student_id": student_id, "status": "hadir"},
                    {"student_id": student_id, "status": "izin"},
                ],
            }
        )


def test_save_roster_rejects_empty_entries(db, make_class):
    class_id = make_class()

    with pytest.raises(ApiError):
        service(db).save_roster(
            {"class_id": class_id, "attendance_date": today_iso(), "entries": []}
        )


def test_save_roster_rejects_student_from_other_class(db, make_class, make_student):
    own_class = make_class("VII-A")
    other_class = make_class("VIII-B")
    student_id = make_student(class_id=other_class)

    with pytest.raises(ApiError) as error:
        service(db).save_roster(
            {
                "class_id": own_class,
                "attendance_date": today_iso(),
                "entries": [{"student_id": student_id, "status": "hadir"}],
            }
        )

    assert error.value.code == "class_mismatch"


def test_roster_context_marks_existing_records(db, make_student, make_attendance):
    class_id = make_class(db)
    first = make_student(nis="1", full_name="Ayu", class_id=class_id)
    second = make_student(nis="2", full_name="Budi", class_id=class_id)
    make_attendance(first, class_id, attendance_date=today_iso(), status="hadir")

    roster = service(db).roster_context(class_id, today_iso())
    by_student = {row["student_id"]: row for row in roster}

    assert by_student[first]["status"] == "hadir"
    assert by_student[second]["status"] is None


def test_roster_context_excludes_inactive_students(db, make_student):
    class_id = make_class(db)
    make_student(nis="1", full_name="Ayu", class_id=class_id)
    make_student(nis="2", full_name="Budi", class_id=class_id, is_active=0)

    roster = service(db).roster_context(class_id, today_iso())

    assert [row["full_name"] for row in roster] == ["Ayu"]


def test_roster_context_is_empty_for_class_without_students(db, make_class):
    class_id = make_class()

    assert service(db).roster_context(class_id, today_iso()) == []


# ---------------------------------------------------------------- catatan


def test_notes_longer_than_255_is_rejected(db, make_student):
    student_id = make_student()

    with pytest.raises(ApiError) as error:
        service(db).create(
            {
                "student_id": student_id,
                "class_id": class_of(db, student_id),
                "attendance_date": today_iso(),
                "status": "hadir",
                "notes": "x" * 256,
            }
        )

    assert error.value.http_status == 400


def test_empty_notes_are_stored_as_null(db, make_student):
    student_id = make_student()
    record = service(db).create(
        {
            "student_id": student_id,
            "class_id": class_of(db, student_id),
            "attendance_date": today_iso(),
            "status": "hadir",
            "notes": "   ",
        }
    )

    assert record["notes"] is None
