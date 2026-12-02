"""REST API untuk kelas/rombel."""

from flask import Blueprint, jsonify, request

from app.database import get_db
from app.errors import json_body, query_flag
from app.services.class_service import ClassService

bp = Blueprint("api_classes", __name__, url_prefix="/api/classes")


def service() -> ClassService:
    return ClassService(get_db())


@bp.get("")
def list_classes():
    return jsonify(
        service().list(
            search=request.args.get("q"),
            include_inactive=query_flag("include_inactive"),
        )
    )


@bp.post("")
def create_class():
    created = service().create(json_body())
    return jsonify(created), 201


@bp.get("/<int:class_id>")
def get_class(class_id: int):
    return jsonify(service().get(class_id))


@bp.put("/<int:class_id>")
def update_class(class_id: int):
    updated = service().update(class_id, json_body())
    return jsonify(updated)


@bp.delete("/<int:class_id>")
def delete_class(class_id: int):
    return jsonify(service().delete(class_id))
