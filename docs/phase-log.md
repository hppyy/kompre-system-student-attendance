# Phase Log — Catatan Pelaksanaan Phase 1–13

Dokumen ini adalah jejak pelaksanaan yang bisa diverifikasi, bukan narasi. Setiap phase mencatat: apa yang dibangun, file yang berubah, perintah verifikasi, hasil test nyata, dan deviasi dari rencana.

**Cara membaca angka test di sini:** setiap angka diperoleh dengan menjalankan suite pada commit tersebut, bukan dari ingatan:

```bash
git checkout <commit>
python -m pytest -o addopts="" -q
```

`-o addopts=""` dipakai karena `pytest.ini` sudah berisi `addopts = -q`; menambahkan `-q` lagi menjadi `-qq` dan menghilangkan baris `N passed`.

---

## Ringkasan

| Phase | Commit | Test setelah phase | Status |
|---|---|---|---|
| 1 — Analysis and Planning | `9eafe0d` | 0 (belum ada kode) | Selesai, disetujui owner |
| 2 — Project Setup | `b33fcc0` | **2 passed** | Selesai |
| 3 — Database and Domain Models | `a918ee2` | **37 passed** | Selesai |
| 4 — Repositories and Core Services | `6d315b9` | **172 passed** | Selesai |
| 5 — Class and Student Management | `d360092` | **281 passed** | Selesai |
| 6 — Attendance Recording | `394b308` | **329 passed** | Selesai |
| — Dokumentasi D13–D17 + test D14 | `847adaa` | **330 passed** | Selesai |
| 7 — Dashboard and Frontend Integration | `670df4f` | **363 passed** | Selesai |
| 8 — Recap and Period Reports | `51e482e` | **417 passed** | Selesai |
| 9 — REST API Completion | `e27c716` | **430 passed** | Selesai |
| 10 — Error Handling and Security Basics | `b7fe74b` | **454 passed** | Selesai |
| 11 — Automated Testing and QA | `316f65f` | **454 passed** (QA live 168/168) | Selesai |
| 12 — Docker | `9ef9b73` | **454 passed** (build + smoke container) | Selesai |
| 13 — Git, Documentation, and Presentation | *lihat `git log`* | **454 passed** (dokumentasi + audit Git) | Selesai |

---

## Phase 1 — Analysis and Planning

**Keluaran:** tiga dokumen perencanaan, tanpa kode aplikasi.

- `docs/phase-1-design.md` — requirement, 12 keputusan desain (D1–D12), use case, arsitektur, class design, ERD/DDL, aturan bisnis, page map, limitasi.
- `docs/api-specification.md` — kontrak 18 endpoint, error envelope, tabel validasi.
- `docs/test-plan.md` — rencana 74 test dalam 11 file, fixture, lima defect paling mungkin lolos.

**Keputusan yang diminta owner sebelum lanjut:** NIS/NISN, tahun ajaran, sesi ganda per hari, riwayat kenaikan kelas. Hasilnya D1–D5. Owner juga meminta `gender` ditambahkan (D8).

**Verifikasi:** tidak ada test yang bisa dijalankan — memang belum ada kode. Dinyatakan begitu, bukan diklaim lulus.

---

## Phase 2 — Project Setup

**Dibangun:** app factory, `Config`/`TestConfig`, route `/health`, `run.py`, `pytest.ini`, `requirements.txt`, `.env.example`, `.gitignore`.

**File:** `app/__init__.py`, `app/config.py`, `app/routes/health.py`, `run.py`, `pytest.ini`, `requirements.txt`, `tests/conftest.py`, `tests/test_health.py`.

**Verifikasi:** `python -m pytest -o addopts="" -q` → **2 passed**.

**Deviasi:** `TestConfig.DATABASE` memakai `:memory:` sebagai default; `conftest.py` menimpanya dengan file di `tmp_path` agar setiap test benar-benar terisolasi.

---

## Phase 3 — Database and Domain Models

**Dibangun:** DDL `app/schema.sql`, koneksi SQLite dengan `PRAGMA foreign_keys=ON` per koneksi, perintah CLI `init-db`, dataclass entity.

**File:** `app/database.py`, `app/schema.sql`, `app/models/entities.py`, `tests/test_database.py`, `tests/test_entities.py`, `tests/test_schema.py`, `tests/conftest.py` (fixture builder).

**Verifikasi:** **37 passed**.

**Invariant yang dikunci di sini:**
- FK benar-benar aktif per koneksi (diuji lewat `raw_connection`, bukan lewat aplikasi).
- `UNIQUE(student_id, attendance_date)` menolak duplikat di level database, bukan hanya di service.
- `CHECK(status IN ('hadir','izin','sakit','alpa'))` menolak status lain di level database.
- `nis` unik parsial: banyak `NULL` diizinkan, nilai non-`NULL` unik.

---

## Phase 4 — Repositories and Core Services

**Dibangun:** tiga repository, `AttendanceService`, `ReportService`, modul error (`ApiError`, validator, JSON handler).

**File:** `app/errors.py`, `app/repositories/{classes,students,attendance}.py`, `app/services/{attendance_service,report_service}.py`, `tests/test_errors.py`, `tests/test_error_handlers.py`, `tests/test_attendance_service.py`, `tests/test_report_service.py`, `tests/test_repositories.py`.

**Verifikasi:** **172 passed**.

**Bug nyata yang tertangkap:** `AttendanceRepository.update()` tidak menyertakan `changes["student_id"]`, sehingga mengubah siswa pada sebuah record absensi diam-diam diabaikan. Ditemukan oleh test update, diperbaiki saat itu juga.

**Deviasi:** `.opencode/agents/` dikeluarkan dari tracking pada phase ini (permintaan owner) dan masuk `.gitignore`.

---

## Phase 5 — Class and Student Management

**Dibangun:** `ClassService`, `StudentService`, blueprint `/api/classes` dan `/api/students`, empat halaman Jinja, CSS, JS.

**File:** `app/services/{class_service,student_service}.py`, `app/routes/{api_classes,api_students,pages}.py`, `app/templates/classes/*`, `app/templates/students/*`, `app/templates/base.html`, `app/static/{css/app.css,js/app.js}`, `tests/test_class_service.py`, `tests/test_student_service.py`, `tests/test_api_classes.py`, `tests/test_api_students.py`, `tests/test_pages.py`.

**Verifikasi:** **281 passed**.

**Keputusan yang lahir di phase ini:**
- D14 — `class_not_empty` hanya menghitung siswa aktif. Alasan: kelas yang hanya berisi siswa nonaktif tidak akan pernah bisa dihapus (FK RESTRICT) maupun dinonaktifkan kalau mereka ikut dihitung.
- D15 — body non-JSON → 415, bukan 400.

---

## Phase 6 — Attendance Recording

**Dibangun:** roster absensi harian (4 status + catatan), riwayat terfilter, endpoint absensi.

**File:**
- `app/repositories/attendance.py` — `upsert_many()`
- `app/services/attendance_service.py` — `save_roster()` jadi upsert, `get()`, `list_records()`
- `app/routes/api_attendance.py` — list, create, bulk, detail, PUT (tanpa DELETE)
- `app/routes/pages.py` — `/attendance`, `/attendance/history`
- `app/templates/attendance/{entry,history}.html`, `app/templates/base.html`, `app/static/{css,js}`
- `tests/test_attendance_upsert.py` (16), `tests/test_api_attendance.py` (20), `tests/test_pages_attendance.py` (12)

**Verifikasi:** **329 passed** (30,83 s) pada commit `394b308`; **330 passed** setelah test D14 ditambahkan.

**Smoke server sungguhan** (port 5078, file database nyata, bukan test client):

```
bulk create:              201  created=2  updated=0
bulk again:               201  created=0  updated=2
same id kept:             True
total records:            2
duplicate single:         409
bad status:               400
future date:              400
update in place:          sakit
DELETE /api/attendance/1: 405
filter status=sakit:      1
/attendance, /attendance/history: 200
roster shows student:     True | badge "tersimpan": True
```

Tidak ada `Traceback` di log server.

**Bug nyata yang tertangkap:** `list_records()` memanggil `.isoformat()` pada hasil `_attendance_date()` yang sudah berupa string — `AttributeError` setiap kali filter `date` dipakai. Ditemukan `test_list_records_filters_by_date`, diperbaiki.

**Bug di test saya sendiri:** satu assertion memeriksa pola whitespace HTML. Diganti dengan pemeriksaan atribut `checked` pada radio yang benar — memperbaiki test, bukan melonggarkan assertion.

**Deviasi:** D13 — bulk menjadi upsert. Rancangan Phase 4 hanya insert, sehingga menyimpan ulang tanggal yang sama selalu 409 dan guru tidak bisa mengoreksi roster. `AGENTS.md` §4 mewajibkan edit memperbarui record yang sama.

**Celah bukti yang ditemukan saat menulis dokumen ini:** D14 menyatakan kelas yang hanya berisi siswa nonaktif akan `deactivated`, tetapi test yang ada hanya menutup kasus "nonaktif **dan** punya histori absensi". Cabang `has_inactive_students` belum pernah dieksekusi. Test `test_delete_class_with_only_inactive_students_is_deactivated` ditambahkan; tanpa itu klaim D14 di dokumen akan tidak berdasar.

---

## Phase 7 — Dashboard and Frontend Integration

**Dibangun:** dashboard `/` dengan pemilih tanggal/rentang, kartu jumlah kelas & siswa, ringkasan 4 status + persentase, dan daftar siswa belum tercatat yang tertaut langsung ke form absensi. Endpoint `GET /api/dashboard`. Navigasi dan CSS responsif dirapikan.

**File:**
- `app/repositories/students.py` — `list_unrecorded(attendance_date)`
- `app/services/report_service.py` — `dashboard()` mengembalikan `unrecorded_students`, menolak `date` + rentang bersamaan
- `app/routes/api_dashboard.py` — blueprint baru
- `app/routes/pages.py` — route `/`
- `app/templates/dashboard.html`, `app/templates/base.html`
- `app/static/css/app.css` — `.stat-grid`, `.stat`, `.field`, media query
- `app/__init__.py` — registrasi blueprint
- `tests/test_api_dashboard.py` (16), `tests/test_pages_dashboard.py` (14), `tests/test_repositories.py` (+3)

**Verifikasi:** **363 passed** (36,59 s). Rincian kenaikan: 330 → +16 API dashboard → +14 halaman → +3 repository.

**Smoke server sungguhan** (port 5079, database temporer):

```
dashboard: 200 | date 2026-12-02
  classes    {'active': 1, 'total': 1}
  students   {'active': 2, 'total': 2}
  recorded 1 | unrecorded 1
  statuses   hadir 1, izin 0, sakit 0, alpa 0
  percentages hadir 100.0
  unrecorded list ['Budi']
  count matches list True
  JSON serializable (Row->dict) True
range dashboard: 200 | date None | unrecorded None | list empty True
invalid date 400 | reversed range 400 | date+range 400 | half range 400
page /: 200 | stat cards True | 4 statuses True | unrecorded section True
  lists Budi True | links to entry form True
page / range: 200 | unrecorded section hidden True | note shown True
page / invalid range: 200 | error shown True
page / invalid date: 200 | error shown True | falls back to today True
after filling all: unrecorded 0 | alpa 1 | recorded 2
page / all recorded: message True
```

Tidak ada `Traceback` di log server.

**Bug nyata yang tertangkap:** `list_unrecorded()` mengembalikan `sqlite3.Row`, bukan `dict`. Delapan test API gagal dengan `TypeError: Object of type Row is not JSON serializable`. Diperbaiki di repository, mengikuti konvensi `dict(row)` yang sudah dipakai method lain.

**Kesalahan pada test saya sendiri (bukan kode):**
- Siswa "nonaktif" di fixture ternyata **hard-delete** karena belum punya histori, sehingga jumlah siswa salah. Fixture diperbaiki dengan memberi absensi kemarin lebih dulu.
- Tanggal eksplisit diasumsikan kosong padahal berisi absensi kemarin. Diganti tanggal yang benar-benar kosong, plus test terpisah untuk tanggal historis.
- Urutan `VII-A` sebelum `VIII-B` diasumsikan salah; kenyataannya `-` (45) < `I` (73).
- Assertion `status_code in (200, 400)` dibuang dan diganti aturan sesungguhnya: `date` + rentang → 400.

**Deviasi:** D18 (dashboard dikerjakan di Phase 7, bukan Phase 9), D19 (tanggal masa depan boleh dibaca, tidak boleh ditulis), D20 (`unrecorded` dihitung dari daftar, bukan pengurangan). Lihat `docs/implementation-notes.md`.

---

## Phase 8 — Recap and Period Reports

**Dibangun:** halaman `/recap` (filter rentang tanggal, kelas, siswa) dan `/report` (periode mingguan/bulanan/kustom, filter kelas, tombol cetak). Dua endpoint baru: `GET /api/attendance/recap` dan `GET /api/attendance/report`. Aturan `@media print` menyembunyikan navigasi, form, dan pesan flash saat dicetak.

**File:**
- `app/services/report_service.py` — `_blank_to_none()`, `_optional_id()`; filter `class_id`/`student_id` divalidasi lewat `as_int()`; nilai query kosong dinormalisasi di `resolve_range()`/`resolve_period()`
- `app/routes/api_attendance.py` — endpoint `recap` dan `report`
- `app/routes/pages.py` — route `/recap` dan `/report` dengan fallback aman saat input tidak valid
- `app/templates/recap.html`, `app/templates/report.html`, `app/templates/base.html` (nav Rekap & Laporan)
- `app/static/js/app.js` — handler tombol `print-report`
- `app/static/css/app.css` — `.report-head`, `@media print`
- `tests/test_api_recap_report.py` (28), `tests/test_pages_recap_report.py` (19), `tests/test_report_service.py` (+7)

**Verifikasi:** **417 passed** (48,02 s). Rincian kenaikan: 363 → +28 API → +19 halaman → +7 service.

**Smoke server sungguhan** (port 5080, database temporer):

```
recap: 200 | total: 4 | by_status: {'alpa': 1, 'hadir': 1, 'izin': 1, 'sakit': 1}
  percentage: {'alpa': 25.0, 'hadir': 25.0, 'izin': 25.0, 'sakit': 25.0}
  statuses sum to total: True
  by_student: [('Ayu', 2), ('Budi', 1), ('Citra', 1)]
recap single day (inclusive): 200 | total: 2
recap filter class: 200 | total: 3
recap missing end: 400 | reversed: 400 | bad class id: 400 | blank class id: 200
report weekly: 200 | 2026-11-02 -> 2026-11-08 | recorded: 3
report monthly: 200 | 2026-11-01 -> 2026-11-30 | recorded: 4
report custom: 200 | recorded: 3
  by_class: [('VII-A', 3), ('VII-B', 1)]
report leap feb: 200 | 2028-02-01 -> 2028-02-29
report empty period: 200 | recorded: 0 | by_class: []
report unknown period: 400 | custom no dates: 400 | bad class id: 400
page /recap: 200 | has totals: True | has student: True
page /report: 200 | monthly label: True | print button: True | no-print form: True | per class: True
page /report custom no dates: 200 | error shown: True | fallback monthly: True
print stylesheet: 200 | @media print: True | hides toolbar: True
print handler: 200 | window.print: True
nav recap/report: 200 True
```

Tidak ada `Traceback` di log server.

**Dua bug nyata yang tertangkap sebelum UI ditulis:**
- Filter `class_id`/`student_id` dari query string diteruskan mentah ke SQL. `?class_id=abc` menghasilkan daftar kosong dengan status 200, bukan 400. Ditambahkan `_optional_id()` berbasis `as_int()`.
- `?date=` (string kosong) lolos pemeriksaan `is not None`, lalu gagal sebagai "harus berformat". Padahal form HTML mengirim field kosong sebagai `""`. Ditambahkan `_blank_to_none()` sehingga kosong = tidak diisi.

**Kesalahan pada test saya sendiri:** assertion filter kelas memeriksa seluruh HTML, sehingga nama siswa di dropdown filter ikut terhitung dan test gagal. Diperbaiki dengan memeriksa hanya bagian tabel hasil (`split("Rekap per siswa")[1]`), bukan melonggarkan assertion.

**Perbaikan nama test:** `test_dashboard_rejects_future_reference` → `test_dashboard_rejects_invalid_date_format`. Nama lama menyesatkan: yang diuji adalah format tanggal, dan sejak D19 tanggal masa depan memang boleh dibaca.

**Deviasi:** D21 (nilai query kosong = tidak difilter), D22 (filter id divalidasi sebagai integer positif). Lihat `docs/implementation-notes.md`.

---

## Phase 9 — REST API Completion

**Sifat phase ini:** audit, bukan penambahan fitur. Kedelapan belas endpoint `/api` sudah ada sejak Phase 5–8; yang diperiksa adalah kesesuaian route, method, bentuk JSON, status code, filter, dan envelope error terhadap `docs/api-specification.md`.

**Cara audit:** memetakan `app.url_map` (18 endpoint `/api`, 8 halaman, `/health`) dan membandingkannya dengan daftar endpoint di spesifikasi, lalu menulis test kontrak yang **gagal** untuk setiap selisih sebelum memperbaiki kode. Tidak ada endpoint yang hilang; yang ditemukan adalah perilaku yang tidak sesuai kontrak.

**Celah nyata yang ditemukan dan ditutup:**

1. **Pesan error HTTP berbahasa Inggris.** `errors._handle_http_error()` memakai `error.description` bawaan Werkzeug (`"The requested URL was not found on the server..."`), padahal §1 menyatakan `message` berbahasa Indonesia. Sekarang 400/404/405/413/415 dipetakan ke pesan Indonesia lewat `_HTTP_MESSAGES`.
2. **Filter kosong ditolak.** `GET /api/attendance?date=` → 400 "wajib diisi", `?class_id=` → 400, dan `?date=&start_date=...` memicu konflik "date + rentang" palsu. Hal yang sama terjadi pada `GET /api/students?class_id=` dan `GET /api/dashboard?date=`. `blank_to_none()` dipindahkan dari `report_service` ke `errors.py` dan dipakai semua endpoint baca.
3. **Parser `include_inactive` terduplikasi tiga kali** (`api_classes`, `api_students`, `pages`). Diganti satu `errors.query_flag()`; nilainya tetap lenient (selain true/1/yes → false) dan sekarang terdokumentasi.
4. **Urutan riwayat menyimpang dari §2.** Spec mengklaim semua list `id ASC`; `AttendanceRepository.list()` memakai `attendance_date ASC, id ASC`. Perilaku kronologis dipertahankan dan kontrak diperbaiki (D23), bukan sebaliknya.
5. **§8 bertentangan dengan D20.** Spec masih menulis `unrecorded = students.active − recorded`; kode memakai `len(unrecorded_students)`. Spec disamakan dengan implementasi.
6. **Field dashboard yang belum terdokumentasi.** `start_date`, `end_date`, `unrecorded_students`, dan perilaku mode rentang (`date` null, `unrecorded` null) sekarang tercantum. §3 juga diperbaiki: `class_not_empty` hanya menghitung siswa **aktif** (D14).

**File:**
- `app/errors.py` — `blank_to_none()`, `query_flag()`, `_HTTP_MESSAGES`
- `app/services/report_service.py` — memakai `blank_to_none()` bersama; normalisasi `dashboard()`
- `app/services/attendance_service.py` — normalisasi enam filter `list_records()`
- `app/services/student_service.py` — normalisasi filter `class_id`
- `app/routes/api_classes.py`, `app/routes/api_students.py`, `app/routes/pages.py` — memakai `query_flag()`
- `docs/api-specification.md`, `docs/implementation-notes.md` (D21 diperluas, D23 baru), `docs/test-plan.md`
- `tests/test_api_contract.py` (11), `tests/test_error_handlers.py` (+2)

**Verifikasi:** **430 passed** (48,45 s). Rincian kenaikan: 417 → +11 kontrak API → +2 pesan error.

**Smoke server sungguhan** (port 5081, database temporer):

```
blank filters: 200 | rows: 2 | order: ['2026-11-02', '2026-11-03']
blank date + range: 200 | rows: 2
blank student filter: 200 | rows: 1
dashboard blank date: 200 | date: 2026-12-02
dashboard blank date + range: 200 | date: None | unrecorded: None | list: []
delete attendance: 405 | code: method_not_allowed | message: Method tidak didukung untuk alamat ini.
patch class: 405 | code: method_not_allowed
unknown route: 404 | code: not_found | message: Alamat yang diminta tidak ditemukan.
broken JSON: 400 | code: validation_error
PUT empty body: 200 | class_name: VII-A
path id 0: 400 | code: validation_error
path id abc: 404 | code: not_found
oversized body: 413 | code: payload_too_large
report still works: 200 | recorded: 2
recap still works: 200 | total: 2
page /classes: 200 | includes class: True
```

Tidak ada `Traceback` di log server.

**Batas yang disengaja:** endpoint `DELETE /api/attendance/<id>` tetap tidak ada (405, bukan 404 karena rule `/<int:attendance_id>` cocok untuk method lain); verifikasi error 500 dengan `TESTING=False` dikerjakan di Phase 10. Id path `0` menghasilkan 400, bukan 404 — didokumentasikan dan diuji.

**Deviasi:** D23 (riwayat absensi terurut kronologis, kontrak §2 diperbaiki).

---

## Phase 10 — Error Handling and Security Basics

**Sifat phase ini:** verifikasi dan penutupan celah, bukan fitur baru. Setiap klaim keamanan diuji, bukan diasumsikan.

**Area yang diperiksa:**

| Area | Cara diperiksa | Hasil |
|---|---|---|
| Handler 500 | App dengan `TESTING=False` + route yang melempar `RuntimeError("detail internal: /etc/passwd")` | JSON generik `internal_error`, tanpa detail/traceback; jalur halaman tetap HTML; exception tercatat di log |
| SQL injection | payload `' OR '1'='1` pada `q`, `class_id`, `status`, `date`; nama kelas `x'); DROP TABLE classes; --` | filter tidak terlewati; payload status/tanggal/id ditolak **400**; nama disimpan literal dan tabel tetap utuh |
| Mass assignment | `id`, `is_active`, `created_at` dikirim di body create/update | diabaikan; record id tidak berubah |
| XSS | nama siswa `<script>alert("x")</script>` dirender di `/students` | muncul sebagai `&lt;script&gt;`; tag tidak dieksekusi |
| Rahasia | `git grep` pada file tracked, riwayat penambahan file, `git check-ignore` | tidak ada `.env`/database/kunci di repo; `.env`, `instance/`, `.opencode/` ter-ignore; `.env.example` hanya placeholder |

**Satu cacat nyata:** `run.py` memanggil `app.run(debug=True)` sejak Phase 2. Siapa pun yang menjalankan `python run.py` menyalakan Werkzeug debugger — konsol interaktif yang bisa mengeksekusi kode. Debug sekarang mengikuti `Config.DEBUG = env_flag("FLASK_DEBUG")` (default mati) dan `run.py` memanggil `app.run()` (D24).

**Perbaikan dokumentasi:** README sebelumnya menyuruh menyalin `.env.example` menjadi `.env`, padahal `python-dotenv` tidak terpasang sehingga `.env` tidak dibaca otomatis. README dan `.env.example` sekarang menyatakan variabel harus di-set di shell; `FLASK_ENV` yang sudah usang diganti `FLASK_DEBUG`.

**File:**
- `app/config.py` — `env_flag()`, `Config.DEBUG`
- `run.py` — `app.run()` tanpa `debug=True`
- `.env.example` — `FLASK_DEBUG`, catatan python-dotenv
- `README.md` — bagian Keamanan, cara menjalankan, limitasi
- `docs/implementation-notes.md` — D24
- `tests/test_security.py` (10), `tests/test_config.py` (10), `tests/test_error_handlers.py` (+4)

**Verifikasi:** **454 passed** (54,16 s). Rincian kenaikan: 430 → +10 keamanan → +10 config → +4 handler 500.

**Smoke `python run.py`** (port 5000, database temporer, `FLASK_DEBUG=0`):

```
/health 200 application/json 47
/api/tidak-ada 404 application/json {"error":{"code":"not_found","message":"Alamat yang diminta tidak ditemukan."}}
/classes 200 text/html; charset=utf-8 1767

 * Debug mode: off
banner debugger: 0
```

Juga diverifikasi langsung: `Config.DEBUG` default `False`, dan `FLASK_DEBUG=1` → `True`.

**Batas yang disengaja:** tanpa autentikasi/otorisasi dan tanpa rate limiting (limitasi yang diterima sejak Phase 1); Flask development server bukan server produksi. Keduanya dinyatakan di README, bukan disembunyikan.

**Deviasi:** D24 (debugger mati secara default).

---

## Phase 11 — Automated Testing and QA

**Suite otomatis:** **454 passed** dalam **48,44 s** pada commit `d13c1d1` (24 file). Tidak ada test baru; Phase 11 memverifikasi perilaku yang sudah ada.

**QA black-box (terpisah dari pytest):** server Flask asli dijalankan pada port bebas dengan database temporer, lalu diuji lewat HTTP: **168 pemeriksaan, 168 lulus, 0 gagal**. Log server: 0 traceback, 0 respons HTTP 500. Laporan lengkap ada di `docs/qa-report-phase-11.md`.

Cakupan: kelas, siswa, absensi, bulk upsert, filter/urutan, dashboard, rekap, laporan, error 404/405/413/415, halaman HTML, escaping XSS, dan integritas DB (6 baris absensi, tanpa data yatim, unique index, FK).

**Temuan:**
1. **Dokumentasi** — absensi bertanggal masa depan tertulis `invalid_date` di `docs/api-specification.md` dan `docs/test-plan.md`, padahal implementasi mengembalikan `validation_error` dan dokumen yang sama menyatakan tidak ada kode `invalid_date`. Diperbaiki; tidak ada perubahan kode.
2. **Kesalahan harness, bukan aplikasi** — delapan assertion awal gagal karena aritmetika tanggal QA yang salah, satu assertion karena `/students` memang hanya menampilkan siswa aktif, dan satu crash karena parameter harness belum lengkap; harness dikoreksi. Aplikasi tidak diubah untuk memenuhi ekspektasi yang salah.

**Transparansi:** percobaan menugaskan subagent QA ditolak permission harness (`Permission denied: subagent`). QA dijalankan inline dengan harness terpisah; tidak ada klaim bahwa agent QA independen benar-benar berjalan.

**Batas:** tanpa browser driver (HTML diverifikasi lewat HTTP dan assertion teks), tanpa uji race paralel/load; Docker diuji pada Phase 12.

**File:** `docs/qa-report-phase-11.md` (baru), `docs/api-specification.md`, `docs/test-plan.md`, `docs/phase-log.md`, `README.md`.

**Deviasi:** tidak ada.

---

## Phase 12 — Docker

**File baru:** `Dockerfile`, `.dockerignore`.

**Desain image:**

- `python:3.12-slim`; dependency dari `requirements.txt`; hanya `app/` yang disalin.
- `CMD` menjalankan `flask --app app init-db` (idempoten) sebelum server.
- `DATABASE=/app/instance/attendance.db`; named volume dipasang di `/app/instance`.
- Berjalan sebagai non-root `appuser` (UID 10001).
- Healthcheck internal ke `/health`; `SECRET_KEY` dari environment, tidak di-bake.
- `.dockerignore` mengecualikan `.git`, `.env`, `instance/`, database, test, dokumen, dan `.opencode/`.
- Server di container: Flask development server (D25), bukan WSGI produksi.

**Suite penuh:** **454 passed** dalam **50,84 s** (dijalankan ulang sebelum commit Phase 12; file Docker tidak mengubah kode aplikasi).

**Build dan smoke (Docker 29.7.2, container Linux):**

- Build sukses; image `fd2836c8b173`, ukuran **49.172.253 byte**.
- `id` di container → `uid=10001(appuser)`; `/app` hanya berisi `app/`, `instance/`, `requirements.txt`.
- Container berstatus **healthy**; log: `Database diinisialisasi: /app/instance/attendance.db`, `Debug mode: off`, 0 traceback, 0 respons HTTP 500.
- Smoke HTTP dari host: `/health` 200; buat kelas/siswa/absensi 201; duplikat 409 `duplicate_attendance`; rekap total 1 `hadir` 1; dashboard `recorded` 1; `/classes` HTML 200; API 404 JSON.
- File DB: `appuser:appuser 644`, 45.056 byte.
- **Persistensi:** `docker restart` → data tetap; container dihapus lalu dijalankan container baru dengan volume yang sama → kelas `VII-A` dan 1 record tetap ada. Container/volume uji kemudian dibersihkan.

**Catatan lingkungan:** build pertama gagal sebelum menarik base image karena credential helper Docker Desktop lokal (`error getting credentials - exit status 2`). Build diulang dengan `DOCKER_CONFIG` temporer tanpa `credsStore`; ini masalah konfigurasi Docker lokal, bukan cacat proyek.

