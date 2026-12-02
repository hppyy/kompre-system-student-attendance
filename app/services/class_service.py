"""Aturan bisnis pengelolaan kelas/rombel."""

from __future__ import annotations

import sqlite3
from typing import Any

from app.errors import (
    MISSING,
    ApiError,
    as_bool,
    as_int,
    as_text,
    not_found,
    validation_error,
)
from app.repositories.classes import ClassRepository

MAX_CLASS_NAME = 50


def to_dict(school_class) -> dict[str, Any]:
    """Bentuk JSON untuk satu kelas."""
    return {
        "id": school_class.id,
        "class_name": school_class.class_name,
        "is_active": school_class.is_active,
        "created_at": school_class.created_at,
        "updated_at": school_class.updated_at,
    }


class ClassService:
    """Validasi dan penyimpanan data kelas."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        self.classes = ClassRepository(connection)

    # ------------------------------------------------------------------
    # Validasi
    # ------------------------------------------------------------------

    def _class_name(self, value: Any) -> str:
        return as_text(
            value,
            field="class_name",
            label="Nama kelas",
            max_length=MAX_CLASS_NAME,
        )

    def _ensure_name_available(
        self, class_name: str, exclude_id: int | None = None
    ) -> None:
        existing = self.classes.get_by_name(class_name)
        if existing is not None and existing.id != exclude_id:
            raise ApiError(
                "duplicate_class",
                f"Nama kelas '{class_name}' sudah dipakai.",
                http_status=409,
                fields={"class_name": "sudah dipakai"},
            )

    def _existing(self, class_id: int):
        school_class = self.classes.get(class_id)
        if school_class is None:
            raise not_found("Kelas")
        return school_class

    # ------------------------------------------------------------------
    # Operasi
    # ------------------------------------------------------------------

    def list(
        self, search: str | None = None, include_inactive: bool = False
    ) -> list[dict[str, Any]]:
        return self.classes.list_with_counts(
            search=search.strip() if search else None,
            include_inactive=include_inactive,
        )

    def get(self, class_id: Any) -> dict[str, Any]:
        identifier = as_int(class_id, field="id", label="ID kelas")
        return to_dict(self._existing(identifier))

    def create(self, payload: dict[str, Any]) -> dict[str, Any]:
        class_name = self._class_name(payload.get("class_name"))
        self._ensure_name_available(class_name)

        try:
            created = self.classes.create(class_name)
        except sqlite3.IntegrityError:
            raise ApiError(
                "duplicate_class",
                f"Nama kelas '{class_name}' sudah dipakai.",
                http_status=409,
            ) from None

        return to_dict(created)

    def update(self, class_id: Any, payload: dict[str, Any]) -> dict[str, Any]:
        identifier = as_int(class_id, field="id", label="ID kelas")
        self._existing(identifier)

        changes: dict[str, Any] = {}

        if payload.get("class_name", MISSING) is not MISSING:
            class_name = self._class_name(payload["class_name"])
            self._ensure_name_available(class_name, exclude_id=identifier)
            changes["class_name"] = class_name

        is_active: bool | None = None
        if payload.get("is_active", MISSING) is not MISSING:
            is_active = as_bool(
                payload["is_active"], field="is_active", label="Status aktif"
            )

            if is_active is False and self.classes.count_students(
                identifier, active_only=True
            ) > 0:
                raise ApiError(
                    "class_not_empty",
                    "Kelas masih memiliki siswa aktif. Pindahkan atau "
                    "nonaktifkan siswa terlebih dahulu.",
                    http_status=409,
                    fields={"class_id": "masih berisi siswa aktif"},
                )

        try:
            updated = self.classes.update(
                identifier, changes.get("class_name"), is_active
            )
        except sqlite3.IntegrityError:
            raise ApiError(
                "duplicate_class",
                "Nama kelas sudah dipakai.",
                http_status=409,
            ) from None

        if updated is None:
            raise not_found("Kelas")

        return to_dict(updated)

    def delete(self, class_id: Any) -> dict[str, Any]:
        """Hapus kelas bila aman, atau nonaktifkan bila sudah punya histori.

        Urutan pemeriksaan: siswa terdaftar lebih dulu (409), baru histori
        absensi (deactivate). Kelas yang masih berisi siswa harus
        dikosongkan dulu agar roster tidak menggantung.
        """
        identifier = as_int(class_id, field="id", label="ID kelas")
        self._existing(identifier)

        if self.classes.count_students(identifier, active_only=True) > 0:
            raise ApiError(
                "class_not_empty",
                "Kelas masih memiliki siswa aktif. Pindahkan atau "
                "nonaktifkan siswa terlebih dahulu.",
                http_status=409,
                fields={"class_id": "masih berisi siswa aktif"},
            )

        # Nonaktifkan bila masih ada histori absensi ATAU masih ada siswa
        # nonaktif yang menempel. Baris siswa dilindungi ON DELETE RESTRICT,
        # jadi menghapus kelasnya akan melanggar foreign key.
        has_history = self.classes.count_attendance(identifier) > 0
        has_inactive_students = self.classes.count_students(identifier) > 0

        if has_history or has_inactive_students:
            self.classes.update(identifier, None, False)
            return {"id": identifier, "deactivated": True}

        self.classes.delete(identifier)
        return {"id": identifier, "deleted": True}

    # ------------------------------------------------------------------
    # Pendukung halaman
    # ------------------------------------------------------------------

    def roster(self, class_id: Any) -> dict[str, Any]:
        """Detail kelas beserta daftar siswanya untuk halaman detail."""
        identifier = as_int(class_id, field="id", label="ID kelas")
        school_class = self._existing(identifier)

        from app.repositories.students import StudentRepository

        students = StudentRepository(self.classes.connection).list_by_class(identifier)

        return {
            "class": to_dict(school_class),
            "students": [
                {
                    "id": student["id"],
                    "nis": student["nis"],
                    "full_name": student["full_name"],
                    "gender": student["gender"],
                    "is_active": bool(student["is_active"]),
                }
                for student in students
            ],
        }

    def ensure_active_class(self, class_id: Any) -> int:
        """Validasi kelas ada dan aktif; dipakai StudentService."""
        identifier = as_int(class_id, field="class_id", label="Kelas")
        school_class = self.classes.get(identifier)

        if school_class is None:
            raise validation_error("class_id", "Kelas tidak ditemukan.")

        if not school_class.is_active:
            raise ApiError(
                "inactive_reference",
                "Kelas sudah tidak aktif.",
                http_status=400,
                fields={"class_id": "kelas nonaktif"},
            )

        return identifier
