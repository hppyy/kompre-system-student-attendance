"""Perhitungan rekap, laporan periode, dan ringkasan dashboard."""

from __future__ import annotations

import calendar
import sqlite3
from datetime import date, timedelta
from typing import Any

from app.errors import (
    ApiError,
    as_int,
    as_iso_date,
    blank_to_none,
    validation_error,
)
from app.repositories.attendance import AttendanceRepository
from app.repositories.classes import ClassRepository
from app.repositories.students import StudentRepository

STATUSES: tuple[str, ...] = ("hadir", "izin", "sakit", "alpa")


def percentage(count: int, total: int) -> float:
    """Persentase dua desimal; total 0 menghasilkan 0.0 (bukan NaN)."""
    if total <= 0:
        return 0.0
    return round(100 * count / total, 2)


def with_percentages(totals: dict[str, int]) -> dict[str, float]:
    """Menghitung persentase tiap status dari sebuah dict total."""
    total = totals.get("total", 0)
    return {status: percentage(totals.get(status, 0), total) for status in STATUSES}


def _optional_id(value: Any, field: str, label: str) -> int | None:
    """Memvalidasi filter id opsional; nilai kosong menjadi ``None``."""
    value = blank_to_none(value)
    if value is None:
        return None
    return as_int(value, field=field, label=label)


