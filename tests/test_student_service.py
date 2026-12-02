"""Test aturan bisnis pengelolaan siswa."""

import pytest

from app.errors import ApiError
from app.services.student_service import StudentService


def service(db):
    return StudentService(db)


# ---------------------------------------------------------------- create


def test_create_student_with_all_fields(db, make_class):
    class_id = make_class("VII-A")

    created = service(db).create(
        {"nis": "2026001", "full_name": "Ayu Lestari", "gender": "P",
         "class_id": class_id}
    )

    assert created["nis"] == "2026001"
    assert created["full_name"] == "Ayu Lestari"
    assert created["gender"] == "P"
    assert created["class_name"] == "VII-A"
    assert created["is_active"] is True


def test_create_student_without_optional_fields(db, make_class):
    class_id = make_class()

    created = service(db).create({"full_name": "Ayu", "class_id": class_id})

    assert created["nis"] is None
    assert created["gender"] is None


def test_empty_nis_is_stored_as_null(db, make_class):
    class_id = make_class()

    created = service(db).create(
        {"full_name": "Ayu", "class_id": class_id, "nis": "   "}
    )

    assert created["nis"] is None


def test_two_students_may_have_no_nis(db, make_class):
    class_id = make_class()
    service(db).create({"full_name": "Ayu", "class_id": class_id})
    service(db).create({"full_name": "Budi", "class_id": class_id})

    assert db.execute("SELECT COUNT(*) FROM students").fetchone()[0] == 2


def test_duplicate_nis_is_rejected(db, make_class):
    class_id = make_class()
    service(db).create(
        {"full_name": "Ayu", "class_id": class_id, "nis": "2026001"}
    )

    with pytest.raises(ApiError) as error:
        service(db).create(
            {"full_name": "Budi", "class_id": class_id, "nis": "2026001"}
        )

    assert error.value.code == "duplicate_nis"
    assert error.value.http_status == 409


def test_duplicate_nis_detected_even_when_other_student_is_inactive(db, make_class):
    class_id = make_class()
    service(db).create(
        {"full_name": "Ayu", "class_id": class_id, "nis": "2026001"}
    )
    db.execute("UPDATE students SET is_active = 0")
    db.commit()

    with pytest.raises(ApiError) as error:
        service(db).create(
            {"full_name": "Budi", "class_id": class_id, "nis": "2026001"}
        )

    assert error.value.code == "duplicate_nis"


@pytest.mark.parametrize("raw", ["", "   ", None])
def test_create_student_requires_full_name(db, make_class, raw):
    class_id = make_class()

    with pytest.raises(ApiError) as error:
        service(db).create({"full_name": raw, "class_id": class_id})

    assert error.value.http_status == 400


def test_create_student_rejects_name_over_100_chars(db, make_class):
    class_id = make_class()

    with pytest.raises(ApiError):
        service(db).create({"full_name": "x" * 101, "class_id": class_id})


def test_create_student_rejects_nis_over_30_chars(db, make_class):
    class_id = make_class()

    with pytest.raises(ApiError):
        service(db).create(
            {"full_name": "Ayu", "class_id": class_id, "nis": "1" * 31}
        )


def test_gender_is_normalized_to_uppercase(db, make_class):
    class_id = make_class()

    created = service(db).create(
        {"full_name": "Ayu", "class_id": class_id, "gender": " p "}
    )

    assert created["gender"] == "P"


def test_invalid_gender_is_rejected(db, make_class):
    class_id = make_class()

    with pytest.raises(ApiError) as error:
        service(db).create(
            {"full_name": "Ayu", "class_id": class_id, "gender": "X"}
        )

    assert error.value.code == "invalid_gender"


def test_create_student_requires_existing_class(db):
    with pytest.raises(ApiError) as error:
        service(db).create({"full_name": "Ayu", "class_id": 999999})

    assert error.value.http_status == 400
    assert "class_id" in error.value.fields


