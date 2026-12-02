# Phase 1 Design — School Student Attendance Management System

Status: **disetujui owner** (Phase 1). Implementasi dimulai di Phase 2.
Cakupan: **siswa sekolah** (VII-A, VIII-B, X-1) — **bukan** mahasiswa. Tidak ada NIM, fakultas, program studi, atau KRS.

---

## 1. Ringkasan proyek

Aplikasi web Flask kecil dan modular untuk mengelola kelas/rombel sekolah, data siswa, absensi harian, riwayat absensi, rekap kehadiran, dan laporan periode.

Alur data: Browser (Jinja + CSS + vanilla JS) → Flask routes (thin) → services (aturan bisnis) → repositories (SQL) → SQLite.

## 2. Keputusan desain yang disetujui

| # | Keputusan | Alasan |
|---|---|---|
| D1 | **NIS** opsional, unik global. **NISN tidak ada.** | Identitas siswa cukup; tidak mengarang nomor nasional. |
| D2 | **Tanpa tahun ajaran.** `class_name` unik global. | Model paling sederhana; sesuai baseline scope. |
| D3 | **Satu record absensi per siswa per hari.** Unique `(student_id, attendance_date)`. | Aturan baseline; rekap trivial. |
| D4 | **Tanpa riwayat kenaikan kelas.** `students.class_id` = kelas saat ini. | Menghindari tabel enrollment yang tidak diminta. |
| D5 | **`attendance.class_id` adalah snapshot** kelas saat absensi dicatat. | Riwayat tetap benar setelah siswa pindah kelas. |
| D6 | **Soft deactivate + RESTRICT.** Hard delete hanya bila tidak ada histori. | Laporan lama tidak rusak. |
| D7 | **Tanpa autentikasi/role.** | Sesuai AGENTS §3.3; dicatat sebagai limitasi di README. |
| D8 | **`gender` disertakan**, opsional, nilai terkontrol `L`/`P`. | Diminta owner; AGENTS §5 mengizinkan bila memakai nilai terkontrol. |
| D9 | **Rekap per kelas membaca `attendance.class_id`**, bukan kelas siswa saat ini. | Snapshot adalah kebenaran historis. |
| D10 | **Tidak ada endpoint DELETE absensi.** Koreksi lewat PUT. | Histori tidak hilang karena salah klik. |
| D11 | Nama kolom Inggris (`attendance_date`), label UI Indonesia ("Tanggal Absensi"). | Satu konvensi jelas. |
| D12 | **PUT bersifat parsial** (field yang tidak dikirim tidak berubah). | Satu form edit untuk semua field. |

## 3. Use case

| ID | Use case |
|---|---|
| UC-01 | Kelola kelas/rombel (buat, lihat, ubah, cari, nonaktifkan/aktifkan, hapus bila kosong) |
| UC-02 | Kelola data siswa (buat, lihat, ubah, cari, filter kelas, nonaktifkan) |
| UC-03 | Pindahkan siswa ke kelas lain (riwayat absensi lama tidak berubah) |
| UC-04 | Isi absensi harian satu kelas (roster, 4 status, simpan sekaligus) |
| UC-05 | Koreksi satu record absensi (PUT, id tetap) |
| UC-06 | Lihat riwayat absensi dengan filter tanggal/rentang/kelas/siswa/status |
| UC-07 | Rekap kehadiran per siswa dan per kelas untuk rentang tanggal |
| UC-08 | Laporan periode (mingguan/bulanan/custom) + halaman cetak |
| UC-09 | Dashboard ringkasan untuk satu tanggal atau satu periode |
| UC-10 | Nonaktifkan kelas/siswa tanpa menghapus histori |

## 4. Arsitektur dan pembagian tanggung jawab

Aturan lapisan yang tidak boleh dilanggar:

1. **SQL hanya di `repositories/`.** Routes dan services tidak menyentuh `sqlite3`.
2. **Aturan bisnis hanya di `services/`.** Validasi status, duplikat, mismatch kelas, rentang tanggal, persentase.
3. **Routes hanya** mem-parse request, memanggil service, memformat response.
4. Satu koneksi SQLite per request, ditutup di `teardown_appcontext`.
5. `PRAGMA foreign_keys = ON` dijalankan di **setiap** koneksi (bukan sekali saat startup).

### 4.1 Inventaris modul

```text
app/
├── __init__.py                  app factory, registrasi blueprint, error handler, teardown
├── config.py                    Config + TestConfig (DB path, SECRET_KEY dari env)
├── database.py                  get_db() (Row factory + FK pragma), close_db(), init_db(), utcnow_iso()
├── schema.sql                   DDL lengkap
├── errors.py                    ApiError, helper validasi, handler JSON 400/404/405/409/415/500
├── models/
│   └── entities.py              SchoolClass, Student, Attendance (dataclass + from_row)
├── repositories/
│   ├── classes.py               CRUD kelas, pencarian, filter aktif
│   ├── students.py              CRUD siswa, filter kelas, lookup NIS
│   └── attendance.py            CRUD absensi, list terfilter, query agregat rekap
├── services/
│   ├── attendance_service.py    validasi + create/update/bulk dalam satu transaksi
│   └── report_service.py        rentang inklusif, preset periode, rekap/laporan/dashboard
├── routes/
│   ├── pages.py                 halaman HTML
│   ├── api_classes.py
│   ├── api_students.py
│   ├── api_attendance.py
│   └── api_dashboard.py
├── templates/
└── static/
tests/
```

Keputusan sadar untuk tetap sederhana: **satu** file model (bukan paket tiga file), **tanpa** abstract repository/ABC, **tanpa** class `Database` (fungsi factory cukup).

### 4.2 Class design

| Class / modul | Tanggung jawab | Tidak boleh |
|---|---|---|
| `SchoolClass` | representasi baris kelas: `id, class_name, is_active, created_at, updated_at` | query SQL, validasi request |
| `Student` | `id, nis, full_name, gender, class_id, is_active, created_at, updated_at` | query SQL |
| `Attendance` | `id, student_id, class_id, attendance_date, status, notes, created_at, updated_at` | query SQL |
| `ClassRepository` | semua SQL tabel `classes` | aturan bisnis |
| `StudentRepository` | semua SQL tabel `students` | aturan bisnis |
| `AttendanceRepository` | semua SQL tabel `attendance`, termasuk query agregat | aturan bisnis |
| `AttendanceService` | validasi status/kelas/duplikat, create vs update, bulk atomik | SQL mentah |
| `ReportService` | validasi rentang, preset periode, rekap, laporan, dashboard | SQL mentah |
| `ApiError` | error terstruktur (`code`, `message`, `fields`, `http_status`) | akses DB |

## 5. Database design (ERD + DDL)

```text
classes 1 ──────< students
classes 1 ──────< attendance      (snapshot kelas saat absensi)
students 1 ─────< attendance      (UNIQUE student_id + attendance_date)
```