class ReportService:
    """Validasi rentang tanggal dan penyusunan rekap/laporan."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        self.attendance = AttendanceRepository(connection)
        self.students = StudentRepository(connection)
        self.classes = ClassRepository(connection)

    # ------------------------------------------------------------------
    # Validasi rentang
    # ------------------------------------------------------------------

    def resolve_range(
        self,
        start_date: Any,
        end_date: Any,
        today: date | None = None,
    ) -> tuple[str, str]:
        """Memvalidasi pasangan tanggal dan mengembalikan rentang inklusif."""
        reference = today or date.today()
        start_date = blank_to_none(start_date)
        end_date = blank_to_none(end_date)

        if start_date is None or end_date is None:
            raise ApiError(
                "invalid_range",
                "start_date dan end_date wajib dikirim berpasangan.",
                http_status=400,
                fields={"start_date": "wajib diisi", "end_date": "wajib diisi"},
            )

        start = as_iso_date(
            start_date, field="start_date", label="Tanggal mulai", today=reference
        )
        end = as_iso_date(
            end_date, field="end_date", label="Tanggal selesai", today=reference
        )

        if start > end:
            raise ApiError(
                "invalid_range",
                "Tanggal mulai tidak boleh melebihi tanggal selesai.",
                http_status=400,
                fields={"start_date": "melebihi end_date"},
            )

        return start.isoformat(), end.isoformat()

    def resolve_period(
        self,
        period: Any,
        date_value: Any = None,
        start_date: Any = None,
        end_date: Any = None,
        today: date | None = None,
    ) -> tuple[str, str, str]:
        """Menerjemahkan preset periode menjadi rentang tanggal.

        ``weekly``: Senin–Minggu pada minggu yang memuat ``date``.
        ``monthly``: tanggal 1 sampai akhir bulan dari ``date``.
        ``custom``: memakai ``start_date``/``end_date`` apa adanya.
        """
        reference = today or date.today()
        name = (period or "custom")
        if isinstance(name, str):
            name = name.strip().lower()

        date_value = blank_to_none(date_value)

        if name == "weekly":
            anchor = (
                as_iso_date(date_value, field="date", label="Tanggal acuan")
                if date_value is not None
                else reference
            )
            start = anchor - timedelta(days=anchor.weekday())
            try:
                end = start + timedelta(days=6)
            except OverflowError:
                raise validation_error(
                    "date",
                    "Tanggal acuan terlalu dekat batas kalender untuk periode mingguan.",
                ) from None
            return "weekly", start.isoformat(), end.isoformat()

        if name == "monthly":
            anchor = (
                as_iso_date(date_value, field="date", label="Tanggal acuan")
                if date_value is not None
                else reference
            )
            start = anchor.replace(day=1)
            end = anchor.replace(
                day=calendar.monthrange(anchor.year, anchor.month)[1]
            )
            return "monthly", start.isoformat(), end.isoformat()

        if name == "custom":
            start, end = self.resolve_range(start_date, end_date, today=reference)
            return "custom", start, end

        raise validation_error("period", "Periode harus weekly, monthly, atau custom.")

    # ------------------------------------------------------------------
    # Rekap
    # ------------------------------------------------------------------

    def recap(
        self,
        start_date: Any,
        end_date: Any,
        class_id: int | None = None,
        student_id: int | None = None,
        today: date | None = None,
    ) -> dict[str, Any]:
        start, end = self.resolve_range(start_date, end_date, today=today)
        class_id = _optional_id(class_id, "class_id", "Kelas")
        student_id = _optional_id(student_id, "student_id", "Siswa")

        totals = self.attendance.status_totals(start, end, class_id, student_id)

        by_student = []
        for row in self.attendance.totals_by_student(
            start, end, class_id, student_id
        ):
            by_student.append(
                {
                    "student_id": row["student_id"],
                    "nis": row["nis"],
                    "full_name": row["full_name"],
                    "class_id": row["class_id"],
                    "class_name": row["class_name"],
                    "hadir": row["hadir"],
                    "izin": row["izin"],
                    "sakit": row["sakit"],
                    "alpa": row["alpa"],
                    "total": row["total"],
                    "percentage": with_percentages(row),
                }
            )

        return {
            "start_date": start,
            "end_date": end,
            "class_id": class_id,
            "student_id": student_id,
            "total": totals["total"],
            "by_status": {status: totals[status] for status in STATUSES},
            "percentage": with_percentages(totals),
            "by_student": by_student,
        }

    # ------------------------------------------------------------------
    # Laporan periode
    # ------------------------------------------------------------------

    def report(
        self,
        period: Any = "custom",
        date_value: Any = None,
        start_date: Any = None,
        end_date: Any = None,
        class_id: int | None = None,
        today: date | None = None,
    ) -> dict[str, Any]:
        name, start, end = self.resolve_period(
            period, date_value, start_date, end_date, today=today
        )
        class_id = _optional_id(class_id, "class_id", "Kelas")

        totals = self.attendance.status_totals(start, end, class_id)

        by_class = []
        for row in self.attendance.totals_by_class(start, end, class_id):
            by_class.append(
                {
                    "class_id": row["class_id"],
                    "class_name": row["class_name"],
                    "totals": {
                        **{status: row[status] for status in STATUSES},
                        "recorded": row["total"],
                    },
                    "percentage": with_percentages(row),
                }
            )

        return {
            "period": name,
            "start_date": start,
            "end_date": end,
            "class_id": class_id,
            "totals": {
                **{status: totals[status] for status in STATUSES},
                "recorded": totals["total"],
            },
            "percentage": with_percentages(totals),
            "by_class": by_class,
            "by_status": {status: totals[status] for status in STATUSES},
        }

    # ------------------------------------------------------------------
    # Dashboard
    # ------------------------------------------------------------------

    def dashboard(
        self,
        date_value: Any = None,
        start_date: Any = None,
        end_date: Any = None,
        today: date | None = None,
    ) -> dict[str, Any]:
        reference = today or date.today()
        date_value = blank_to_none(date_value)
        start_date = blank_to_none(start_date)
        end_date = blank_to_none(end_date)

        if date_value is not None and (start_date is not None or end_date is not None):
            raise validation_error(
                "date",
                "Gunakan date saja atau start_date/end_date, jangan keduanya.",
            )

        if start_date is not None or end_date is not None:
            start, end = self.resolve_range(start_date, end_date, today=reference)
            selected_date = None
        else:
            parsed = (
                as_iso_date(date_value, field="date", label="Tanggal")
                if date_value is not None
                else reference
            )
            start = end = selected_date = parsed.isoformat()

        totals = self.attendance.status_totals(start, end)
        students_total = self.students.count()
        students_active = self.students.count(active_only=True)

        recorded = totals["total"]
        # Untuk rentang tanggal, "belum tercatat" tidak punya satu acuan hari.
        unrecorded_students = (
            self.students.list_unrecorded(selected_date) if selected_date else []
        )
        unrecorded = len(unrecorded_students) if selected_date else None

        return {
            "date": selected_date,
            "start_date": start,
            "end_date": end,
            "classes": {
                "total": self.classes.count(),
                "active": self.classes.count(active_only=True),
            },
            "students": {"total": students_total, "active": students_active},
            "attendance": {
                **{status: totals[status] for status in STATUSES},
                "recorded": recorded,
                "unrecorded": unrecorded,
            },
            "unrecorded_students": unrecorded_students,
            "percentage": with_percentages(totals),
        }
