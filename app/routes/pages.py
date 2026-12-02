"""Halaman HTML untuk kelas dan siswa."""

from flask import Blueprint, render_template, request

from app.database import get_db
from app.errors import ApiError
from app.services.class_service import ClassService
from app.services.student_service import StudentService

bp = Blueprint("pages", __name__)


def _flag(name: str) -> bool:
    return request.args.get(name, "").strip().lower() in ("1", "true", "yes")


# ----------------------------------------------------------------------
# Kelas
# ----------------------------------------------------------------------


@bp.get("/classes")
def classes_list():
    connection = get_db()
    classes = ClassService(connection).list(
        search=request.args.get("q"),
        include_inactive=_flag("include_inactive"),
    )

    return render_template(
        "classes/list.html",
        page_title="Data Kelas",
        active="classes",
        classes=classes,
        search=request.args.get("q", ""),
        include_inactive=_flag("include_inactive"),
    )


@bp.get("/classes/<int:class_id>")
def classes_detail(class_id: int):
    try:
        context = ClassService(get_db()).roster(class_id)
    except ApiError as error:
        return render_template("error.html", page_title="Kelas", error=error), 404

    return render_template(
        "classes/detail.html",
        page_title=f"Kelas {context['class']['class_name']}",
        active="classes",
        **context,
    )


# ----------------------------------------------------------------------
# Siswa
# ----------------------------------------------------------------------


@bp.get("/students")
def students_list():
    connection = get_db()
    student_service = StudentService(connection)
    class_service = ClassService(connection)

    return render_template(
        "students/list.html",
        page_title="Data Siswa",
        active="students",
        students=student_service.list(
            class_id=request.args.get("class_id") or None,
            search=request.args.get("q"),
            include_inactive=_flag("include_inactive"),
        ),
        classes=class_service.list(include_inactive=True),
        search=request.args.get("q", ""),
        selected_class=request.args.get("class_id", ""),
        include_inactive=_flag("include_inactive"),
    )


@bp.get("/students/<int:student_id>")
def students_detail(student_id: int):
    try:
        context = StudentService(get_db()).detail(student_id)
    except ApiError as error:
        return render_template("error.html", page_title="Siswa", error=error), 404

    return render_template(
        "students/detail.html",
        page_title=context["student"]["full_name"],
        active="students",
        **context,
    )
