"""Halaman HTML untuk dashboard, kelas, siswa, absensi, rekap, dan laporan."""

from datetime import date

from flask import Blueprint, render_template, request

from app.database import get_db
from app.errors import ApiError
from app.services.attendance_service import AttendanceService
from app.services.class_service import ClassService
from app.services.report_service import ReportService
from app.services.student_service import StudentService

bp = Blueprint("pages", __name__)


def _flag(name: str) -> bool:
    return request.args.get(name, "").strip().lower() in ("1", "true", "yes")


# ----------------------------------------------------------------------
# Dashboard
# ----------------------------------------------------------------------


@bp.get("/")
def dashboard():
    service = ReportService(get_db())
    form_error = None

    try:
        summary = service.dashboard(
            date_value=request.args.get("date"),
            start_date=request.args.get("start_date"),
            end_date=request.args.get("end_date"),
        )
    except ApiError as error:
        summary = service.dashboard()
        form_error = error.message

    return render_template(
        "dashboard.html",
        page_title="Dashboard",
        active="dashboard",
        summary=summary,
        form_error=form_error,
        filter_date=request.args.get("date") or "",
        filter_start=request.args.get("start_date") or "",
        filter_end=request.args.get("end_date") or "",
    )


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

# ----------------------------------------------------------------------
# Absensi
# ----------------------------------------------------------------------


@bp.get("/attendance")
def attendance_entry():
    """Roster absensi satu kelas untuk satu tanggal."""
    connection = get_db()
    class_service = ClassService(connection)
    attendance_service = AttendanceService(connection)

    classes = class_service.list()
    selected_class = request.args.get("class_id") or ""
    selected_date = request.args.get("date") or ""

    roster = []
    context = {
        "classes": classes,
        "selected_class": selected_class,
        "selected_date": selected_date,
        "roster": roster,
    }

    if selected_class and selected_date:
        try:
            roster = attendance_service.roster_context(
                selected_class, selected_date
            )
            context["roster"] = roster
        except ApiError as error:
            context["form_error"] = error.message

    return render_template(
        "attendance/entry.html",
        page_title="Input Absensi",
        active="attendance",
        **context,
    )


@bp.get("/attendance/history")
def attendance_history():
    """Riwayat absensi dengan filter."""
    connection = get_db()
    class_service = ClassService(connection)
    student_service = StudentService(connection)
    attendance_service = AttendanceService(connection)

    filters = {
        "class_id": request.args.get("class_id") or None,
        "student_id": request.args.get("student_id") or None,
        "status": request.args.get("status") or None,
        "start_date": request.args.get("start_date") or None,
        "end_date": request.args.get("end_date") or None,
    }

    records = []
    form_error = None

    if any(filters.values()):
        try:
            records = attendance_service.list_records(**filters)
        except ApiError as error:
            form_error = error.message

    return render_template(
        "attendance/history.html",
        page_title="Riwayat Absensi",
        active="attendance",
        records=records,
        classes=class_service.list(include_inactive=True),
        students=student_service.list(include_inactive=True),
        filters=filters,
        form_error=form_error,
    )


# ----------------------------------------------------------------------
# Rekap dan laporan
# ----------------------------------------------------------------------


def _month_start(today: date) -> str:
    return today.replace(day=1).isoformat()


@bp.get("/recap")
def recap():
    """Rekap per siswa dan per status untuk rentang tanggal."""
    connection = get_db()
    report_service = ReportService(connection)
    today = date.today()

    default_start = _month_start(today)
    default_end = today.isoformat()
    start = request.args.get("start_date") or default_start
    end = request.args.get("end_date") or default_end

    form_error = None
    try:
        summary = report_service.recap(
            start, end, request.args.get("class_id"), request.args.get("student_id")
        )
    except ApiError as error:
        form_error = error.message
        summary = report_service.recap(default_start, default_end)

    return render_template(
        "recap.html",
        page_title="Rekap Absensi",
        active="recap",
        summary=summary,
        form_error=form_error,
        classes=ClassService(connection).list(include_inactive=True),
        students=StudentService(connection).list(include_inactive=True),
        filters={
            "start_date": start,
            "end_date": end,
            "class_id": request.args.get("class_id") or "",
            "student_id": request.args.get("student_id") or "",
        },
    )


@bp.get("/report")
def report():
    """Laporan periode mingguan/bulanan/custom, siap dicetak."""
    connection = get_db()
    report_service = ReportService(connection)
    today = date.today()

    period = request.args.get("period") or "monthly"
    date_value = request.args.get("date") or today.isoformat()
    start = request.args.get("start_date") or None
    end = request.args.get("end_date") or None

    form_error = None
    try:
        summary = report_service.report(
            period, date_value, start, end, request.args.get("class_id")
        )
    except ApiError as error:
        form_error = error.message
        summary = report_service.report("monthly", today.isoformat())

    return render_template(
        "report.html",
        page_title="Laporan Periode",
        active="report",
        summary=summary,
        form_error=form_error,
        classes=ClassService(connection).list(include_inactive=True),
        filters={
            "period": period,
            "date": date_value,
            "start_date": start or "",
            "end_date": end or "",
            "class_id": request.args.get("class_id") or "",
        },
    )
