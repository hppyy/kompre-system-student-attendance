"""Test repository: akses data tanpa aturan bisnis."""

import pytest


def test_class_repository_create_and_get(db, make_class):
    from app.repositories.classes import ClassRepository

    repository = ClassRepository(db)
    created = repository.create("VII-A")

    assert created.class_name == "VII-A"
    assert created.is_active is True
    assert repository.get(created.id) == created


def test_class_repository_get_by_name_is_case_sensitive(db, make_class):
    from app.repositories.classes import ClassRepository

    repository = ClassRepository(db)
    repository.create("VII-A")

    assert repository.get_by_name("VII-A") is not None
    assert repository.get_by_name("vii-a") is None


def test_class_repository_search_is_case_insensitive(db, make_class):
    from app.repositories.classes import ClassRepository

    repository = ClassRepository(db)
    repository.create("VII-A")
    repository.create("VIII-B")

    assert [c.class_name for c in repository.list(search="vii")] == ["VII-A", "VIII-B"]


def test_class_repository_hides_inactive_by_default(db, make_class):
    from app.repositories.classes import ClassRepository

    repository = ClassRepository(db)
    active = repository.create("VII-A")
    inactive = repository.create("VIII-B")
    repository.update(inactive.id, None, False)

    assert [c.id for c in repository.list()] == [active.id]
    assert len(repository.list(include_inactive=True)) == 2


def test_class_repository_update_only_given_fields(db, make_class):
    from app.repositories.classes import ClassRepository

    repository = ClassRepository(db)
    created = repository.create("VII-A")
    updated = repository.update(created.id, "VII-B", None)

    assert updated.class_name == "VII-B"
    assert updated.is_active is True


def test_class_repository_counts(db, make_class):
    from app.repositories.classes import ClassRepository

    repository = ClassRepository(db)
    repository.create("VII-A")
    repository.create("VIII-B")

    assert repository.count() == 2
    assert repository.count(active_only=True) == 2


def test_student_repository_create_returns_class_name(db, make_class):
    from app.repositories.students import StudentRepository

    class_id = make_class("VII-A")
    repository = StudentRepository(db)
    created = repository.create(
        full_name="Ayu Lestari", class_id=class_id, nis="2026001", gender="P"
    )

    assert created["class_name"] == "VII-A"
    assert created["nis"] == "2026001"
    assert created["gender"] == "P"


def test_student_repository_filter_by_class(db, make_class):
    from app.repositories.students import StudentRepository

    first = make_class("VII-A")
    second = make_class("VIII-B")
    repository = StudentRepository(db)
    repository.create("Ayu", first)
    repository.create("Budi", second)

    assert [s["full_name"] for s in repository.list(class_id=first)] == ["Ayu"]


def test_student_repository_search_matches_name_and_nis(db, make_class):
    from app.repositories.students import StudentRepository

    class_id = make_class()
    repository = StudentRepository(db)
    repository.create("Ayu Lestari", class_id, nis="2026001")
    repository.create("Budi Santoso", class_id, nis="2026002")

    assert [s["full_name"] for s in repository.list(search="ayu")] == ["Ayu Lestari"]
    assert [s["full_name"] for s in repository.list(search="2026002")] == [
        "Budi Santoso"
    ]


def test_student_repository_update_can_move_class(db, make_class):
    from app.repositories.students import StudentRepository

    first = make_class("VII-A")
    second = make_class("VIII-B")
    repository = StudentRepository(db)
    created = repository.create("Ayu", first)

    updated = repository.update(created["id"], {"class_id": second})

    assert updated["class_id"] == second
    assert updated["class_name"] == "VIII-B"


def test_student_repository_hides_inactive_by_default(db, make_class):
    from app.repositories.students import StudentRepository

    class_id = make_class()
    repository = StudentRepository(db)
    repository.create("Ayu", class_id)
    repository.create("Budi", class_id, is_active=False)

    assert len(repository.list()) == 1
    assert len(repository.list(include_inactive=True)) == 2


def test_student_repository_list_unrecorded(db, make_class):
    from app.repositories.students import StudentRepository

    repository = StudentRepository(db)
    seventh = make_class("VII-A")
    eighth = make_class("VIII-B")

    zaki = repository.create("Zaki", seventh)["id"]
    ayu = repository.create("Ayu", seventh)["id"]
    repository.create("Budi", eighth)
    repository.create("Citra", eighth, is_active=False)

    db.execute(
        "INSERT INTO attendance"
        " (student_id, class_id, attendance_date, status, created_at, updated_at)"
        " VALUES (?, ?, '2026-12-02', 'hadir', 'now', 'now')",
        (ayu, seventh),
    )
    db.commit()

    rows = repository.list_unrecorded("2026-12-02")

    # Budi (kelas lain) tetap muncul; urut class_name lalu full_name.
    # 'VII-A' < 'VIII-B' karena '-' (45) < 'I' (73).
    assert [(row["class_name"], row["full_name"]) for row in rows] == [
        ("VII-A", "Zaki"),
        ("VIII-B", "Budi"),
    ]
    assert rows[0]["id"] == zaki