def test_create_student_rejects_inactive_class(db, make_class):
    class_id = make_class("VII-A", is_active=0)

    with pytest.raises(ApiError) as error:
        service(db).create({"full_name": "Ayu", "class_id": class_id})

    assert error.value.code == "inactive_reference"


def test_create_student_requires_class_id(db):
    with pytest.raises(ApiError):
        service(db).create({"full_name": "Ayu"})


# ---------------------------------------------------------------- read


def test_list_filters_by_class(db, make_class, make_student):
    first = make_class("VII-A")
    second = make_class("VIII-B")
    make_student(nis="1", full_name="Ayu", class_id=first)
    make_student(nis="2", full_name="Budi", class_id=second)

    assert [row["full_name"] for row in service(db).list(class_id=first)] == ["Ayu"]


def test_list_searches_name_and_nis(db, make_class, make_student):
    class_id = make_class()
    make_student(nis="2026001", full_name="Ayu Lestari", class_id=class_id)
    make_student(nis="2026002", full_name="Budi Santoso", class_id=class_id)

    assert [row["full_name"] for row in service(db).list(search="budi")] == [
        "Budi Santoso"
    ]
    assert [row["full_name"] for row in service(db).list(search="2026001")] == [
        "Ayu Lestari"
    ]


def test_list_hides_inactive_by_default(db, make_class, make_student):
    class_id = make_class()
    make_student(nis="1", full_name="Ayu", class_id=class_id)
    make_student(nis="2", full_name="Budi", class_id=class_id, is_active=0)

    assert len(service(db).list()) == 1
    assert len(service(db).list(include_inactive=True)) == 2


def test_list_rejects_non_numeric_class_id(db):
    with pytest.raises(ApiError):
        service(db).list(class_id="abc")


def test_get_unknown_student_returns_404(db):
    with pytest.raises(ApiError) as error:
        service(db).get(999999)

    assert error.value.http_status == 404


# ---------------------------------------------------------------- update


def test_update_student_changes_fields(db, make_class, make_student):
    class_id = make_class()
    student_id = make_student(class_id=class_id, full_name="Ayu")

    updated = service(db).update(
        student_id, {"full_name": "Ayu Lestari", "gender": "P", "nis": "2026009"}
    )

    assert updated["full_name"] == "Ayu Lestari"
    assert updated["gender"] == "P"
    assert updated["nis"] == "2026009"


def test_update_student_keeps_untouched_fields(db, make_class, make_student):
    class_id = make_class()
    student_id = make_student(
        class_id=class_id, full_name="Ayu", nis="2026001", gender="P"
    )

    updated = service(db).update(student_id, {"full_name": "Ayu Lestari"})

    assert updated["nis"] == "2026001"
    assert updated["gender"] == "P"


def test_update_student_can_move_class(db, make_class, make_student):
    first = make_class("VII-A")
    second = make_class("VIII-B")
    student_id = make_student(class_id=first)

    updated = service(db).update(student_id, {"class_id": second})

    assert updated["class_id"] == second
    assert updated["class_name"] == "VIII-B"


def test_moving_class_does_not_change_old_attendance(
    db, make_class, make_student, make_attendance
):
    first = make_class("VII-A")
    second = make_class("VIII-B")
    student_id = make_student(class_id=first)
    make_attendance(student_id, first)

    service(db).update(student_id, {"class_id": second})

    snapshot = db.execute("SELECT class_id FROM attendance").fetchone()["class_id"]
    assert snapshot == first


def test_update_student_can_clear_nis(db, make_class, make_student):
    class_id = make_class()
    student_id = make_student(class_id=class_id, nis="2026001")

    updated = service(db).update(student_id, {"nis": None})

    assert updated["nis"] is None


def test_update_student_rejects_duplicate_nis(db, make_class, make_student):
    class_id = make_class()
    make_student(nis="2026001", full_name="Ayu", class_id=class_id)
    second = make_student(nis="2026002", full_name="Budi", class_id=class_id)

    with pytest.raises(ApiError) as error:
        service(db).update(second, {"nis": "2026001"})

    assert error.value.code == "duplicate_nis"


