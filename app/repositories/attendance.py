"""Akses data tabel ``attendance`` termasuk query agregat."""

from __future__ import annotations

import sqlite3
from typing import Any

from app.database import utcnow_iso
from app.models import Attendance

#: Potongan SQL yang memetakan satu baris status ke nilai 0/1.
_STATUS_COLUMNS = ", ".join(
    f"SUM(CASE WHEN status = '{status}' THEN 1 ELSE 0 END) AS {status}"
    for status in ("hadir", "izin", "sakit", "alpa")
)


class AttendanceRepository:
    """Seluruh SQL untuk tabel ``attendance``."""

    _SELECT = (
        "SELECT a.*, s.full_name AS student_name, s.nis AS nis,"
        " c.class_name AS class_name"
        " FROM attendance a"
        " JOIN students s ON s.id = a.student_id"
        " JOIN classes c ON c.id = a.class_id"
    )

    def __init__(self, connection: sqlite3.Connection) -> None:
        self.connection = connection

    # ------------------------------------------------------------------
    # Baca
    # ------------------------------------------------------------------

    def get(self, attendance_id: int) -> dict[str, Any] | None:
        row = self.connection.execute(
            self._SELECT + " WHERE a.id = ?", (attendance_id,)
        ).fetchone()
        return dict(row) if row else None

    def get_by_student_and_date(
        self, student_id: int, attendance_date: str
    ) -> dict[str, Any] | None:
        row = self.connection.execute(
            self._SELECT + " WHERE a.student_id = ? AND a.attendance_date = ?",
            (student_id, attendance_date),
        ).fetchone()
        return dict(row) if row else None

    def list(
        self,
        date: str | None = None,
        class_id: int | None = None,
        student_id: int | None = None,
        status: str | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> list[dict[str, Any]]:
        query = self._SELECT
        conditions: list[str] = []
        params: list[Any] = []

        if date is not None:
            conditions.append("a.attendance_date = ?")
            params.append(date)

        if start_date is not None:
            conditions.append("a.attendance_date >= ?")
            params.append(start_date)

        if end_date is not None:
            conditions.append("a.attendance_date <= ?")
            params.append(end_date)

        if class_id is not None:
            conditions.append("a.class_id = ?")
            params.append(class_id)

        if student_id is not None:
            conditions.append("a.student_id = ?")
            params.append(student_id)

        if status is not None:
            conditions.append("a.status = ?")
            params.append(status)

        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        query += " ORDER BY a.attendance_date ASC, a.id ASC"
        return [dict(row) for row in self.connection.execute(query, params)]

    # ------------------------------------------------------------------
    # Tulis
    # ------------------------------------------------------------------

    def create(
        self,
        student_id: int,
        class_id: int,
        attendance_date: str,
        status: str,
        notes: str | None = None,
    ) -> dict[str, Any]:
        now = utcnow_iso()
        cursor = self.connection.execute(
            "INSERT INTO attendance"
            " (student_id, class_id, attendance_date, status, notes, created_at, updated_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            (student_id, class_id, attendance_date, status, notes, now, now),
        )
        self.connection.commit()
        created = self.get(cursor.lastrowid)
        assert created is not None
        return created

    def create_many(self, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Menyimpan banyak absensi dalam SATU transaksi (all-or-nothing).

        Bila satu baris gagal, seluruh batch di-rollback sehingga roster
        tidak pernah tersimpan setengah.
        """
        if not rows:
            return []

        now = utcnow_iso()
        created_ids: list[int] = []

        with self.connection:
            for row in rows:
                cursor = self.connection.execute(
                    "INSERT INTO attendance"
                    " (student_id, class_id, attendance_date, status, notes,"
                    " created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (
                        row["student_id"],
                        row["class_id"],
                        row["attendance_date"],
                        row["status"],
                        row.get("notes"),
                        now,
                        now,
                    ),
                )
                created_ids.append(cursor.lastrowid)

        return [self.get(attendance_id) for attendance_id in created_ids]  # type: ignore[misc]

    def upsert_many(self, rows: list[dict[str, Any]]) -> dict[str, Any]:
        """Menyimpan roster sebagai upsert dalam SATU transaksi.

        Record yang sudah ada untuk (student_id, attendance_date) diperbarui
        di tempat sehingga id dan created_at tidak berubah; record baru
        di-insert. Semua baris sukses atau semua di-rollback.
        """
        if not rows:
            return {"created": 0, "updated": 0, "records": []}

        now = utcnow_iso()
        created = 0
        updated = 0
        ids: list[int] = []

        with self.connection:
            for row in rows:
                existing = self.connection.execute(
                    "SELECT id FROM attendance"
                    " WHERE student_id = ? AND attendance_date = ?",
                    (row["student_id"], row["attendance_date"]),
                ).fetchone()

                if existing is not None:
                    self.connection.execute(
                        "UPDATE attendance SET class_id = ?, status = ?, notes = ?,"
                        " updated_at = ? WHERE id = ?",
                        (
                            row["class_id"],
                            row["status"],
                            row.get("notes"),
                            now,
                            existing["id"],
                        ),
                    )
                    ids.append(existing["id"])
                    updated += 1
                else:
                    cursor = self.connection.execute(
                        "INSERT INTO attendance"
                        " (student_id, class_id, attendance_date, status, notes,"
                        " created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                        (
                            row["student_id"],
                            row["class_id"],
                            row["attendance_date"],
                            row["status"],
                            row.get("notes"),
                            now,
                            now,
                        ),
                    )
                    ids.append(cursor.lastrowid)
                    created += 1

        return {
            "created": created,
            "updated": updated,
            "records": [self.get(attendance_id) for attendance_id in ids],
        }

    def update(self, attendance_id: int, changes: dict[str, Any]) -> dict[str, Any] | None:
        assignments: list[str] = []
        params: list[Any] = []

        for column in ("student_id", "class_id", "attendance_date", "status", "notes"):
            if column in changes:
                assignments.append(f"{column} = ?")
                params.append(changes[column])

        if assignments:
            assignments.append("updated_at = ?")
            params.extend([utcnow_iso(), attendance_id])
            self.connection.execute(
                f"UPDATE attendance SET {', '.join(assignments)} WHERE id = ?", params
            )
            self.connection.commit()

        return self.get(attendance_id)

    def delete(self, attendance_id: int) -> None:
        """Hanya dipakai internal; API sengaja tidak mengekspos hapus absensi."""
        self.connection.execute(
            "DELETE FROM attendance WHERE id = ?", (attendance_id,)
        )
        self.connection.commit()

    # ------------------------------------------------------------------
    # Agregat
    # ------------------------------------------------------------------

    def status_totals(
        self,
        start_date: str,
        end_date: str,
        class_id: int | None = None,
        student_id: int | None = None,
    ) -> dict[str, int]:
        """Total per status pada rentang tanggal inklusif."""
        query = (
            f"SELECT {_STATUS_COLUMNS}, COUNT(*) AS total FROM attendance"
            " WHERE attendance_date BETWEEN ? AND ?"
        )
        params: list[Any] = [start_date, end_date]

        if class_id is not None:
            query += " AND class_id = ?"
            params.append(class_id)

        if student_id is not None:
            query += " AND student_id = ?"
            params.append(student_id)

        row = self.connection.execute(query, params).fetchone()
        return {key: row[key] or 0 for key in ("hadir", "izin", "sakit", "alpa", "total")}

    def totals_by_student(
        self,
        start_date: str,
        end_date: str,
        class_id: int | None = None,
        student_id: int | None = None,
    ) -> list[dict[str, Any]]:
        """Total per siswa pada rentang tanggal inklusif."""
        query = (
            "SELECT s.id AS student_id, s.nis AS nis, s.full_name AS full_name,"
            " a.class_id AS class_id, c.class_name AS class_name,"
            f" {_STATUS_COLUMNS}, COUNT(*) AS total"
            " FROM attendance a"
            " JOIN students s ON s.id = a.student_id"
            " JOIN classes c ON c.id = a.class_id"
            " WHERE a.attendance_date BETWEEN ? AND ?"
        )
        params: list[Any] = [start_date, end_date]

        if class_id is not None:
            query += " AND a.class_id = ?"
            params.append(class_id)

        if student_id is not None:
            query += " AND a.student_id = ?"
            params.append(student_id)

        query += " GROUP BY s.id, a.class_id ORDER BY s.id ASC"

        return [
            {
                "student_id": row["student_id"],
                "nis": row["nis"],
                "full_name": row["full_name"],
                "class_id": row["class_id"],
                "class_name": row["class_name"],
                "hadir": row["hadir"] or 0,
                "izin": row["izin"] or 0,
                "sakit": row["sakit"] or 0,
                "alpa": row["alpa"] or 0,
                "total": row["total"] or 0,
            }
            for row in self.connection.execute(query, params)
        ]

    def totals_by_class(
        self,
        start_date: str,
        end_date: str,
        class_id: int | None = None,
    ) -> list[dict[str, Any]]:
        """Total per kelas pada rentang tanggal inklusif."""
        query = (
            "SELECT c.id AS class_id, c.class_name AS class_name,"
            f" {_STATUS_COLUMNS}, COUNT(*) AS total"
            " FROM attendance a"
            " JOIN classes c ON c.id = a.class_id"
            " WHERE a.attendance_date BETWEEN ? AND ?"
        )
        params: list[Any] = [start_date, end_date]

        if class_id is not None:
            query += " AND a.class_id = ?"
            params.append(class_id)

        query += " GROUP BY c.id ORDER BY c.id ASC"

        return [
            {
                "class_id": row["class_id"],
                "class_name": row["class_name"],
                "hadir": row["hadir"] or 0,
                "izin": row["izin"] or 0,
                "sakit": row["sakit"] or 0,
                "alpa": row["alpa"] or 0,
                "total": row["total"] or 0,
            }
            for row in self.connection.execute(query, params)
        ]

    def count_on_date(self, attendance_date: str) -> int:
        return self.connection.execute(
            "SELECT COUNT(*) FROM attendance WHERE attendance_date = ?",
            (attendance_date,),
        ).fetchone()[0]


def to_entity(row: dict[str, Any]) -> Attendance:
    """Mengubah baris hasil JOIN menjadi entity ``Attendance``."""
    return Attendance(
        id=row["id"],
        student_id=row["student_id"],
        class_id=row["class_id"],
        attendance_date=row["attendance_date"],
        status=row["status"],
        notes=row["notes"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )
