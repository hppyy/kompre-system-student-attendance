"""Test aturan bisnis pengelolaan kelas."""

import pytest

from app.errors import ApiError
from app.services.class_service import ClassService


def service(db):
    return ClassService(db)


# ---------------------------------------------------------------- create


def test_create_class_returns_normalized_name(db):
    created = service(db).create({"class_name": "  VII-A  "})

    assert created["class_name"] == "VII-A"
    assert created["is_active"] is True


@pytest.mark.parametrize("raw", ["", "   ", None, 123])
def test_create_class_rejects_invalid_name(db, raw):
    with pytest.raises(ApiError) as error:
        service(db).create({"class_name": raw})

    assert error.value.http_status == 400


def test_create_class_rejects_name_over_50_chars(db):
    with pytest.raises(ApiError):
        service(db).create({"class_name": "x" * 51})


def test_create_class_rejects_duplicate_name(db):
    service(db).create({"class_name": "VII-A"})

    with pytest.raises(ApiError) as error:
        service(db).create({"class_name": "VII-A"})

    assert error.value.code == "duplicate_class"
    assert error.value.http_status == 409


def test_duplicate_name_detected_case_sensitively(db):
    """Nama kelas dibandingkan persis, sesuai unique index SQLite."""
    service(db).create({"class_name": "VII-A"})
    created = service(db).create({"class_name": "vii-a"})

    assert created["class_name"] == "vii-a"


def test_create_class_rejects_name_used_by_inactive_class(db, make_class):
    make_class("VII-A", is_active=0)

    with pytest.raises(ApiError) as error:
        service(db).create({"class_name": "VII-A"})

    assert error.value.code == "duplicate_class"


# ---------------------------------------------------------------- read


def test_list_hides_inactive_by_default(db, make_class):
    make_class("VII-A")
    make_class("VIII-B", is_active=0)

    assert [item["class_name"] for item in service(db).list()] == ["VII-A"]


def test_list_includes_inactive_on_request(db, make_class):
    make_class("VII-A")
    make_class("VIII-B", is_active=0)

    assert len(service(db).list(include_inactive=True)) == 2


def test_list_search_is_case_insensitive(db, make_class):
    make_class("VII-A")
    make_class("VIII-B")

    assert [item["class_name"] for item in service(db).list(search="viii")] == [
        "VIII-B"
    ]


def test_list_includes_active_student_count(db, make_class, make_student):
    class_id = make_class("VII-A")
    make_student(nis="1", full_name="Ayu", class_id=class_id)
    make_student(nis="2", full_name="Budi", class_id=class_id, is_active=0)

    row = service(db).list()[0]

    assert row["student_count"] == 1


def test_get_unknown_class_returns_404(db):
    with pytest.raises(ApiError) as error:
        service(db).get(999999)

    assert error.value.http_status == 404


# ---------------------------------------------------------------- update


def test_update_class_name(db, make_class):
    class_id = make_class("VII-A")

    updated = service(db).update(class_id, {"class_name": "VII-B"})

    assert updated["class_name"] == "VII-B"


def test_update_class_keeps_untouched_fields(db, make_class):
    class_id = make_class("VII-A")

    updated = service(db).update(class_id, {"is_active": False})

    assert updated["class_name"] == "VII-A"
    assert updated["is_active"] is False


def test_update_class_can_reactivate(db, make_class):
    class_id = make_class("VII-A", is_active=0)

    updated = service(db).update(class_id, {"is_active": True})

    assert updated["is_active"] is True


def test_deactivate_class_with_active_students_is_rejected(
    db, make_class, make_student
):
    class_id = make_class("VII-A")
    make_student(class_id=class_id)

    with pytest.raises(ApiError) as error:
        service(db).update(class_id, {"is_active": False})

    assert error.value.code == "class_not_empty"
    assert error.value.http_status == 409
    assert db.execute(
        "SELECT is_active FROM classes WHERE id = ?", (class_id,)
    ).fetchone()["is_active"] == 1


