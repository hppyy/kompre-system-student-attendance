# Arsitektur - School Student Attendance Management System

Status: **Phase 13**. Dokumen ini menjelaskan **kode yang benar-benar ada** di repository, bukan hanya desain awal. Bila ada perbedaan dengan `docs/phase-1-design.md`, rujukan yang berlaku adalah kode dan `docs/implementation-notes.md`.

Cakupan: **siswa sekolah** (kelas seperti VII-A, VIII-B, X-1). Tidak ada NIM, fakultas, program studi, atau KRS.

---

## 1. Tujuan sistem

Aplikasi web kecil untuk satu operator sekolah:

- mengelola kelas/rombel dan data siswa;
- mencatat absensi harian satu kelas;
- melihat riwayat dan mengoreksi record absensi;
- menghitung rekap per siswa/kelas/status;
- membuat laporan mingguan, bulanan, atau rentang kustom;
- menampilkan ringkasan dashboard;
- menyediakan REST API JSON untuk operasi yang sama.

Sistem **bukan** portal siswa/orang tua, bukan aplikasi multi-sekolah, dan tidak memiliki login.

---

## 2. Stack dan batasan

| Bagian | Teknologi |
|---|---|
| Bahasa | Python 3.12 |
| Web framework | Flask 3.1.3 |
| Database | SQLite (file, `sqlite3` dari standard library) |
| Tampilan | Jinja2, HTML, CSS, vanilla JavaScript (`fetch`) |
| API | REST JSON |
| Test | pytest 8.4.2 |
| Deployment | Docker (`python:3.12-slim`, non-root) |

Tidak ada ORM, framework frontend, database eksternal, atau dependency di luar `requirements.txt`.

---

## 3. Gambaran sistem

```text
                         Browser
        ┌────────────────────┴────────────────────┐
        │                                         │
  Halaman HTML (Jinja)                    JavaScript `fetch()`
  GET /, /classes, /students,             POST/PUT/DELETE /api/...
  /attendance, /recap, /report
        │                                         │
        ▼                                         ▼
  pages blueprint                        api_* blueprint
  (app/routes/pages.py)                  (api_classes, api_students,
                                          api_attendance, api_dashboard)
        │                                         │
        └────────────────────┬────────────────────┘
                             ▼
                        Services
        ClassService  StudentService  AttendanceService  ReportService
        (validasi + aturan bisnis, tanpa SQL mentah)
                             │
                             ▼
                      Repositories
        ClassRepository  StudentRepository  AttendanceRepository
        (seluruh SQL, parameter `?`)
                             │
                             ▼
                    SQLite `instance/attendance.db`
```

Komponen lintas lapisan:

- `app/__init__.py` - app factory, registrasi blueprint, error handler, teardown.
- `app/config.py` - `Config` untuk lokal dan `TestConfig` untuk pytest.
- `app/database.py` - koneksi per app context, `PRAGMA foreign_keys = ON`, `init_db()`, timestamp UTC.
- `app/schema.sql` - DDL tabel dan index.
- `app/errors.py` - `ApiError`, helper validasi bentuk input, dan handler JSON.
- `app/models/entities.py` - entity dataclass.
- `tests/` - suite pytest dengan database temporer.

Diagram dependensi arah impor:

```text
routes  →  services  →  repositories  →  sqlite3
   │           │              │
   └───────────┴──────────────┴──→ models / errors / database
```

Aturan yang dijaga:

1. **SQL hanya di repositories.** Service dan route tidak menulis query.
2. **Aturan bisnis di services.** Status, duplikat, kecocokan kelas, snapshot, rentang tanggal, persentase.
3. **Route tipis.** Parse request, panggil service, kembalikan JSON atau render template.
4. **Model hanya data.** Dataclass tidak punya query maupun validasi.
5. **Satu koneksi per app context/request**, ditutup di `teardown_appcontext`.
6. **Foreign key aktif di setiap koneksi**, bukan hanya saat startup.

