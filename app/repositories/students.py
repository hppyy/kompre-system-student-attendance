"""Akses data tabel ``students``."""

from __future__ import annotations

import sqlite3
from typing import Any

from app.database import utcnow_iso
from app.models import Student


class StudentRepository:
    """Seluruh SQL untuk tabel ``students``.

    ``list`` dan ``get`` menyertakan ``class_name`` lewat JOIN agar lapisan
    API tidak perlu query tambahan.
    """

    _SELECT = (
        "SELECT s.*, c.class_name AS class_name"
        " FROM students s JOIN classes c ON c.id = s.class_id"
    )

    def __init__(self, connection: sqlite3.Connection) -> None:
        self.connection = connection

    def list(
        self,
        class_id: int | None = None,
        search: str | None = None,
        include_inactive: bool = False,
    ) -> list[dict[str, Any]]:
        query = self._SELECT
        conditions: list[str] = []
        params: list[Any] = []

        if not include_inactive:
            conditions.append("s.is_active = 1")

        if class_id is not None:
            conditions.append("s.class_id = ?")
            params.append(class_id)

        if search:
            conditions.append("(LOWER(s.full_name) LIKE ? OR LOWER(COALESCE(s.nis, '')) LIKE ?)")
            pattern = f"%{search.lower()}%"
            params.extend([pattern, pattern])

        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        query += " ORDER BY s.id ASC"
        return [dict(row) for row in self.connection.execute(query, params)]

    def get(self, student_id: int) -> dict[str, Any] | None:
        row = self.connection.execute(
            self._SELECT + " WHERE s.id = ?", (student_id,)
        ).fetchone()
        return dict(row) if row else None

    def get_by_nis(self, nis: str) -> dict[str, Any] | None:
        row = self.connection.execute(
            self._SELECT + " WHERE s.nis = ?", (nis,)
        ).fetchone()
        return dict(row) if row else None

    def create(
        self,
        full_name: str,
        class_id: int,
        nis: str | None = None,
        gender: str | None = None,
        is_active: bool = True,
    ) -> dict[str, Any]:
        now = utcnow_iso()
        cursor = self.connection.execute(
            "INSERT INTO students"
            " (nis, full_name, gender, class_id, is_active, created_at, updated_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            (nis, full_name, gender, class_id, int(is_active), now, now),
        )
        self.connection.commit()
        created = self.get(cursor.lastrowid)
        assert created is not None
        return created

    def update(self, student_id: int, changes: dict[str, Any]) -> dict[str, Any] | None:
        assignments: list[str] = []
        params: list[Any] = []

        for column in ("nis", "full_name", "gender", "class_id", "is_active"):
            if column in changes:
                value = changes[column]
                if column == "is_active":
                    value = int(value)
                assignments.append(f"{column} = ?")
                params.append(value)

        if assignments:
            assignments.append("updated_at = ?")
            params.extend([utcnow_iso(), student_id])
            self.connection.execute(
                f"UPDATE students SET {', '.join(assignments)} WHERE id = ?", params
            )
            self.connection.commit()

        return self.get(student_id)

    def delete(self, student_id: int) -> None:
        self.connection.execute("DELETE FROM students WHERE id = ?", (student_id,))
        self.connection.commit()

    def count_attendance(self, student_id: int) -> int:
        return self.connection.execute(
            "SELECT COUNT(*) FROM attendance WHERE student_id = ?", (student_id,)
        ).fetchone()[0]

    def count(self, active_only: bool = False) -> int:
        query = "SELECT COUNT(*) FROM students"
        if active_only:
            query += " WHERE is_active = 1"
        return self.connection.execute(query).fetchone()[0]

    def list_by_class(self, class_id: int) -> list[dict[str, Any]]:
        return self.list(class_id=class_id)

    def list_unrecorded(self, attendance_date: str) -> list[dict[str, Any]]:
        """Siswa aktif yang belum punya absensi pada tanggal tersebut.

        Memakai ``NOT EXISTS`` agar tidak menghitung siswa yang sudah
        dinonaktifkan; daftar dan jumlahnya berasal dari satu query yang
        sama sehingga angka dashboard tidak bisa berbeda dari daftarnya.
        """
        return [
            dict(row)
            for row in self.connection.execute(
                self._SELECT
                + " WHERE s.is_active = 1 AND NOT EXISTS ("
                " SELECT 1 FROM attendance a"
                " WHERE a.student_id = s.id AND a.attendance_date = ?)"
                " ORDER BY c.class_name, s.full_name",
                (attendance_date,),
            )
        ]

    def attendance_summary(self, student_id: int) -> dict[str, int]:
        """Total absensi per status untuk satu siswa."""
        row = self.connection.execute(
            "SELECT"
            " SUM(CASE WHEN status = 'hadir' THEN 1 ELSE 0 END) AS hadir,"
            " SUM(CASE WHEN status = 'izin'  THEN 1 ELSE 0 END) AS izin,"
            " SUM(CASE WHEN status = 'sakit' THEN 1 ELSE 0 END) AS sakit,"
            " SUM(CASE WHEN status = 'alpa'  THEN 1 ELSE 0 END) AS alpa,"
            " COUNT(*) AS total"
            " FROM attendance WHERE student_id = ?",
            (student_id,),
        ).fetchone()

        return {key: row[key] or 0 for key in ("hadir", "izin", "sakit", "alpa", "total")}


def to_entity(row: dict[str, Any]) -> Student:
    """Mengubah baris hasil JOIN menjadi entity ``Student``."""
    return Student(
        id=row["id"],
        nis=row["nis"],
        full_name=row["full_name"],
        gender=row["gender"],
        class_id=row["class_id"],
        is_active=bool(row["is_active"]),
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )
