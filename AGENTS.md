# AGENTS.md — School Student Attendance Management System

## 1. Project identity
Build a small, modular, teachable web-based Student Attendance Management System for a school. The application manages school classes/rombel, student records, attendance entries, attendance history, recaps, and reports for a selected period.

**Important scope clarification:** This project is for **siswa sekolah**, not university students/mahasiswa. Use school terminology consistently. Do not introduce university concepts such as NIM, fakultas, program studi, KRS, or perkuliahan.

This is an academic learning project. The presenter should understand and be able to explain the implementation, data model, attendance rules, API, and test results. Never fabricate screenshots, test results, or authorship claims.

## 2. Approved technology
- Python 3.12
- Flask
- SQLite
- HTML, CSS, vanilla JavaScript
- REST API returning JSON
- pytest
- Git and GitHub
- Docker

Do not introduce frontend frameworks, ORMs, cloud services, external databases, or additional dependencies without approval.

## 3. Functional scope

### 3.1 Core features
1. Dashboard showing counts of classes, students, and attendance summaries for a selected date/period.
2. Class management: create, list, view, update, and delete school classes/rombel.
3. Student management: create, list, view, update, and delete student records.
4. Assign each student to a school class/rombel.
5. Record attendance for students on a selected date and class.
6. Support exactly four attendance statuses:
   - `hadir` — present
   - `izin` — excused
   - `sakit` — sick
   - `alpa` — absent
7. View attendance history with filters by date, class, and student.
8. Recap attendance by student, class, status, and date range.
9. Generate a simple report for a selected period (weekly/monthly/custom date range) on screen and optionally as a printable page.
10. REST API for classes, students, attendance records, recaps, and dashboard.
11. Server-side validation and clear error handling.

### 3.2 School-oriented data terminology
- `siswa`: school student.
- `kelas` or `rombel`: school class/group, for example VII-A, VIII-B, or X-1.
- `NIS`: optional school student identification number; confirm whether required during Phase 1.
- `NISN`: optional national student number; include only if required by assignment and avoid inventing values.
- `tahun_ajaran`: academic year label, such as 2026/2027; confirm whether the assignment needs it.
- `tanggal_absensi`: date of attendance.

Use `student_number`/`nis` only if approved. Do not assume NISN is always available.

### 3.3 Explicitly out of scope unless approved
- University students/mahasiswa, NIM, faculties, study programs, or courses.
- Student/parent login portals or multi-role authentication.
- Teacher accounts and wali kelas assignment if not required by the brief.
- Face recognition, GPS, QR scanning, biometric devices.
- WhatsApp/SMS/email notifications.
- Timetable automation, grading, tuition, report-card management.
- Multiple school branches or third-party integrations.

## 4. Business rules
- A student belongs to one active class/rombel in the baseline scope. If class promotion/history is required, design it explicitly in Phase 1 rather than silently extending the model.
- A class has a unique class name/label within the applicable academic year if academic-year support is approved.
- Attendance records must reference an existing student and a date.
- If attendance is recorded through a class roster, the student's current class must match the selected class.
- Allowed statuses are exactly `hadir`, `izin`, `sakit`, and `alpa`.
- Baseline uniqueness: one attendance record per student per date. If the assignment requires multiple sessions per day, Phase 1 must define a session entity and use uniqueness per student/session instead.
- Editing attendance updates the existing record; it must not create a duplicate.
- A student or class referenced by attendance history must not be hard-deleted in a way that destroys historical records. Prefer soft deactivation or restrict deletion; document the selected approach.
- Date-range reports must define inclusive start and end dates and use consistent date handling.
- All totals must be calculated from persisted attendance records, not hard-coded.
- Use ISO dates (`YYYY-MM-DD`) consistently.

## 5. Proposed database design
Confirm/refine during Phase 1 before implementation.

### `classes`
- `id INTEGER PRIMARY KEY`
- `class_name TEXT NOT NULL`
- `academic_year TEXT NULLABLE` (include only if approved)
- `created_at TEXT NOT NULL`
- `updated_at TEXT NOT NULL`
- Unique constraint on (`class_name`, `academic_year`) if academic-year support is used; otherwise unique `class_name`.

### `students`
- `id INTEGER PRIMARY KEY`
- `nis TEXT UNIQUE NULLABLE` (confirm whether required)
- `nisn TEXT UNIQUE NULLABLE` (only if required)
- `full_name TEXT NOT NULL`
- `gender TEXT NULLABLE` (include only if required; use controlled values if included)
- `class_id INTEGER NOT NULL REFERENCES classes(id) ON DELETE RESTRICT`
- `created_at TEXT NOT NULL`
- `updated_at TEXT NOT NULL`
- Optional `is_active INTEGER NOT NULL DEFAULT 1` to preserve history when a student leaves.

### `attendance`
- `id INTEGER PRIMARY KEY`
- `student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE RESTRICT`
- `class_id INTEGER NOT NULL REFERENCES classes(id) ON DELETE RESTRICT`
- `attendance_date TEXT NOT NULL`
- `status TEXT NOT NULL CHECK(status IN ('hadir','izin','sakit','alpa'))`
- `notes TEXT NULLABLE`
- `created_at TEXT NOT NULL`
- `updated_at TEXT NOT NULL`
- Unique (`student_id`, `attendance_date`) for the baseline one-record-per-day rule.
- Add indexes for attendance date, class, and student as justified.

Enable SQLite foreign keys on every connection. The `class_id` stored in attendance records preserves the class context at the time of attendance; Phase 1 must confirm whether this snapshot is desired.

## 6. Proposed OOP and architecture
Use a simple layered Flask structure:
- Presentation: Flask routes, templates, static CSS/JS.
- Application/business: services for attendance recording, editing, recap/report calculations.
- Persistence: database connection and repository/data-access functions.
- Domain: model classes/dataclasses for Student, SchoolClass, Attendance where useful.
- Database connection factory: creates configured SQLite connections and enables foreign keys.

Suggested components:
- `Student`, `SchoolClass`, `Attendance` domain models.
- `Database` or connection factory.
- `StudentRepository`, `ClassRepository`, `AttendanceRepository` (or a smaller equivalent).
- `AttendanceService` for validation, uniqueness, recording, and updating.
- `ReportService` for period-based recaps.
- Flask blueprints/routes for students, classes, attendance, dashboard, and API.

Avoid unnecessary abstraction. Phase 1 may simplify or adjust this design with documented reasons.

## 7. API specification baseline
Use `/api` prefix and JSON request/response bodies. Confirm final route names and schemas in Phase 1.

### Classes
- `GET /api/classes` — list/search classes.
- `POST /api/classes` — create class.
- `GET /api/classes/<id>` — get one class.
- `PUT /api/classes/<id>` — update class.
- `DELETE /api/classes/<id>` — deactivate/delete only when historical integrity permits.

### Students
- `GET /api/students` — list/search students; optional class filter.
- `POST /api/students` — create student.
- `GET /api/students/<id>` — get one student.
- `PUT /api/students/<id>` — update student.
- `DELETE /api/students/<id>` — deactivate/restrict deletion when attendance history exists.

### Attendance
- `GET /api/attendance` — list/filter by date, class, student, status, or date range.
- `POST /api/attendance` — create attendance record.
- `GET /api/attendance/<id>` — get one attendance record.
- `PUT /api/attendance/<id>` — update an existing record.
- `GET /api/attendance/recap` — recap by student/class/status for a date range.
- `GET /api/attendance/report` — period report.
- `GET /api/dashboard` — summary counts.

Suggested status codes: 200 success, 201 created, 400 invalid input, 404 missing resource, 409 duplicate/conflict, 500 unexpected server error. Do not expose stack traces.

## 8. Test strategy
Use pytest and a temporary test database. Tests should cover:
- Class CRUD and unique class validation.
- Student CRUD, required fields, class assignment, and optional NIS uniqueness.
- Only four allowed attendance statuses accepted.
- Attendance create/update and duplicate prevention.
- Reject attendance for unknown student/class or mismatched class.
- History filters by student, class, status, and date range.
- Inclusive period boundaries.
- Recap totals by status and percentages if percentages are included in approved design.
- Dashboard counts agree with persisted records.
- Historical data preservation/deactivation rules.
- API JSON shapes, status codes, and validation errors.
- SQLite foreign-key behavior.
Use deterministic dates and a temporary database; tests must not depend on a developer's real database.

## 9. Target repository structure
Adapt only with a clear reason and document the decision.

```text
student-attendance-system/
├── AGENTS.md
├── opencode.json
├── .opencode/
│   └── agents/
│       ├── developer.md
│       ├── qa.md
│       └── reviewer.md
├── app/
│   ├── __init__.py
│   ├── config.py
│   ├── database.py
│   ├── models/
│   ├── repositories/
│   ├── services/
│   ├── routes/
│   ├── templates/
│   └── static/
├── tests/
├── docs/
│   ├── phase-1-design.md
│   ├── api-specification.md
│   └── test-plan.md
├── requirements.txt
├── Dockerfile
├── .dockerignore
├── .gitignore
└── README.md
```

## 10. Agent roles
- Primary `build`: coordinates phases, reads this file, delegates focused tasks, integrates results, and gates phase transitions.
- `developer`: implements only assigned tasks and reports changed files, commands, tests, and limitations.
- `qa`: independently tests and reports reproducible findings; does not silently change implementation.
- `reviewer`: performs read-only review and reports prioritized findings.

Build must not claim a subagent was used unless it actually invoked that subagent. If a subagent is unavailable, state that transparently.

## 11. Mandatory workflow: Phase 1–14

### Phase 1 — Analysis and Planning (PLAN ONLY)
- Read this file and all agent configuration files.
- Confirm assignment brief, school-student scope, requirements, constraints, and acceptance criteria.
- Resolve whether NIS/NISN, academic year, multiple sessions per day, and student class-promotion history are required. Do not assume; document the simplest justified choice.
- Produce requirements, use cases, architecture, database ERD/schema, class design, API specification, UI page map, and test plan.
- Have Developer assess feasibility, QA assess edge cases/testability, and Reviewer review scope/design if available.
- Do not implement application code or modify runtime files.
- Save approved planning outputs in `docs/`.
- Stop and request owner approval before Phase 2.

### Phase 2 — Project Setup
Create Flask app skeleton, configuration, dependency file, environment example, `.gitignore`, app factory, and a minimal health route. Verify startup.

### Phase 3 — Database and Domain Models
Implement SQLite connection setup, foreign keys, schema, and domain models. Test constraints and relationships.

### Phase 4 — Repositories and Core Services
Implement data access and attendance/report services. Add unit tests for status validation, uniqueness, and recap calculations.

### Phase 5 — Class and Student Management
Implement CRUD routes/UI for school classes and students, class assignment, validation, search, and historical deletion/deactivation rules.

### Phase 6 — Attendance Recording
Implement daily attendance entry, editing, status selection, duplicate prevention, and attendance history.

### Phase 7 — Dashboard and Frontend Integration
Implement dashboard summaries, navigation, forms, tables, filters, feedback messages, and responsive styling.

### Phase 8 — Recap and Period Reports
Implement recap by student/class/status and date range. Verify inclusive date boundaries and totals.

### Phase 9 — REST API Completion
Complete documented endpoints, JSON schemas, status codes, filtering, and error handling.

### Phase 10 — Error Handling and Security Basics
Validate all input server-side, use parameterized SQL, preserve data integrity, and provide safe error responses. Confirm no secrets are committed.

### Phase 11 — Automated Testing and QA
Run full pytest suite. QA independently verifies workflows and reports findings. Developer fixes confirmed defects; rerun affected and full tests.

### Phase 12 — Docker
Add Dockerfile and `.dockerignore`. Verify build and container startup when Docker is available. Document SQLite persistence.

### Phase 13 — Git, Documentation, and Presentation
Review Git readiness; do not push/publish without explicit authorization. Complete README, architecture/database/API/test/Docker documentation, and presenter notes based on actual implementation and observed test results.

### Phase 14 — Final Audit and Handover
Reviewer performs read-only audit. Resolve Critical/High findings and document accepted limitations. Run final tests and startup smoke test. Provide file inventory, commands, test results, known limitations, and presentation checklist.

## 12. Phase gates and reporting
- Never skip phases or implement everything in one step.
- At each milestone report completed work, changed files, verification commands/results, unresolved issues, and next phase.
- Do not start the next phase until the owner approves, unless explicitly authorized.
- If tests cannot run because a dependency/tool is unavailable, report the limitation rather than claiming success.

## 13. Academic integrity
The project is intended as a learning artifact. Documentation and script notes must reflect actual implementation. Do not fabricate screenshots, test results, or claims about who performed the work. The presenter should understand the system.

## 14. Definition of done
The project is done only when approved requirements are implemented, attendance uniqueness/status rules are verified, reports match stored records, tests are reported honestly, API/UI/docs align, Docker is verified or its limitation documented, and reviewer findings are resolved or explicitly accepted.
