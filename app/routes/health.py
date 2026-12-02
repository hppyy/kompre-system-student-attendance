"""Health check untuk memastikan aplikasi hidup."""

from flask import Blueprint, jsonify

bp = Blueprint("health", __name__)


@bp.get("/health")
def health():
    """Mengembalikan status aplikasi dalam bentuk JSON."""
    return jsonify({"status": "ok", "service": "student-attendance"})
