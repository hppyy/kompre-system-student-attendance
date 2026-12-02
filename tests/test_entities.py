"""Test domain entity dan konsistensinya dengan schema."""

from app.models import Attendance, SchoolClass, Student
from app.models.entities import ATTENDANCE_STATUSES, GENDERS


def test_attendance_statuses_match_schema_check(db):
    """Nilai status di kode harus sama dengan CHECK pada schema.sql."""
    ddl = db.execute(
        "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'attendance'"
    ).fetchone()["sql"]

    for status in ATTENDANCE_STATUSES:
        assert f"'{status}'" in ddl

    assert ATTENDANCE_STATUSES == ("hadir", "izin", "sakit", "alpa")


def test_genders_match_schema_check(db):
    ddl = db.execute(
        "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'students'"
    ).fetchone()["sql"]

    for gender in GENDERS:
        assert f"'{gender}'" in ddl

    assert GENDERS == ("L", "P")


def test_school_class_from_row(db, make_class):
    class_id = make_class("VII-A")
    row = db.execute("SELECT * FROM classes WHERE id = ?", (class_id,)).fetchone()

    school_class = SchoolClass.from_row(row)

    assert school_class.id == class_id
    assert school_class.class_name == "VII-A"
    assert school_class.is_active is True


def test_student_from_row(db, make_student):
    student_id = make_student(nis="2026001", full_name="Ayu Lestari", gender="P")
    row = db.execute("SELECT * FROM students WHERE id = ?", (student_id,)).fetchone()

    student = Student.from_row(row)

    assert student.nis == "2026001"
    assert student.full_name == "Ayu Lestari"
    assert student.gender == "P"
    assert student.is_active is True


def test_student_from_row_keeps_null_gender(db, make_student):
    student_id = make_student(gender=None)
    row = db.execute("SELECT * FROM students WHERE id = ?", (student_id,)).fetchone()

    assert Student.from_row(row).gender is None


def test_attendance_from_row(db, make_student, make_attendance):
    student_id = make_student()
    attendance_id = make_attendance(
        student_id, attendance_date="2026-12-02", status="sakit", notes="Demam"
    )
    row = db.execute(
        "SELECT * FROM attendance WHERE id = ?", (attendance_id,)
    ).fetchone()

    attendance = Attendance.from_row(row)

    assert attendance.attendance_date == "2026-12-02"
    assert attendance.status == "sakit"
    assert attendance.notes == "Demam"


def test_entities_are_immutable(db, make_class):
    class_id = make_class()
    row = db.execute("SELECT * FROM classes WHERE id = ?", (class_id,)).fetchone()
    school_class = SchoolClass.from_row(row)

    try:
        school_class.class_name = "VIII-B"
    except Exception as error:  # dataclass frozen
        assert error.__class__.__name__ == "FrozenInstanceError"
    else:
        raise AssertionError("SchoolClass seharusnya immutable")
