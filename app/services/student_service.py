"""Aturan bisnis pengelolaan data siswa."""

from __future__ import annotations

import sqlite3
from typing import Any

from app.errors import (
    MISSING,
    ApiError,
    as_gender,
    as_int,
    as_text,
    blank_to_none,
    not_found,
    validation_error,
)
from app.repositories.students import StudentRepository
from app.services.class_service import ClassService

MAX_FULL_NAME = 100
MAX_NIS = 30


def to_dict(student: dict[str, Any]) -> dict[str, Any]:
    """Bentuk JSON untuk satu siswa."""
    return {
        "id": student["id"],
        "nis": student["nis"],
        "full_name": student["full_name"],
        "gender": student["gender"],
        "class_id": student["class_id"],
        "class_name": student["class_name"],
        "is_active": bool(student["is_active"]),
        "created_at": student["created_at"],
        "updated_at": student["updated_at"],
    }


class StudentService:
    """Validasi dan penyimpanan data siswa."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        self.students = StudentRepository(connection)
        self.classes = ClassService(connection)

    # ------------------------------------------------------------------
    # Validasi
    # ------------------------------------------------------------------

    def _full_name(self, value: Any) -> str:
        return as_text(
            value, field="full_name", label="Nama siswa", max_length=MAX_FULL_NAME
        )

    def _nis(self, value: Any) -> str | None:
        return as_text(
            value,
            field="nis",
            label="NIS",
            max_length=MAX_NIS,
            required=False,
        )

    def _ensure_nis_available(
        self, nis: str | None, exclude_id: int | None = None
    ) -> None:
        if nis is None:
            return

        existing = self.students.get_by_nis(nis)
        if existing is not None and existing["id"] != exclude_id:
            raise ApiError(
                "duplicate_nis",
                f"NIS '{nis}' sudah dipakai siswa lain.",
                http_status=409,
                fields={"nis": "sudah dipakai"},
            )

    def _existing(self, student_id: int) -> dict[str, Any]:
        student = self.students.get(student_id)
        if student is None:
            raise not_found("Siswa")
        return student

    # ------------------------------------------------------------------
    # Operasi
    # ------------------------------------------------------------------

    def list(
        self,
        class_id: Any = None,
        search: str | None = None,
        include_inactive: bool = False,
    ) -> list[dict[str, Any]]:
        class_id = blank_to_none(class_id)
        parsed_class_id = (
            as_int(class_id, field="class_id", label="Kelas")
            if class_id is not None
            else None
        )

        return [
            to_dict(student)
            for student in self.students.list(
                class_id=parsed_class_id,
                search=search.strip() if search else None,
                include_inactive=include_inactive,
            )
        ]

    def get(self, student_id: Any) -> dict[str, Any]:
        identifier = as_int(student_id, field="id", label="ID siswa")
        return to_dict(self._existing(identifier))

    def create(self, payload: dict[str, Any]) -> dict[str, Any]:
        full_name = self._full_name(payload.get("full_name"))
        nis = self._nis(payload.get("nis"))
        gender = as_gender(payload.get("gender"))
        class_id = self.classes.ensure_active_class(payload.get("class_id"))

        self._ensure_nis_available(nis)

        try:
            created = self.students.create(
                full_name=full_name, class_id=class_id, nis=nis, gender=gender
            )
        except sqlite3.IntegrityError:
            raise ApiError(
                "duplicate_nis",
                "NIS sudah dipakai siswa lain.",
                http_status=409,
            ) from None

        return to_dict(created)

    def update(self, student_id: Any, payload: dict[str, Any]) -> dict[str, Any]:
        identifier = as_int(student_id, field="id", label="ID siswa")
        existing = self._existing(identifier)

        changes: dict[str, Any] = {}

        if payload.get("full_name", MISSING) is not MISSING:
            changes["full_name"] = self._full_name(payload["full_name"])

        if payload.get("nis", MISSING) is not MISSING:
            nis = self._nis(payload["nis"])
            self._ensure_nis_available(nis, exclude_id=identifier)
            changes["nis"] = nis

        if payload.get("gender", MISSING) is not MISSING:
            changes["gender"] = as_gender(payload["gender"])

        if payload.get("class_id", MISSING) is not MISSING:
            changes["class_id"] = self.classes.ensure_active_class(
                payload["class_id"]
            )

        if payload.get("is_active", MISSING) is not MISSING:
            from app.errors import as_bool

            changes["is_active"] = as_bool(
                payload["is_active"], field="is_active", label="Status aktif"
            )

        if changes.get("is_active") is True:
            self.classes.ensure_active_class(
                changes.get("class_id", existing["class_id"])
            )

        try:
            updated = self.students.update(identifier, changes)
        except sqlite3.IntegrityError:
            raise ApiError(
                "duplicate_nis",
                "NIS sudah dipakai siswa lain.",
                http_status=409,
            ) from None

        if updated is None:
            raise not_found("Siswa")

        return to_dict(updated)

    def delete(self, student_id: Any) -> dict[str, Any]:
        """Hapus permanen hanya bila siswa tidak memiliki histori."""
        identifier = as_int(student_id, field="id", label="ID siswa")
        self._existing(identifier)

        if self.students.count_attendance(identifier) > 0:
            raise ApiError(
                "student_has_attendance",
                "Siswa memiliki riwayat absensi dan tidak dapat dihapus. "
                "Gunakan Nonaktifkan untuk mengeluarkannya dari roster aktif.",
                http_status=409,
            )

        self.students.delete(identifier)
        return {"id": identifier, "deleted": True}

    # ------------------------------------------------------------------
    # Pendukung halaman
    # ------------------------------------------------------------------

    def detail(self, student_id: Any) -> dict[str, Any]:
        """Profil siswa beserta ringkasan absensinya."""
        identifier = as_int(student_id, field="id", label="ID siswa")
        student = self._existing(identifier)
        summary = self.students.attendance_summary(identifier)

        return {
            "student": to_dict(student),
            "attendance_summary": {
                **summary,
                "percentage": {
                    status: (
                        round(100 * summary[status] / summary["total"], 2)
                        if summary["total"]
                        else 0.0
                    )
                    for status in ("hadir", "izin", "sakit", "alpa")
                },
            },
        }