Helper di `errors.py` menangani **bentuk** input (tipe, panjang, format tanggal, status/gender). Keputusan yang membutuhkan database (keunikan, relasi, keaktifan, duplikat) tetap di service. Pembagian ini menghindari validasi yang sama ditulis dua kali.

---

## 4. Komponen dan tanggung jawab

| File / modul | Tanggung jawab utama |
|---|---|
| `app/__init__.py` | `create_app(config_object=Config)`: memuat config, memasang database dan error handler, mendaftarkan blueprint. |
| `app/config.py` | `SECRET_KEY`, `DEBUG` dari `FLASK_DEBUG`, `DATABASE`, `MAX_CONTENT_LENGTH`; `TestConfig` untuk test. |
| `app/database.py` | `get_db()` (Row factory + FK pragma), `close_db()`, `init_db()`, `utcnow_iso()`, perintah CLI `init-db`. |
| `app/errors.py` | `ApiError`, `json_body()`, `as_text/as_int/as_bool/as_iso_date/as_status/as_gender/as_notes`, handler `ApiError`, HTTP exception, dan 500. |
| `app/models/entities.py` | `SchoolClass`, `Student`, `Attendance` sebagai `@dataclass(frozen=True)` dengan `from_row()`. |
| `app/repositories/classes.py` | SQL tabel `classes`: list, get, get_by_name, create, update, delete, hitungan siswa/absensi. |
| `app/repositories/students.py` | SQL tabel `students`: list dengan join kelas, CRUD, lookup NIS, siswa per kelas, siswa belum tercatat, ringkasan absensi. |
| `app/repositories/attendance.py` | SQL tabel `attendance`: filter riwayat, create, create_many, upsert_many, update, delete internal, agregat status/per siswa/per kelas. |
| `app/services/class_service.py` | Validasi nama kelas, keunikan, status aktif, aturan hapus/deaktivasi, roster halaman detail. |
| `app/services/student_service.py` | Validasi nama/NIS/gender, keunikan NIS, kelas aktif, pindah kelas, aturan hapus/deaktivasi, ringkasan siswa. |
| `app/services/attendance_service.py` | Validasi siswa/kelas aktif, kecocokan kelas, tanggal, status, duplikat; create/update; upsert roster atomik. |
| `app/services/report_service.py` | Validasi rentang inklusif, preset `weekly`/`monthly`/`custom`, rekap, laporan, dashboard, persentase. |
| `app/routes/pages.py` | Halaman HTML: dashboard, kelas, siswa, absensi, riwayat, rekap, laporan. |
| `app/routes/api_*.py` | Endpoint JSON; masing-masing membuat service dengan `get_db()`. |
| `app/templates/` + `app/static/` | Layout, form, tabel, CSS responsif/cetak, JavaScript untuk memanggil API. |

### 4.1 Class design aktual

```text
SchoolClass / Student / Attendance     dataclass beku, hanya data
        ▲
        │ from_row() memetakan sqlite3.Row
Repositories                           akses SQL
        ▲
        │ dipanggil oleh
Services                               aturan bisnis + validasi
        ▲
        │ dipanggil oleh
Routes                                 HTTP/HTML/JSON
```

`AttendanceService` meng-compose tiga repository (`AttendanceRepository`, `StudentRepository`, `ClassRepository`). `StudentService` meng-compose `StudentRepository` dan `ClassService` untuk memastikan kelas tujuan ada dan aktif. `ReportService` meng-compose tiga repository untuk agregat dan daftar siswa belum tercatat.

**Tidak ada inheritance/abstract base class.** Entity tidak mewarisi apa pun; service dan repository adalah class konkret dengan komposisi. Untuk domain sekecil ini, hierarki inheritance tidak menambah kemampuan dan hanya akan menyembunyikan alur yang sekarang eksplisit. OOP tetap terlihat dari enkapsulasi state/connection, pemisahan tanggung jawab, dan objek entity yang immutable.

---

## 5. Alur request

### 5.1 Render halaman

Contoh `GET /classes`:

1. `pages.classes_list` di `app/routes/pages.py` membaca query `q` dan `include_inactive`.
2. Route membuat `ClassService(get_db())`.
3. Service memvalidasi/menormalkan input dan memanggil `ClassRepository.list()`.
4. Repository menjalankan SQL dan mengembalikan data.
5. Route merender `classes/list.html` dengan Jinja.

Halaman detail (`/classes/<id>`, `/students/<id>`) memakai service yang sama dan menampilkan error halaman bila resource tidak ada.

### 5.2 Submit form tulis

Form kelas/siswa/absensi memakai JavaScript `fetch()` ke API, bukan POST form HTML:

```text
submit form
  → app/static/js/app.js: fetch(method, /api/...)
  → blueprint API
  → service (validasi bisnis)
  → repository (SQL + commit)
  → JSON response
  → pesan flash / reload halaman
```

Konsekuensinya seluruh validasi tetap satu tempat di server; JavaScript hanya mengumpulkan field dan menampilkan pesan error dari envelope JSON.

### 5.3 Simpan roster absensi

`POST /api/attendance/bulk`:

1. Form mengirim `class_id`, `attendance_date`, dan `entries[]` berisi siswa/status/catatan untuk baris yang dipilih.
2. `AttendanceService.save_roster()` memvalidasi kelas aktif, tanggal tidak di masa depan, setiap siswa aktif, kecocokan kelas siswa, dan siswa ganda dalam satu payload.
3. `AttendanceRepository.upsert_many()` berjalan dalam satu transaksi: record yang sudah ada untuk `(student_id, attendance_date)` di-update di tempat (`id` dan `created_at` tetap), record baru di-insert.
4. Bila satu baris gagal, seluruh batch di-rollback; response berisi `saved`, `created`, `updated`, dan `records`.

### 5.4 Query dan laporan

- Riwayat memakai filter tanggal tunggal **atau** rentang, kelas, siswa, status. Urutan `attendance_date ASC, id ASC`.
- Rekap dan laporan memakai `BETWEEN ? AND ?`, jadi kedua batas inklusif.
- Query agregat memakai `CASE WHEN status = ...` dan `COUNT(*)`, bukan angka yang disimpan terpisah.
- Rekap per kelas membaca `attendance.class_id` (snapshot), bukan `students.class_id` saat ini.

---

## 6. Konsistensi, transaksi, dan error

### Koneksi

- `get_db()` membuat koneksi malas (lazy) saat pertama kali dipakai dalam app context, menyimpannya di `g`, dan menutupnya pada teardown.
- `sqlite3.Row` dipakai agar hasil dapat diakses lewat nama kolom.
- `PRAGMA foreign_keys = ON` dijalankan pada **setiap** koneksi baru karena pragma ini tidak persisten.
- Penulisan di repository memanggil `commit()`. Operasi batch memakai `with connection:` agar commit/rollback terjadi sekali untuk seluruh batch.

### Pertahanan berlapis untuk duplikat absensi

1. Service memeriksa record yang sudah ada sebelum insert.
2. Database memiliki `UNIQUE (student_id, attendance_date)`.
3. `sqlite3.IntegrityError` ditangkap dan diterjemahkan menjadi **409** `duplicate_attendance` (backstop untuk double-submit).

Pemeriksaan service saja tidak cukup; constraint database adalah jaminan terakhir.

### Envelope error

Semua error API memakai bentuk yang sama:

```json
{
  "error": {
    "code": "not_found",
    "message": "Alamat yang diminta tidak ditemukan.",
    "fields": {"class_id": "tidak sesuai kelas siswa"}
  }
}
```

`code` berbahasa Inggris dan stabil untuk klien; `message` berbahasa Indonesia. `fields` hanya muncul bila ada detail per field.

| Kondisi | Status |
|---|---|
| Validasi bentuk/bisnis | 400 |
| Resource tidak ditemukan | 404 |
| Method tidak didukung (mis. `DELETE /api/attendance/<id>`) | 405 |
| Konflik unique/nama/NIS/duplikat absensi | 409 |
| Body > 1 MB | 413 |
| `Content-Type` bukan JSON | 415 |
| Exception tak terduga di `/api` | 500 generik, tanpa stack trace |