```sql
-- Dijalankan pada SETIAP koneksi
PRAGMA foreign_keys = ON;

CREATE TABLE classes (
  id          INTEGER PRIMARY KEY AUTOINCREMENT,
  class_name  TEXT    NOT NULL,
  is_active   INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
  created_at  TEXT    NOT NULL,
  updated_at  TEXT    NOT NULL
);

-- class_name unik global, termasuk kelas nonaktif
CREATE UNIQUE INDEX ux_classes_name ON classes (class_name);

CREATE TABLE students (
  id          INTEGER PRIMARY KEY AUTOINCREMENT,
  nis         TEXT    NULL,
  full_name   TEXT    NOT NULL,
  gender      TEXT    NULL CHECK (gender IN ('L', 'P')),
  class_id    INTEGER NOT NULL REFERENCES classes(id) ON DELETE RESTRICT,
  is_active   INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
  created_at  TEXT    NOT NULL,
  updated_at  TEXT    NOT NULL
);

-- NIS unik hanya bila diisi
CREATE UNIQUE INDEX ux_students_nis ON students (nis) WHERE nis IS NOT NULL;
CREATE INDEX        ix_students_class ON students (class_id);

CREATE TABLE attendance (
  id              INTEGER PRIMARY KEY AUTOINCREMENT,
  student_id      INTEGER NOT NULL REFERENCES students(id) ON DELETE RESTRICT,
  class_id        INTEGER NOT NULL REFERENCES classes(id)  ON DELETE RESTRICT,
  attendance_date TEXT    NOT NULL,               -- ISO YYYY-MM-DD
  status          TEXT    NOT NULL CHECK (status IN ('hadir', 'izin', 'sakit', 'alpa')),
  notes           TEXT    NULL,
  created_at      TEXT    NOT NULL,
  updated_at      TEXT    NOT NULL,
  UNIQUE (student_id, attendance_date)
);

CREATE INDEX ix_attendance_date_class ON attendance (attendance_date, class_id);
CREATE INDEX ix_attendance_class      ON attendance (class_id);

PRAGMA user_version = 1;
```

Catatan teknis:

- `UNIQUE (student_id, attendance_date)` sekaligus menjadi index untuk query per siswa → tidak perlu index `student_id` terpisah.
- Tidak ada index `status` (hanya 4 nilai, selectivity rendah).
- SQLite **tidak bisa** menambah CHECK via `ALTER TABLE`. DDL harus benar sejak awal; `PRAGMA user_version` dipakai untuk mendeteksi drift. Perubahan schema di fase pengembangan dilakukan dengan drop/recreate DB lokal.
- Tanggal disimpan `TEXT` ISO `YYYY-MM-DD` sehingga perbandingan leksikografis = kronologis → `BETWEEN ? AND ?` inklusif dan benar.
- Timestamp (`created_at`, `updated_at`) dibuat oleh satu helper `utcnow_iso()`; jangan campur dengan `datetime('now')`.
- SQLite tidak punya tipe boolean/tanggal → `is_active INTEGER 0/1`.

## 6. Aturan bisnis

### 6.1 Absensi

- Status valid hanya `hadir`, `izin`, `sakit`, `alpa`. Input di-`strip().lower()`; `" Hadir "` diterima dan disimpan sebagai `hadir`. Nilai lain → **400** `invalid_status`.
- `student_id` harus ada dan `is_active = 1`; `class_id` harus ada dan `is_active = 1`.
- `student.class_id` **harus sama** dengan `class_id` yang dikirim → jika tidak: **400** `class_mismatch`.
- POST duplikat `(student_id, attendance_date)` → **409** `duplicate_attendance`, tidak membuat baris. Backstop: `IntegrityError` dipetakan ke 409 (bukan hanya cek di aplikasi), sehingga double-submit paralel tetap aman.
- PUT memperbarui record yang sama (`id` tetap). Bila perubahan menabrak record lain → **409**.
- `attendance_date` wajib tanggal kalender valid ISO. **Tanggal masa depan ditolak** → 400 (mencegah salah tahun).
- `notes` opsional, maks 255 karakter; string kosong disimpan sebagai `NULL`.
- Tidak boleh memakai `INSERT OR REPLACE` (membuat rowid baru dan menghapus jejak histori).
- Bulk save roster: **satu transaksi**, all-or-nothing. Satu baris tidak valid → seluruh batch dibatalkan (400/409).
  > **Revisi (D13, Phase 6):** bulk kini **upsert** — record `(student_id, attendance_date)` yang sudah ada diperbarui di tempat (`id`/`created_at` tetap), bukan 409. Response menambah `created`/`updated`. Lihat `docs/implementation-notes.md`.

### 6.2 Kelas

