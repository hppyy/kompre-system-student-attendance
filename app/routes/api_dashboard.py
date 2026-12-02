"""REST API untuk ringkasan dashboard."""

from flask import Blueprint, jsonify, request

from app.database import get_db
from app.services.report_service import ReportService

bp = Blueprint("api_dashboard", __name__, url_prefix="/api/dashboard")


@bp.get("")
def dashboard():
    return jsonify(
        ReportService(get_db()).dashboard(
            date_value=request.args.get("date"),
            start_date=request.args.get("start_date"),
            end_date=request.args.get("end_date"),
        )
    )