Handler exception umum tidak dipasang saat `TESTING=True` agar bug tidak tertutup di test, tetapi tetap diuji secara eksplisit dengan `TESTING=False`.

---

## 7. Keamanan dasar

- **SQL injection**: seluruh nilai memakai parameter `?`; nama kolom dinamis hanya berasal dari whitelist tetap di repository. Tidak ada input klien yang masuk ke string SQL.
- **Mass assignment**: field yang dikelola server (`id`, `created_at`, `updated_at`, `is_active` saat create) diabaikan/diatur server; update hanya membaca field yang diizinkan.
- **XSS**: Jinja autoescape aktif, tidak ada `|safe`; JavaScript memakai `textContent` untuk pesan, bukan `innerHTML`.
- **Ukuran body**: `MAX_CONTENT_LENGTH = 1 MB` → 413.
- **Debug**: Werkzeug debugger mati secara default; hanya `FLASK_DEBUG=1` yang menyalakannya.
- **Docker**: container berjalan sebagai `appuser` UID 10001, bukan root.

**Limitasi keamanan yang diterima:** tidak ada autentikasi, otorisasi, rate limiting, atau HTTPS. Aplikasi dirancang untuk satu operator di jaringan lokal, bukan layanan publik. Ini dinyatakan di README dan harus disebut saat presentasi.

---

## 8. Runtime dan deployment

### Lokal

```bash
python -m flask --app app init-db
python -m flask --app app run
```

`init-db` aman dijalankan berulang karena seluruh DDL memakai `IF NOT EXISTS`. `run.py` juga tersedia dan memanggil `app.run()` dengan debug mengikuti `FLASK_DEBUG` (default mati).

### Docker

- Image `python:3.12-slim`, aplikasi disalin dari `app/`, dependency dari `requirements.txt`.
- `CMD` menjalankan `flask --app app init-db` lalu Flask server di `0.0.0.0:5000`.
- Database berada di `/app/instance/attendance.db`; named volume `attendance_data:/app/instance` membuat data bertahan.
- Healthcheck memanggil `/health`.
- Container berjalan non-root.
- Flask **development server** dipakai di dalam container karena WSGI server tambahan (gunicorn/waitress) tidak termasuk dependency yang disetujui. Ini bukan deployment produksi.

---

## 9. Verifikasi

| Lapisan | Hasil |
|---|---|
| Suite pytest | **454 test, 24 file, semuanya lulus** |
| QA black-box Phase 11 | **168/168 pemeriksaan lulus**, server asli + DB temporer, 0 traceback/500 |
| Docker Phase 12 | build sukses, container healthy, CRUD smoke, data bertahan setelah restart dan penggantian container |

Test menekankan invariant yang mudah rusak: FK per koneksi, unique absensi, duplikat 409, batas tanggal inklusif, snapshot kelas, dan error JSON tanpa stack trace. Detail ada di `docs/test-plan.md`, `docs/qa-report-phase-11.md`, dan `docs/phase-log.md`.

---

## 10. Limitasi dan non-goals

- Tanpa login/role; satu operator.
- Tanpa NISN, tahun ajaran, atau riwayat kenaikan kelas.
- Siswa hanya punya satu kelas aktif; perpindahan kelas tidak menyimpan tabel enrollment.
- Satu record absensi per siswa per hari; tidak ada sesi/mata pelajaran.
- Tidak ada endpoint hapus absensi; koreksi lewat PUT.
- Tidak ada pagination; daftar dimuat seluruhnya.
- SQLite single-writer; tidak untuk banyak proses/replika.
- Flask development server, bukan WSGI produksi.
- Tidak ada browser E2E, load test, atau concurrency multi-proses.
- Docker image memasang `requirements.txt` apa adanya (termasuk pytest); pytest tidak dipakai saat runtime.

Semua limitasi ini disengaja untuk scope akademik dan sudah dicatat di README serta `docs/implementation-notes.md`.