def test_update_class_to_other_existing_name_is_rejected(db, make_class):
    make_class("VII-A")
    second = make_class("VIII-B")

    with pytest.raises(ApiError) as error:
        service(db).update(second, {"class_name": "VII-A"})

    assert error.value.code == "duplicate_class"


def test_update_class_to_its_own_name_is_allowed(db, make_class):
    class_id = make_class("VII-A")

    updated = service(db).update(class_id, {"class_name": "VII-A"})

    assert updated["class_name"] == "VII-A"


def test_update_unknown_class_returns_404(db):
    with pytest.raises(ApiError) as error:
        service(db).update(999999, {"class_name": "VII-A"})

    assert error.value.http_status == 404


# ---------------------------------------------------------------- delete


def test_delete_class_with_students_is_rejected(db, make_class, make_student):
    class_id = make_class("VII-A")
    make_student(class_id=class_id)

    with pytest.raises(ApiError) as error:
        service(db).delete(class_id)

    assert error.value.code == "class_not_empty"
    assert error.value.http_status == 409


def test_delete_class_with_attendance_history_is_deactivated(
    db, make_class, make_student, make_attendance
):
    class_id = make_class("VII-A")
    student_id = make_student(class_id=class_id)
    make_attendance(student_id, class_id)

    db.execute("UPDATE students SET is_active = 0 WHERE id = ?", (student_id,))
    db.commit()

    result = service(db).delete(class_id)

    assert result == {"id": class_id, "deactivated": True}
    assert db.execute(
        "SELECT is_active FROM classes WHERE id = ?", (class_id,)
    ).fetchone()["is_active"] == 0


def test_delete_class_with_only_inactive_students_is_deactivated(
    db, make_class, make_student
):
    """Siswa nonaktif tanpa histori tidak boleh memblokir, tapi juga tidak
    boleh membuat kelas di-hard-delete: baris siswa masih menempel dan
    dilindungi ON DELETE RESTRICT (D14).
    """
    class_id = make_class("VII-A")
    make_student(class_id=class_id, is_active=0)

    result = service(db).delete(class_id)

    assert result == {"id": class_id, "deactivated": True}
    assert db.execute(
        "SELECT is_active FROM classes WHERE id = ?", (class_id,)
    ).fetchone()["is_active"] == 0
    # Baris siswa dan kelas tetap ada; tidak ada data yang hilang.
    assert db.execute(
        "SELECT COUNT(*) FROM students WHERE class_id = ?", (class_id,)
    ).fetchone()[0] == 1
    assert db.execute(
        "SELECT COUNT(*) FROM classes WHERE id = ?", (class_id,)
    ).fetchone()[0] == 1


def test_delete_empty_class_removes_row(db, make_class):
    class_id = make_class("VII-A")

    result = service(db).delete(class_id)

    assert result == {"id": class_id, "deleted": True}
    assert db.execute(
        "SELECT COUNT(*) FROM classes WHERE id = ?", (class_id,)
    ).fetchone()[0] == 0


def test_delete_unknown_class_returns_404(db):
    with pytest.raises(ApiError) as error:
        service(db).delete(999999)

    assert error.value.http_status == 404


def test_deleted_class_name_can_be_reused(db, make_class):
    class_id = make_class("VII-A")
    service(db).delete(class_id)

    created = service(db).create({"class_name": "VII-A"})

    assert created["class_name"] == "VII-A"


# ---------------------------------------------------------------- roster


def test_roster_returns_class_and_students(db, make_class, make_student):
    class_id = make_class("VII-A")
    make_student(nis="2026001", full_name="Ayu", class_id=class_id)

    context = service(db).roster(class_id)

    assert context["class"]["class_name"] == "VII-A"
    assert [student["full_name"] for student in context["students"]] == ["Ayu"]


def test_roster_is_empty_for_class_without_students(db, make_class):
    class_id = make_class("VII-A")

    assert service(db).roster(class_id)["students"] == []


def test_roster_unknown_class_returns_404(db):
    with pytest.raises(ApiError):
        service(db).roster(999999)