def test_student_repository_list_unrecorded_excludes_inactive(db, make_class):
    from app.repositories.students import StudentRepository

    repository = StudentRepository(db)
    class_id = make_class()
    repository.create("Ayu", class_id)
    repository.create("Budi", class_id, is_active=False)

    rows = repository.list_unrecorded("2026-12-02")

    assert [row["full_name"] for row in rows] == ["Ayu"]


def test_student_repository_list_unrecorded_is_per_date(db, make_class):
    from app.repositories.students import StudentRepository

    repository = StudentRepository(db)
    class_id = make_class()
    student_id = repository.create("Ayu", class_id)["id"]

    db.execute(
        "INSERT INTO attendance"
        " (student_id, class_id, attendance_date, status, created_at, updated_at)"
        " VALUES (?, ?, '2026-12-02', 'hadir', 'now', 'now')",
        (student_id, class_id),
    )
    db.commit()

    assert repository.list_unrecorded("2026-12-02") == []
    # Absensi di tanggal lain tidak memengaruhi daftar tanggal ini.
    assert [row["full_name"] for row in repository.list_unrecorded("2026-12-03")] == [
        "Ayu"
    ]


def test_attendance_repository_create_and_join_fields(db, make_student):
    from app.repositories.attendance import AttendanceRepository

    student_id = make_student(nis="2026001", full_name="Ayu Lestari")
    repository = AttendanceRepository(db)
    created = repository.create(student_id, 1, "2026-12-02", "hadir")

    assert created["student_name"] == "Ayu Lestari"
    assert created["nis"] == "2026001"
    assert created["class_name"] == "VII-A"


def test_attendance_repository_list_filters(db, make_student, make_attendance):
    from app.repositories.attendance import AttendanceRepository

    student_id = make_student()
    make_attendance(student_id, attendance_date="2026-12-01", status="hadir")
    make_attendance(student_id, attendance_date="2026-12-02", status="sakit")

    repository = AttendanceRepository(db)

    assert len(repository.list()) == 2
    assert len(repository.list(date="2026-12-01")) == 1
    assert len(repository.list(status="sakit")) == 1
    assert len(repository.list(start_date="2026-12-02", end_date="2026-12-02")) == 1


def test_attendance_repository_range_is_inclusive(db, make_student, make_attendance):
    from app.repositories.attendance import AttendanceRepository

    student_id = make_student()
    make_attendance(student_id, attendance_date="2026-12-01")
    make_attendance(student_id, attendance_date="2026-12-05")
    make_attendance(student_id, attendance_date="2026-12-10")

    repository = AttendanceRepository(db)
    rows = repository.list(start_date="2026-12-01", end_date="2026-12-05")

    assert [row["attendance_date"] for row in rows] == ["2026-12-01", "2026-12-05"]


def test_attendance_repository_create_many_is_atomic(db, make_student):
    from app.repositories.attendance import AttendanceRepository

    first = make_student(nis="1", full_name="Ayu")
    second = make_student(nis="2", full_name="Budi")
    repository = AttendanceRepository(db)

    created = repository.create_many(
        [
            {"student_id": first, "class_id": 1, "attendance_date": "2026-12-02",
             "status": "hadir"},
            {"student_id": second, "class_id": 1, "attendance_date": "2026-12-02",
             "status": "izin"},
        ]
    )

    assert len(created) == 2
    assert db.execute("SELECT COUNT(*) FROM attendance").fetchone()[0] == 2


def test_attendance_repository_create_many_rolls_back_on_conflict(db, make_student):
    import sqlite3

    from app.repositories.attendance import AttendanceRepository

    student_id = make_student()
    repository = AttendanceRepository(db)

    with pytest.raises(sqlite3.IntegrityError):
        repository.create_many(
            [
                {"student_id": student_id, "class_id": 1,
                 "attendance_date": "2026-12-02", "status": "hadir"},
                {"student_id": student_id, "class_id": 1,
                 "attendance_date": "2026-12-02", "status": "izin"},
            ]
        )

    assert db.execute("SELECT COUNT(*) FROM attendance").fetchone()[0] == 0


def test_attendance_repository_status_totals(db, make_student, make_attendance):
    from app.repositories.attendance import AttendanceRepository

    student_id = make_student()
    make_attendance(student_id, attendance_date="2026-12-01", status="hadir")
    make_attendance(student_id, attendance_date="2026-12-02", status="hadir")
    make_attendance(student_id, attendance_date="2026-12-03", status="alpa")

    totals = AttendanceRepository(db).status_totals("2026-12-01", "2026-12-31")

    assert totals == {"hadir": 2, "izin": 0, "sakit": 0, "alpa": 1, "total": 3}


def test_attendance_repository_totals_by_class_use_snapshot(
    db, make_class, make_student, make_attendance
):
    """Rekap per kelas memakai attendance.class_id, bukan kelas siswa sekarang."""
    from app.repositories.attendance import AttendanceRepository

    old_class = make_class("VII-A")
    new_class = make_class("VIII-B")
    student_id = make_student(class_id=old_class)
    make_attendance(student_id, old_class, attendance_date="2026-12-01")

    db.execute("UPDATE students SET class_id = ? WHERE id = ?", (new_class, student_id))
    db.commit()

    rows = AttendanceRepository(db).totals_by_class("2026-12-01", "2026-12-31")
    by_class = {row["class_id"]: row for row in rows}

    assert old_class in by_class
    assert new_class not in by_class
