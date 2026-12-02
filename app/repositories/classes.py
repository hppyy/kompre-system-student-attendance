"""Akses data tabel ``classes``."""

from __future__ import annotations

import sqlite3
from typing import Any

from app.database import utcnow_iso
from app.models import SchoolClass


class ClassRepository:
    """Seluruh SQL untuk tabel ``classes``."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        self.connection = connection

    def list(
        self, search: str | None = None, include_inactive: bool = False
    ) -> list[SchoolClass]:
        query = "SELECT * FROM classes"
        conditions: list[str] = []
        params: list[Any] = []

        if not include_inactive:
            conditions.append("is_active = 1")

        if search:
            conditions.append("LOWER(class_name) LIKE ?")
            params.append(f"%{search.lower()}%")

        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        query += " ORDER BY id ASC"
        return [SchoolClass.from_row(row) for row in self.connection.execute(query, params)]

    def get(self, class_id: int) -> SchoolClass | None:
        row = self.connection.execute(
            "SELECT * FROM classes WHERE id = ?", (class_id,)
        ).fetchone()
        return SchoolClass.from_row(row) if row else None

    def get_by_name(self, class_name: str) -> SchoolClass | None:
        row = self.connection.execute(
            "SELECT * FROM classes WHERE class_name = ?", (class_name,)
        ).fetchone()
        return SchoolClass.from_row(row) if row else None

    def create(self, class_name: str, is_active: bool = True) -> SchoolClass:
        now = utcnow_iso()
        cursor = self.connection.execute(
            "INSERT INTO classes (class_name, is_active, created_at, updated_at)"
            " VALUES (?, ?, ?, ?)",
            (class_name, int(is_active), now, now),
        )
        self.connection.commit()
        created = self.get(cursor.lastrowid)
        assert created is not None
        return created

    def update(
        self, class_id: int, class_name: str | None, is_active: bool | None
    ) -> SchoolClass | None:
        assignments: list[str] = []
        params: list[Any] = []

        if class_name is not None:
            assignments.append("class_name = ?")
            params.append(class_name)

        if is_active is not None:
            assignments.append("is_active = ?")
            params.append(int(is_active))

        if assignments:
            assignments.append("updated_at = ?")
            params.extend([utcnow_iso(), class_id])
            self.connection.execute(
                f"UPDATE classes SET {', '.join(assignments)} WHERE id = ?", params
            )
            self.connection.commit()

        return self.get(class_id)

    def delete(self, class_id: int) -> None:
        self.connection.execute("DELETE FROM classes WHERE id = ?", (class_id,))
        self.connection.commit()

    def count_students(self, class_id: int, active_only: bool = False) -> int:
        """Jumlah siswa pada kelas.

        ``active_only=True`` dipakai kebijakan hapus kelas: siswa yang sudah
        nonaktif tidak lagi menghalangi kelas untuk dihapus, tetapi baris
        absensinya tetap dilindungi foreign key.
        """
        query = "SELECT COUNT(*) FROM students WHERE class_id = ?"
        if active_only:
            query += " AND is_active = 1"
        return self.connection.execute(query, (class_id,)).fetchone()[0]

    def count_attendance(self, class_id: int) -> int:
        return self.connection.execute(
            "SELECT COUNT(*) FROM attendance WHERE class_id = ?", (class_id,)
        ).fetchone()[0]

    def count(self, active_only: bool = False) -> int:
        query = "SELECT COUNT(*) FROM classes"
        if active_only:
            query += " WHERE is_active = 1"
        return self.connection.execute(query).fetchone()[0]

    def list_with_counts(
        self, search: str | None = None, include_inactive: bool = False
    ) -> list[dict[str, Any]]:
        """Daftar kelas beserta jumlah siswa aktif, dalam satu query."""
        query = (
            "SELECT c.*,"
            " (SELECT COUNT(*) FROM students s"
            "  WHERE s.class_id = c.id AND s.is_active = 1) AS student_count"
            " FROM classes c"
        )
        conditions: list[str] = []
        params: list[Any] = []

        if not include_inactive:
            conditions.append("c.is_active = 1")

        if search:
            conditions.append("LOWER(c.class_name) LIKE ?")
            params.append(f"%{search.lower()}%")

        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        query += " ORDER BY c.id ASC"

        return [
            {**dict(row), "is_active": bool(row["is_active"])}
            for row in self.connection.execute(query, params)
        ]
