"""REST API untuk pencatatan absensi."""

from flask import Blueprint, jsonify, request

from app.database import get_db
from app.errors import json_body
from app.services.attendance_service import AttendanceService
from app.services.report_service import ReportService

bp = Blueprint("api_attendance", __name__, url_prefix="/api/attendance")


def service() -> AttendanceService:
    return AttendanceService(get_db())


@bp.get("")
def list_attendance():
    return jsonify(
        service().list_records(
            date=request.args.get("date"),
            class_id=request.args.get("class_id"),
            student_id=request.args.get("student_id"),
            status=request.args.get("status"),
            start_date=request.args.get("start_date"),
            end_date=request.args.get("end_date"),
        )
    )


@bp.post("")
def create_attendance():
    return jsonify(service().create(json_body())), 201


@bp.post("/bulk")
def save_roster():
    return jsonify(service().save_roster(json_body())), 201


@bp.get("/recap")
def recap():
    return jsonify(
        ReportService(get_db()).recap(
            start_date=request.args.get("start_date"),
            end_date=request.args.get("end_date"),
            class_id=request.args.get("class_id"),
            student_id=request.args.get("student_id"),
        )
    )


@bp.get("/report")
def report():
    return jsonify(
        ReportService(get_db()).report(
            period=request.args.get("period", "custom"),
            date_value=request.args.get("date"),
            start_date=request.args.get("start_date"),
            end_date=request.args.get("end_date"),
            class_id=request.args.get("class_id"),
        )
    )


@bp.get("/<int:attendance_id>")
def get_attendance(attendance_id: int):
    return jsonify(service().get(attendance_id))


@bp.put("/<int:attendance_id>")
def update_attendance(attendance_id: int):
    return jsonify(service().update(attendance_id, json_body()))
