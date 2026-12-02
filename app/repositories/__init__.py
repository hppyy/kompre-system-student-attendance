"""Repository akses data."""

from app.repositories.attendance import AttendanceRepository
from app.repositories.classes import ClassRepository
from app.repositories.students import StudentRepository

__all__ = ["AttendanceRepository", "ClassRepository", "StudentRepository"]