- `class_name` wajib, 1–50 karakter setelah `strip()`, unik global (termasuk kelas nonaktif) → **409** `duplicate_class`.
- DELETE:
  - masih ada siswa terdaftar di kelas itu → **409** `class_not_empty` (pindahkan atau nonaktifkan siswa dulu);
  - ada histori absensi → **deactivate** (`is_active = 0`), **200** `{"deactivated": true}`;
  - tanpa siswa dan tanpa histori → **hard delete**, **200** `{"deleted": true}`.
  > **Revisi (D14, Phase 5):** `class_not_empty` hanya menghitung siswa **aktif**. Kelas yang hanya berisi siswa nonaktif **dinonaktifkan**, bukan di-hard-delete, karena `ON DELETE RESTRICT` akan menolak. Lihat `docs/implementation-notes.md`.
- Reaktivasi lewat `PUT /api/classes/<id>` dengan `{"is_active": 1}`.

### 6.3 Siswa

- `nis` opsional, 1–30 karakter, unik global (termasuk siswa nonaktif); kosong → `NULL`.
- `full_name` wajib, 1–100 karakter.
- `gender` opsional; bila diisi harus `L` atau `P` (case-insensitive, disimpan huruf besar) → nilai lain **400** `invalid_gender`.
- `class_id` wajib dan harus kelas aktif.
- DELETE:
  - ada histori absensi → **deactivate**, 200 `{"deactivated": true}`;
  - tanpa histori → **hard delete**, 200 `{"deleted": true}`.
- Siswa nonaktif tidak muncul di roster default dan ditolak sebagai target absensi baru.
- Pindah kelas (`PUT class_id`) **tidak mengubah** baris absensi lama; rekap kelas lama tetap utuh (D5, D9).

### 6.4 Rekap dan laporan

- Rentang tanggal **inklusif**: `attendance_date BETWEEN start_date AND end_date`.
- `start_date` dan `end_date` wajib dikirim berpasangan; `start_date > end_date` → **400**.
- Semua status selalu muncul (zero-filled) walaupun nilainya 0.
- `percentage = round(100 * count / total, 2)`. `total = 0` → `0.0` (bukan `null`/NaN), response tetap 200.
- Semua total dihitung dari baris absensi yang tersimpan, tidak ada angka hard-code.

## 7. Page map

| Route | Halaman | Isi |
|---|---|---|
| `/` | Dashboard | date picker, kartu jumlah kelas/siswa, ringkasan 4 status, daftar siswa belum tercatat |
| `/classes` | Daftar kelas | tabel, pencarian, form buat/edit, tombol nonaktifkan/aktifkan |
| `/classes/<int:id>` | Detail kelas | info kelas, roster siswa, link ke input absensi |
| `/students` | Daftar siswa | tabel, filter kelas, pencarian, form buat/edit |
| `/students/<int:id>` | Detail siswa | profil (termasuk gender), riwayat absensi, total per status |
| `/attendance` | Input absensi harian | pilih kelas + tanggal → roster dengan 4 status (radio) + catatan → simpan sekaligus |
| `/attendance/history` | Riwayat absensi | tabel + filter rentang tanggal/kelas/siswa/status |
| `/recap` | Rekap | rentang tanggal + kelas/siswa → tabel per status dan per siswa |
| `/report` | Laporan periode | pilihan mingguan/bulanan/custom → total per kelas + tombol **Cetak** |

Halaman cetak memakai `@media print` pada `/report` (tanpa route terpisah).

## 8. Kriteria penerimaan Phase 1

- Semua fitur AGENTS §3.1 memiliki endpoint, halaman, dan aturan bisnis eksplisit.
- Tidak ada keputusan schema yang masih terbuka.
- Setiap aturan bisnis dinyatakan sebagai assertion yang dapat dites.
- Tidak ada kode aplikasi pada tahap ini.

## 9. Limitasi yang diterima (dokumentasikan di README)

- Tanpa autentikasi/role (aplikasi operator tunggal).
- Tanpa endpoint hapus absensi; koreksi lewat PUT.
- `class_name` dan `nis` unik global termasuk record nonaktif.
- Tanpa pagination (skala sekolah).
- Tanpa NISN, tahun ajaran, riwayat kenaikan kelas.
