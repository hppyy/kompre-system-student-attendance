"""Domain entity untuk kelas, siswa, dan absensi.

Class di sini hanya merepresentasikan data. Tidak ada query SQL maupun
aturan bisnis di dalamnya.
"""

from dataclasses import dataclass
from sqlite3 import Row

#: Status absensi yang diizinkan. Harus sama dengan CHECK pada schema.sql.
ATTENDANCE_STATUSES: tuple[str, ...] = ("hadir", "izin", "sakit", "alpa")

#: Nilai gender yang diizinkan. Harus sama dengan CHECK pada schema.sql.
GENDERS: tuple[str, ...] = ("L", "P")


@dataclass(frozen=True)
class SchoolClass:
    """Kelas/rombel sekolah, misalnya VII-A."""

    id: int
    class_name: str
    is_active: bool
    created_at: str
    updated_at: str

    @classmethod
    def from_row(cls, row: Row) -> "SchoolClass":
        return cls(
            id=row["id"],
            class_name=row["class_name"],
            is_active=bool(row["is_active"]),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )


@dataclass(frozen=True)
class Student:
    """Siswa sekolah yang terdaftar pada satu kelas."""

    id: int
    nis: str | None
    full_name: str
    gender: str | None
    class_id: int
    is_active: bool
    created_at: str
    updated_at: str

    @classmethod
    def from_row(cls, row: Row) -> "Student":
        return cls(
            id=row["id"],
            nis=row["nis"],
            full_name=row["full_name"],
            gender=row["gender"],
            class_id=row["class_id"],
            is_active=bool(row["is_active"]),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )


@dataclass(frozen=True)
class Attendance:
    """Satu record absensi siswa pada satu tanggal.

    ``class_id`` adalah snapshot kelas saat absensi dicatat, sehingga
    riwayat tetap benar walaupun siswa kemudian pindah kelas.
    """

    id: int
    student_id: int
    class_id: int
    attendance_date: str
    status: str
    notes: str | None
    created_at: str
    updated_at: str

    @classmethod
    def from_row(cls, row: Row) -> "Attendance":
        return cls(
            id=row["id"],
            student_id=row["student_id"],
            class_id=row["class_id"],
            attendance_date=row["attendance_date"],
            status=row["status"],
            notes=row["notes"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )
