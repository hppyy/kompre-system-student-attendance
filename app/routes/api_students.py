"""REST API untuk data siswa."""

from flask import Blueprint, jsonify, request

from app.database import get_db
from app.errors import json_body
from app.services.student_service import StudentService

bp = Blueprint("api_students", __name__, url_prefix="/api/students")


def service() -> StudentService:
    return StudentService(get_db())


def _query_flag(name: str) -> bool:
    return request.args.get(name, "").strip().lower() in ("1", "true", "yes")


@bp.get("")
def list_students():
    return jsonify(
        service().list(
            class_id=request.args.get("class_id"),
            search=request.args.get("q"),
            include_inactive=_query_flag("include_inactive"),
        )
    )


@bp.post("")
def create_student():
    created = service().create(json_body())
    return jsonify(created), 201


@bp.get("/<int:student_id>")
def get_student(student_id: int):
    return jsonify(service().get(student_id))


@bp.put("/<int:student_id>")
def update_student(student_id: int):
    updated = service().update(
        student_id, json_body()
    )
    return jsonify(updated)


@bp.delete("/<int:student_id>")
def delete_student(student_id: int):
    return jsonify(service().delete(student_id))