**Batas:** SQLite satu penulis (satu container per volume); tanpa HTTPS/auth; dev server bukan produksi. Semuanya dinyatakan di README.

**Deviasi:** D25 (container memakai Flask development server karena WSGI server tambahan tidak disetujui).

---

## Phase 13 — Git, Documentation, and Presentation

**Dokumen baru:**

- `docs/architecture.md` — arsitektur aktual: layer, komponen, alur request, transaksi, keamanan, runtime, limitasi.
- `docs/database.md` — DDL aktual, data dictionary, constraint, invariant, kebijakan hapus, backup/persistensi.
- `docs/PANDUAN-PRESENTASI.md` — naskah, demo langkah demi langkah, Q&A, bukti test, fallback, checklist.

**Dokumen diperbarui:** README (status, daftar dokumen, struktur proyek), `docs/test-plan.md` (status realisasi), `docs/phase-log.md`.

**Verifikasi:**

- Suite penuh dijalankan ulang: **454 passed** dalam **49,25 s** (24 file). Dokumen tidak mengubah kode aplikasi.
- Semua link Markdown lokal di `docs/` dan README diperiksa; tidak ada tautan rusak.
- Audit Git: **77 file terlacak sebelum 3 dokumen baru**; tidak ada `.env`, database, log, `__pycache__`, `.venv`, atau `.opencode/` yang terlacak. `git check-ignore` membuktikan `instance/attendance.db`, `.env`, `.opencode/agents/...`, dan `__pycache__` diabaikan.
- Pencarian string mirip secret pada file terlacak tidak menemukan password/token/API key; hanya placeholder di `.env.example` dan nilai development/test.
- Working tree di akhir Phase 12 bersih; pada Phase 13 hanya ada perubahan dokumentasi (tidak ada kode aplikasi yang diubah). Commit hash dicatat setelah push.

**Deviasi:** tidak ada. Dokumentasi mengikuti kode aktual, bukan menyesuaikan kode agar cocok dengan desain lama.

---

## Yang belum ada di akhir Phase 13

Disebutkan eksplisit agar tidak diklaim selesai:

| Belum ada | Dijadwalkan |
|---|---|
| Audit independen Phase 14 | Phase 14 |
| Perbaikan temuan audit (bila ada) | Phase 14 |

---

## Cara mereproduksi seluruh angka di dokumen ini

```bash
# jumlah test per phase
git checkout b33fcc0 && python -m pytest -o addopts="" -q   # 2 passed
git checkout a918ee2 && python -m pytest -o addopts="" -q   # 37 passed
git checkout 6d315b9 && python -m pytest -o addopts="" -q   # 172 passed
git checkout d360092 && python -m pytest -o addopts="" -q   # 281 passed
git checkout 394b308 && python -m pytest -o addopts="" -q   # 329 passed
git checkout 847adaa && python -m pytest -o addopts="" -q   # 330 passed
git checkout 670df4f && python -m pytest -o addopts="" -q   # 363 passed
git checkout 51e482e && python -m pytest -o addopts="" -q   # 417 passed
git checkout e27c716 && python -m pytest -o addopts="" -q   # 430 passed
git checkout b7fe74b && python -m pytest -o addopts="" -q   # 454 passed
git checkout 316f65f && python -m pytest -o addopts="" -q   # 454 passed
```

QA black-box Phase 11 memakai harness temporer dengan database terpisah; lihat `docs/qa-report-phase-11.md` untuk perintah dan batasnya.

Smoke Docker Phase 12 tidak mengubah angka test: image dibangun dengan `docker build -t student-attendance-system .`, lalu container dijalankan dengan named volume `attendance_data:/app/instance` seperti di README. Verifikasi persistensi memakai restart dan penggantian container; container/volume uji dihapus setelahnya.

Smoke server Phase 6 dan 7 memakai database terpisah (`DATABASE` diarahkan ke file temporer) sehingga database pengembang tidak tersentuh.

Phase 13 hanya menambah/memperbarui dokumentasi. Suite dijalankan ulang pada working tree: **454 passed** dalam **49,25 s**; tidak ada perubahan angka test.