def test_update_student_keeps_own_nis(db, make_class, make_student):
    class_id = make_class()
    student_id = make_student(nis="2026001", class_id=class_id)

    updated = service(db).update(student_id, {"nis": "2026001"})

    assert updated["nis"] == "2026001"


def test_update_student_rejects_inactive_target_class(db, make_class, make_student):
    active = make_class("VII-A")
    inactive = make_class("VIII-B", is_active=0)
    student_id = make_student(class_id=active)

    with pytest.raises(ApiError) as error:
        service(db).update(student_id, {"class_id": inactive})

    assert error.value.code == "inactive_reference"


def test_update_student_can_deactivate(db, make_class, make_student):
    class_id = make_class()
    student_id = make_student(class_id=class_id)

    updated = service(db).update(student_id, {"is_active": False})

    assert updated["is_active"] is False


def test_update_student_cannot_reactivate_in_inactive_class(
    db, make_class, make_student
):
    inactive_class = make_class("VIII-B", is_active=0)
    student_id = make_student(class_id=inactive_class, is_active=0)

    with pytest.raises(ApiError) as error:
        service(db).update(student_id, {"is_active": True})

    assert error.value.code == "inactive_reference"
    assert error.value.http_status == 400


def test_update_unknown_student_returns_404(db):
    with pytest.raises(ApiError) as error:
        service(db).update(999999, {"full_name": "Ayu"})

    assert error.value.http_status == 404


# ---------------------------------------------------------------- delete


@pytest.mark.parametrize("active", [True, False])
def test_delete_student_with_history_is_rejected(
    db, make_class, make_student, make_attendance, active
):
    class_id = make_class()
    student_id = make_student(class_id=class_id)
    make_attendance(student_id, class_id)

    service(db).update(student_id, {"is_active": active})
    with pytest.raises(ApiError) as error:
        service(db).delete(student_id)
    assert error.value.http_status == 409
    assert db.execute(
        "SELECT is_active FROM students WHERE id = ?", (student_id,)
    ).fetchone()["is_active"] == int(active)
    assert db.execute("SELECT COUNT(*) FROM attendance").fetchone()[0] == 1


def test_delete_student_without_history_removes_row(db, make_class, make_student):
    class_id = make_class()
    student_id = make_student(class_id=class_id)

    result = service(db).delete(student_id)

    assert result == {"id": student_id, "deleted": True}
    assert db.execute("SELECT COUNT(*) FROM students").fetchone()[0] == 0


def test_delete_unknown_student_returns_404(db):
    with pytest.raises(ApiError) as error:
        service(db).delete(999999)

    assert error.value.http_status == 404


# ---------------------------------------------------------------- detail


def test_detail_includes_attendance_summary(
    db, make_class, make_student, make_attendance
):
    class_id = make_class()
    student_id = make_student(class_id=class_id)
    make_attendance(student_id, class_id, attendance_date="2026-12-01", status="hadir")
    make_attendance(student_id, class_id, attendance_date="2026-12-02", status="alpa")

    context = service(db).detail(student_id)

    assert context["student"]["full_name"] == "Ayu Lestari"
    assert context["attendance_summary"]["hadir"] == 1
    assert context["attendance_summary"]["alpa"] == 1
    assert context["attendance_summary"]["total"] == 2
    assert context["attendance_summary"]["percentage"]["hadir"] == 50.0


def test_detail_without_attendance_has_zero_percentages(db, make_class, make_student):
    class_id = make_class()
    student_id = make_student(class_id=class_id)

    summary = service(db).detail(student_id)["attendance_summary"]

    assert summary["total"] == 0
    assert summary["percentage"]["hadir"] == 0.0


def test_detail_unknown_student_returns_404(db):
    with pytest.raises(ApiError):
        service(db).detail(999999)
