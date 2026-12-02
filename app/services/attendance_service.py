"""Aturan bisnis pencatatan absensi.

Semua validasi yang membutuhkan data tersimpan (keberadaan siswa/kelas,
status aktif, snapshot kelas, duplikat) berada di sini — bukan di routes
maupun repositories.
"""

from __future__ import annotations

import sqlite3
from typing import Any

from app.errors import (
    MISSING,
    ApiError,
    as_int,
    as_iso_date,
    as_notes,
    as_status,
    blank_to_none,
    validation_error,
)
from app.repositories.attendance import AttendanceRepository
from app.repositories.classes import ClassRepository
from app.repositories.students import StudentRepository


class AttendanceService:
    """Validasi dan penyimpanan record absensi."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        self.attendance = AttendanceRepository(connection)
        self.students = StudentRepository(connection)
        self.classes = ClassRepository(connection)

    # ------------------------------------------------------------------
    # Validasi bersama
    # ------------------------------------------------------------------

    def _active_class(self, raw_value: Any, field: str = "class_id") -> int:
        class_id = as_int(raw_value, field=field, label="Kelas")
        school_class = self.classes.get(class_id)

        if school_class is None:
            raise validation_error(field, "Kelas tidak ditemukan.")

        if not school_class.is_active:
            raise ApiError(
                "inactive_reference",
                "Kelas sudah tidak aktif.",
                http_status=400,
                fields={field: "kelas nonaktif"},
            )

        return class_id

    def _active_student(self, raw_value: Any) -> dict[str, Any]:
        student_id = as_int(raw_value, field="student_id", label="Siswa")
        student = self.students.get(student_id)

        if student is None:
            raise validation_error("student_id", "Siswa tidak ditemukan.")

        if not student["is_active"]:
            raise ApiError(
                "inactive_reference",
                "Siswa sudah tidak aktif.",
                http_status=400,
                fields={"student_id": "siswa nonaktif"},
            )

        return student

    def _attendance_date(self, raw_value: Any) -> str:
        parsed = as_iso_date(
            raw_value,
            field="attendance_date",
            label="Tanggal absensi",
            allow_future=False,
        )
        return parsed.isoformat()

    def _ensure_class_matches(self, student: dict[str, Any], class_id: int) -> None:
        if student["class_id"] != class_id:
            raise ApiError(
                "class_mismatch",
                "Siswa tidak terdaftar pada kelas yang dipilih.",
                http_status=400,
                fields={"class_id": "tidak sesuai kelas siswa"},
            )

    def _ensure_not_duplicate(
        self, student_id: int, attendance_date: str, exclude_id: int | None = None
    ) -> None:
        existing = self.attendance.get_by_student_and_date(student_id, attendance_date)
        if existing is not None and existing["id"] != exclude_id:
            raise ApiError(
                "duplicate_attendance",
                f"Absensi siswa ini pada {attendance_date} sudah tercatat.",
                http_status=409,
                fields={"student_id": "sudah tercatat pada tanggal tersebut"},
            )

    def get(self, attendance_id: Any) -> dict[str, Any]:
        """Satu record absensi berdasarkan id."""
        identifier = as_int(attendance_id, field="id", label="ID absensi")
        record = self.attendance.get(identifier)

        if record is None:
            raise ApiError("not_found", "Absensi tidak ditemukan.", http_status=404)

        return record

    # ------------------------------------------------------------------
    # Operasi
    # ------------------------------------------------------------------

    def create(self, payload: dict[str, Any]) -> dict[str, Any]:
        student = self._active_student(payload.get("student_id"))
        class_id = self._active_class(payload.get("class_id"))
        self._ensure_class_matches(student, class_id)

        attendance_date = self._attendance_date(payload.get("attendance_date"))
        status = as_status(payload.get("status"))
        notes = as_notes(payload.get("notes"))

        self._ensure_not_duplicate(student["id"], attendance_date)

        try:
            return self.attendance.create(
                student["id"], class_id, attendance_date, status, notes
            )
        except sqlite3.IntegrityError:
            # Backstop untuk double-submit: unique constraint di database.
            raise ApiError(
                "duplicate_attendance",
                f"Absensi siswa ini pada {attendance_date} sudah tercatat.",
                http_status=409,
            ) from None

    def update(self, attendance_id: Any, payload: dict[str, Any]) -> dict[str, Any]:
        identifier = as_int(attendance_id, field="id", label="ID absensi")
        existing = self.attendance.get(identifier)
        if existing is None:
            raise ApiError("not_found", "Absensi tidak ditemukan.", http_status=404)

        changes: dict[str, Any] = {}

        if payload.get("student_id", MISSING) is not MISSING:
            student = self._active_student(payload["student_id"])
            changes["student_id"] = student["id"]
        else:
            student = self.students.get(existing["student_id"])
            if student is None:
                raise ApiError(
                    "not_found", "Siswa pada absensi ini tidak ditemukan.", 404
                )
            changes["student_id"] = student["id"]

        if payload.get("class_id", MISSING) is not MISSING:
            changes["class_id"] = self._active_class(payload["class_id"])
        else:
            changes["class_id"] = existing["class_id"]

        if payload.get("attendance_date", MISSING) is not MISSING:
            changes["attendance_date"] = self._attendance_date(
                payload["attendance_date"]
            )
        else:
            changes["attendance_date"] = existing["attendance_date"]

        if payload.get("status", MISSING) is not MISSING:
            changes["status"] = as_status(payload["status"])

        if payload.get("notes", MISSING) is not MISSING:
            changes["notes"] = as_notes(payload["notes"])

        self._ensure_class_matches(student, changes["class_id"])
        self._ensure_not_duplicate(
            changes["student_id"], changes["attendance_date"], exclude_id=identifier
        )

        try:
            updated = self.attendance.update(identifier, changes)
        except sqlite3.IntegrityError:
            raise ApiError(
                "duplicate_attendance",
                "Perubahan ini bentrok dengan absensi lain pada tanggal yang sama.",
                http_status=409,
            ) from None

        if updated is None:
            raise ApiError("not_found", "Absensi tidak ditemukan.", http_status=404)

        return updated

    def save_roster(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Menyimpan absensi satu kelas untuk satu tanggal.

        Record yang sudah ada diperbarui (id tetap), yang belum ada dibuat.
        Seluruh batch berjalan dalam satu transaksi: satu entri tidak valid
        membatalkan semuanya.
        """
        class_id = self._active_class(payload.get("class_id"))
        attendance_date = self._attendance_date(payload.get("attendance_date"))

        entries = payload.get("entries")
        if not isinstance(entries, list) or not entries:
            raise validation_error("entries", "Daftar absensi wajib diisi.")

        rows: list[dict[str, Any]] = []
        seen_students: set[int] = set()

        for index, entry in enumerate(entries):
            if not isinstance(entry, dict):
                raise validation_error(
                    f"entries[{index}]", "Setiap entri harus berupa objek."
                )

            student = self._active_student(entry.get("student_id"))
            self._ensure_class_matches(student, class_id)

            if student["id"] in seen_students:
                raise validation_error(
                    f"entries[{index}].student_id",
                    "Siswa yang sama muncul lebih dari sekali.",
                )
            seen_students.add(student["id"])

            rows.append(
                {
                    "student_id": student["id"],
                    "class_id": class_id,
                    "attendance_date": attendance_date,
                    "status": as_status(entry.get("status")),
                    "notes": as_notes(entry.get("notes")),
                }
            )

        try:
            result = self.attendance.upsert_many(rows)
        except sqlite3.IntegrityError:
            raise ApiError(
                "duplicate_attendance",
                "Sebagian absensi tidak dapat disimpan; tidak ada data yang berubah.",
                http_status=409,
            ) from None

        return {
            "saved": len(result["records"]),
            "created": result["created"],
            "updated": result["updated"],
            "records": result["records"],
        }

    def list_records(
        self,
        date: Any = None,
        class_id: Any = None,
        student_id: Any = None,
        status: Any = None,
        start_date: Any = None,
        end_date: Any = None,
    ) -> list[dict[str, Any]]:
        """Riwayat absensi terfilter untuk API dan halaman."""
        date = blank_to_none(date)
        class_id = blank_to_none(class_id)
        student_id = blank_to_none(student_id)
        status = blank_to_none(status)
        start_date = blank_to_none(start_date)
        end_date = blank_to_none(end_date)

        if date is not None and (start_date is not None or end_date is not None):
            raise validation_error(
                "date",
                "Gunakan date saja atau start_date/end_date, jangan keduanya.",
            )

        parsed_date = (
            self._attendance_date(date) if date is not None else None
        )

        parsed_start = parsed_end = None
        if start_date is not None or end_date is not None:
            from app.services.report_service import ReportService

            parsed_start, parsed_end = ReportService(
                self.attendance.connection
            ).resolve_range(start_date, end_date)

        parsed_status = as_status(status) if status is not None else None
        parsed_class = (
            as_int(class_id, field="class_id", label="Kelas")
            if class_id is not None
            else None
        )
        parsed_student = (
            as_int(student_id, field="student_id", label="Siswa")
            if student_id is not None
            else None
        )

        return self.attendance.list(
            date=parsed_date,
            class_id=parsed_class,
            student_id=parsed_student,
            status=parsed_status,
            start_date=parsed_start,
            end_date=parsed_end,
        )

    def roster_context(self, class_id: int, attendance_date: str) -> list[dict[str, Any]]:
        """Daftar siswa aktif satu kelas beserta status absensinya (bila ada)."""
        self._active_class(class_id)
        parsed_date = self._attendance_date(attendance_date)

        existing = {
            row["student_id"]: row
            for row in self.attendance.list(
                date=parsed_date, class_id=class_id
            )
        }

        roster: list[dict[str, Any]] = []
        for student in self.students.list_by_class(class_id):
            record = existing.get(student["id"])
            roster.append(
                {
                    "student_id": student["id"],
                    "nis": student["nis"],
                    "full_name": student["full_name"],
                    "status": record["status"] if record else None,
                    "notes": record["notes"] if record else None,
                    "attendance_id": record["id"] if record else None,
                }
            )

        return roster
