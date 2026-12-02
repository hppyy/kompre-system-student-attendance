"""Test constraint dan relasi database (Phase 3)."""

import sqlite3

import pytest

from app.database import utcnow_iso


def test_class_name_must_be_unique(db, make_class):
    make_class("VII-A")

    with pytest.raises(sqlite3.IntegrityError):
        make_class("VII-A")


def test_class_name_unique_even_when_inactive(db, make_class):
    make_class("VII-A", is_active=0)

    with pytest.raises(sqlite3.IntegrityError):
        make_class("VII-A")


def test_class_name_cannot_be_null(db):
    now = utcnow_iso()

    with pytest.raises(sqlite3.IntegrityError):
        db.execute(
            "INSERT INTO classes (class_name, is_active, created_at, updated_at)"
            " VALUES (NULL, 1, ?, ?)",
            (now, now),
        )


def test_class_is_active_only_accepts_zero_or_one(db, make_class):
    with pytest.raises(sqlite3.IntegrityError):
        make_class("VII-A", is_active=2)


def test_student_requires_existing_class(db, make_student):
    with pytest.raises(sqlite3.IntegrityError):
        make_student(class_id=999999)


def test_nis_is_unique_when_filled(db, make_student):
    make_student(nis="2026001")

    with pytest.raises(sqlite3.IntegrityError):
        make_student(nis="2026001")


def test_nis_allows_multiple_nulls(db, make_student):
    make_student(nis=None, full_name="Ayu")
    make_student(nis=None, full_name="Budi")

    assert db.execute(
        "SELECT COUNT(*) FROM students WHERE nis IS NULL"
    ).fetchone()[0] == 2


def test_gender_only_accepts_l_or_p(db, make_student):
    with pytest.raises(sqlite3.IntegrityError):
        make_student(gender="X")


def test_gender_accepts_null(db, make_student):
    student_id = make_student(gender=None)

    assert db.execute(
        "SELECT gender FROM students WHERE id = ?", (student_id,)
    ).fetchone()["gender"] is None


def test_student_full_name_cannot_be_null(db, make_class):
    now = utcnow_iso()

    with pytest.raises(sqlite3.IntegrityError):
        db.execute(
            "INSERT INTO students (nis, full_name, gender, class_id, is_active,"
            " created_at, updated_at) VALUES (NULL, NULL, NULL, ?, 1, ?, ?)",
            (make_class(), now, now),
        )


def test_attendance_status_check_rejects_unknown_value(db, make_student, make_attendance):
    student_id = make_student()

    with pytest.raises(sqlite3.IntegrityError):
        make_attendance(student_id, 1, status="bolos")


def test_attendance_accepts_all_four_statuses(db, make_student, make_attendance):
    student_id = make_student()
    class_id = db.execute(
        "SELECT class_id FROM students WHERE id = ?", (student_id,)
    ).fetchone()["class_id"]

    for day, status in enumerate(("hadir", "izin", "sakit", "alpa"), start=1):
        make_attendance(
            student_id, class_id, attendance_date=f"2026-12-0{day}", status=status
        )

    stored = db.execute(
        "SELECT status FROM attendance ORDER BY attendance_date"
    ).fetchall()

    assert [row["status"] for row in stored] == ["hadir", "izin", "sakit", "alpa"]


def test_one_attendance_per_student_per_day(db, make_student, make_attendance):
    student_id = make_student()
    make_attendance(student_id, 1, attendance_date="2026-12-02")

    with pytest.raises(sqlite3.IntegrityError):
        make_attendance(student_id, 1, attendance_date="2026-12-02")


def test_two_students_can_have_attendance_on_same_day(
    db, make_student, make_attendance
):
    first = make_student(nis="1", full_name="Ayu")
    second = make_student(nis="2", full_name="Budi")

    make_attendance(first, 1, attendance_date="2026-12-02")
    make_attendance(second, 1, attendance_date="2026-12-02")

    assert db.execute("SELECT COUNT(*) FROM attendance").fetchone()[0] == 2


def test_attendance_requires_existing_student(db, make_attendance):
    with pytest.raises(sqlite3.IntegrityError):
        make_attendance(999999, 1)


def test_attendance_requires_existing_class(db, make_student, make_attendance):
    student_id = make_student()

    with pytest.raises(sqlite3.IntegrityError):
        make_attendance(student_id, 999999)


def test_deleting_class_with_students_is_restricted(db, make_class, make_student):
    class_id = make_class()
    make_student(class_id=class_id)

    with pytest.raises(sqlite3.IntegrityError):
        db.execute("DELETE FROM classes WHERE id = ?", (class_id,))


def test_deleting_student_with_attendance_is_restricted(
    db, make_student, make_attendance
):
    student_id = make_student()
    make_attendance(student_id, 1)

    with pytest.raises(sqlite3.IntegrityError):
        db.execute("DELETE FROM students WHERE id = ?", (student_id,))


def test_deleting_class_with_attendance_is_restricted(
    db, make_class, make_student, make_attendance
):
    class_id = make_class()
    student_id = make_student(class_id=class_id)
    make_attendance(student_id, class_id)

    with pytest.raises(sqlite3.IntegrityError):
        db.execute("DELETE FROM classes WHERE id = ?", (class_id,))


def test_attendance_class_id_is_independent_snapshot(
    db, make_class, make_student, make_attendance
):
    """Pindah kelas tidak mengubah baris absensi lama."""
    old_class = make_class("VII-A")
    new_class = make_class("VIII-B")
    student_id = make_student(class_id=old_class)
    attendance_id = make_attendance(student_id, old_class)

    db.execute(
        "UPDATE students SET class_id = ? WHERE id = ?", (new_class, student_id)
    )
    db.commit()

    snapshot = db.execute(
        "SELECT class_id FROM attendance WHERE id = ?", (attendance_id,)
    ).fetchone()

    assert snapshot["class_id"] == old_class


def test_foreign_key_violation_reported_by_raw_connection(raw_connection):
    """Bukti bahwa PRAGMA foreign_keys benar-benar menolak relasi palsu."""
    raw_connection.execute(
        "INSERT INTO classes (class_name, is_active, created_at, updated_at)"
        " VALUES ('VII-A', 1, '2026-12-02T00:00:00Z', '2026-12-02T00:00:00Z')"
    )
    raw_connection.commit()

    with pytest.raises(sqlite3.IntegrityError):
        raw_connection.execute(
            "INSERT INTO students (nis, full_name, gender, class_id, is_active,"
            " created_at, updated_at) VALUES (NULL, 'Ayu', 'P', 999999, 1,"
            " '2026-12-02T00:00:00Z', '2026-12-02T00:00:00Z')"
        )
