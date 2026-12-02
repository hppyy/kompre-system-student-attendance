# Database - School Student Attendance Management System

Status: **Phase 14**. Dokumen ini disusun dari `app/schema.sql`, `app/database.py`, dan repository yang benar-benar dipakai. Database adalah **SQLite file**, bukan server database terpisah.

---

## 1. Ringkasan

- File default: `instance/attendance.db` (di Docker: `/app/instance/attendance.db`).
- Lokasi dapat dioverride lewat environment `DATABASE`.
- Skema dibuat dengan perintah `flask --app app init-db`.
- Tiga tabel: `classes`, `students`, `attendance`.
- Semua foreign key memakai `ON DELETE RESTRICT`; histori tidak boleh hancur karena penghapusan.
- Satu record absensi per siswa per hari.
- Tanggal disimpan sebagai teks ISO `YYYY-MM-DD`; timestamp disimpan UTC dengan akhiran `Z`.
- `PRAGMA foreign_keys = ON` dijalankan pada setiap koneksi oleh `app/database.py`.

---

## 2. ERD

```text
┌────────────────────┐
│ classes            │
│ id (PK)            │
│ class_name (UNIQUE)│
│ is_active          │
│ created_at         │
│ updated_at         │
└─────────┬──────────┘
          │ 1
          │
          │ N
┌─────────▼──────────┐          ┌─────────────────────┐
│ students           │ 1      N │ attendance          │
│ id (PK)            │──────────│ id (PK)             │
│ nis (UNIQUE parsial)│         │ student_id (FK)     │
│ full_name          │          │ class_id (FK)       │
│ gender             │          │ attendance_date     │
│ class_id (FK)      │          │ status              │
│ is_active          │          │ notes               │
│ created_at         │          │ created_at          │
│ updated_at         │          │ updated_at          │
└────────────────────┘          │ UNIQUE(student_id,  │
                                │        date)        │
                                └──────────┬──────────┘
                                           │ N
                                           │
                                           │ 1
                                ┌──────────▼──────────┐
                                │ classes (snapshot)  │
                                └─────────────────────┘
```

Relasi:

- Satu kelas punya banyak siswa; `students.class_id` adalah kelas **saat ini**.
- Satu siswa punya banyak baris absensi.
- `attendance.class_id` adalah **snapshot** kelas ketika absensi dicatat. Ini bukan relasi "kelas siswa saat ini".
- Jika siswa pindah kelas, baris absensi lama tetap menunjuk kelas lama, sehingga rekap historis tidak berubah.

---

## 3. DDL aktual

Sumber: `app/schema.sql`.

```sql
CREATE TABLE IF NOT EXISTS classes (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    class_name  TEXT    NOT NULL,
    is_active   INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at  TEXT    NOT NULL,
    updated_at  TEXT    NOT NULL
);

CREATE UNIQUE INDEX IF NOT EXISTS ux_classes_name ON classes (class_name);

CREATE TABLE IF NOT EXISTS students (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    nis         TEXT    NULL,
    full_name   TEXT    NOT NULL,
    gender      TEXT    NULL CHECK (gender IN ('L', 'P')),
    class_id    INTEGER NOT NULL REFERENCES classes(id) ON DELETE RESTRICT,
    is_active   INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at  TEXT    NOT NULL,
    updated_at  TEXT    NOT NULL
);

CREATE UNIQUE INDEX IF NOT EXISTS ux_students_nis
    ON students (nis) WHERE nis IS NOT NULL;

CREATE INDEX IF NOT EXISTS ix_students_class ON students (class_id);

CREATE TABLE IF NOT EXISTS attendance (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id      INTEGER NOT NULL REFERENCES students(id) ON DELETE RESTRICT,
    class_id        INTEGER NOT NULL REFERENCES classes(id)  ON DELETE RESTRICT,
    attendance_date TEXT    NOT NULL,
    status          TEXT    NOT NULL CHECK (status IN ('hadir', 'izin', 'sakit', 'alpa')),
    notes           TEXT    NULL,
    created_at      TEXT    NOT NULL,
    updated_at      TEXT    NOT NULL,
    UNIQUE (student_id, attendance_date)
);

CREATE INDEX IF NOT EXISTS ix_attendance_date_class
    ON attendance (attendance_date, class_id);

CREATE INDEX IF NOT EXISTS ix_attendance_class ON attendance (class_id);

PRAGMA user_version = 1;
```

Catatan teknis:

- `PRAGMA foreign_keys = ON` **tidak** ditulis di `schema.sql` karena pragma itu tidak berlaku di dalam transaksi. Pragma dijalankan di `get_db()` untuk setiap koneksi.
- SQLite tidak mendukung penambahan `CHECK` lewat `ALTER TABLE`; DDL harus benar sejak awal. `PRAGMA user_version = 1` menandai versi skema, tetapi proyek ini belum memiliki migration runner.
- `CREATE TABLE IF NOT EXISTS` tidak mengubah tabel lama. Perubahan skema di masa depan memerlukan migrasi eksplisit dan penyesuaian `user_version`.

---

## 4. Data dictionary

### `classes`

| Kolom | Tipe | Null | Default | Aturan |
|---|---|---|---|---|
| `id` | INTEGER | tidak | autoincrement | Primary key |
| `class_name` | TEXT | tidak | - | Unik global lewat `ux_classes_name`, termasuk kelas nonaktif; panjang divalidasi service maksimum 50 |
| `is_active` | INTEGER | tidak | 1 | Hanya 0/1; 0 = nonaktif |
| `created_at` | TEXT | tidak | - | UTC ISO 8601, contoh `2026-12-03T08:00:00Z` |
| `updated_at` | TEXT | tidak | - | Diperbarui setiap perubahan |

### `students`

| Kolom | Tipe | Null | Default | Aturan |
|---|---|---|---|---|
| `id` | INTEGER | tidak | autoincrement | Primary key |
| `nis` | TEXT | ya | - | Opsional; bila diisi harus unik (partial unique index); service memvalidasi maksimum 30 |
| `full_name` | TEXT | tidak | - | Service memvalidasi maksimum 100; tidak ada `CHECK` panjang di DB |
| `gender` | TEXT | ya | - | `NULL`, `L`, atau `P` |
| `class_id` | INTEGER | tidak | - | FK ke `classes.id`, `ON DELETE RESTRICT`; harus kelas aktif saat dibuat/diubah |
| `is_active` | INTEGER | tidak | 1 | Hanya 0/1 |
| `created_at` | TEXT | tidak | - | UTC ISO 8601 |
| `updated_at` | TEXT | tidak | - | Diperbarui setiap perubahan |

### `attendance`

| Kolom | Tipe | Null | Default | Aturan |
|---|---|---|---|---|
| `id` | INTEGER | tidak | autoincrement | Primary key |
| `student_id` | INTEGER | tidak | - | FK ke `students.id`, `ON DELETE RESTRICT` |
| `class_id` | INTEGER | tidak | - | FK ke `classes.id`, `ON DELETE RESTRICT`; **snapshot** kelas saat dicatat |
| `attendance_date` | TEXT | tidak | - | ISO `YYYY-MM-DD`; tidak boleh tanggal masa depan saat menulis |
| `status` | TEXT | tidak | - | Tepat `hadir`, `izin`, `sakit`, `alpa` |
| `notes` | TEXT | ya | - | Service memvalidasi maksimum 255; tidak ada `CHECK` panjang di DB |
| `created_at` | TEXT | tidak | - | UTC ISO 8601 |
| `updated_at` | TEXT | tidak | - | Diperbarui saat koreksi/upsert |
| - | - | - | - | `UNIQUE (student_id, attendance_date)` |

Constraint dan index:

| Nama | Jenis | Tujuan |
|---|---|---|
| `ux_classes_name` | unique index | Satu nama kelas global |
| `ux_students_nis` | partial unique index | NIS unik hanya untuk baris yang tidak `NULL` |
| `ix_students_class` | index | Filter siswa per kelas |
| `UNIQUE(student_id, attendance_date)` di `attendance` | table constraint | Satu absensi per siswa per hari |
| `ix_attendance_date_class` | index | Filter/rentang tanggal dan kelas |
| `ix_attendance_class` | index | Rekap per kelas dan pengecekan histori kelas |
| `user_version = 1` | pragma | Versi skema |

---

## 5. Invariant dan aturan bisnis

### Absensi

1. Status hanya empat nilai; divalidasi service dan `CHECK` database.
2. Satu siswa hanya boleh punya satu baris per `attendance_date`. Service memeriksa duplikat, database memilikinya sebagai constraint terakhir.
3. Siswa dan kelas pada saat menulis harus ada dan **aktif**.
4. `student.class_id` harus sama dengan `attendance.class_id` saat menulis; bila tidak, **400** `class_mismatch`.
5. Tanggal absensi tidak boleh melewati tanggal hari ini (waktu lokal server) → 400.
6. `class_id` disimpan sebagai snapshot. Pindah kelas setelahnya tidak mengubah baris lama.
7. Koreksi memakai `PUT` parsial; record tetap satu baris, `id` tetap. Tidak ada endpoint `DELETE /api/attendance/<id>`; method itu menghasilkan 405.
8. Operasi bulk (`POST /api/attendance/bulk`) adalah **upsert atomik**:
   - baris baru → insert, `created_at` baru;
   - kombinasi siswa+tanggal yang sudah ada → update di tempat, `id` dan `created_at` tetap;
   - satu entri gagal → seluruh batch rollback.

### Kelas

1. `class_name` unik global, termasuk kelas nonaktif.
2. Nama kelas divalidasi tidak kosong dan maksimum 50 karakter.
3. Kelas nonaktif tidak boleh dipakai untuk siswa baru atau absensi baru.
4. Kelas boleh diaktifkan kembali lewat `PUT /api/classes/<id>`.
5. Kelas yang masih punya siswa aktif tidak boleh dinonaktifkan lewat `PUT`; pindahkan atau nonaktifkan siswanya terlebih dahulu (409 `class_not_empty`).

### Siswa

1. `nis` opsional. Bila diisi, unik global termasuk siswa nonaktif.
2. `full_name` wajib, maksimum 100.
3. `gender` opsional; hanya `L` atau `P`.
4. Siswa harus berada pada kelas yang aktif saat dibuat atau dipindah.
5. Memindah siswa tidak mengubah `attendance.class_id` pada record lama (snapshot).
6. Siswa nonaktif hanya boleh diaktifkan kembali bila kelasnya aktif; bila tidak, 400 `inactive_reference`.

### Rekap dan laporan

1. Rentang tanggal selalu inklusif (`BETWEEN ? AND ?`), baik `start_date == end_date` maupun lintas bulan.
2. Total selalu dihitung dari baris `attendance` yang tersimpan, bukan angka cache.
3. Keempat status selalu muncul di response, diisi 0 bila tidak ada data.
4. Persentase = `round(100 * jumlah / total, 2)`; total 0 menghasilkan 0.0.
5. Rekap per kelas dan laporan per kelas memakai `attendance.class_id` (snapshot).
6. Filter kelas/siswa divalidasi sebagai id positif; nilai query kosong dianggap tidak difilter.

---

## 6. Koneksi, transaksi, dan integritas

### Siklus koneksi

- `get_db()` membuat koneksi saat pertama diperlukan dalam app context dan menyimpannya di `g`.
- Koneksi ditutup oleh `close_db()` pada `teardown_appcontext`.
- `row_factory = sqlite3.Row` membuat hasil bisa diakses dengan nama kolom.
- Setiap koneksi baru menjalankan `PRAGMA foreign_keys = ON`. Tanpa ini, `REFERENCES` hanya dekorasi dan integritas relasi hilang.

### Transaksi

- Operasi tulis tunggal (create/update/delete) menjalankan statement lalu `commit()`.
- Bulk roster memakai `with connection:` sehingga satu kegagalan membatalkan seluruh batch.
- Unique constraint dan foreign key tetap menjadi jaminan terakhir bila ada dua request berdekatan; `IntegrityError` diterjemahkan menjadi 409/400, bukan 500.

### Foreign key dan penghapusan

Semua relasi memakai `ON DELETE RESTRICT`, sehingga baris yang masih dirujuk tidak bisa dihapus langsung.

| Operasi | Kondisi | Hasil |
|---|---|---|
| Hapus kelas | Masih ada siswa **aktif** | 409 `class_not_empty` |
| Hapus kelas | Ada histori absensi atau siswa nonaktif | Nonaktifkan (`is_active = 0`); baris tetap ada |
| Hapus kelas | Kosong dan tanpa histori | Hard delete |
| Hapus siswa | Punya histori absensi | Nonaktifkan (`is_active = 0`) |
| Hapus siswa | Tanpa histori | Hard delete |
| Hapus absensi | Tidak ada endpoint API | 405; koreksi lewat PUT |

Baris siswa nonaktif tetap menempel pada kelasnya karena FK. Karena itu kelas yang masih memiliki siswa nonaktif juga dideaktivasi, bukan dihapus.

### Batasan yang tidak ditegakkan database

Database tidak memeriksa panjang `full_name`, `nis`, `class_name`, atau `notes`; batas tersebut divalidasi service. Database juga tidak mengisi `updated_at` otomatis; repository menulis timestamp saat create/update. Ini konsisten untuk aplikasi ini, tetapi perlu diingat bila data dimasukkan lewat SQL langsung.

---

## 7. Tanggal dan waktu

- **Tanggal bisnis** (`attendance_date`, parameter `date`, `start_date`, `end_date`) memakai `YYYY-MM-DD` dan divalidasi ketat dengan `date.fromisoformat`.
- Perbandingan tanggal memakai teks ISO karena urutan leksikografisnya sama dengan urutan kronologis.
- **Timestamp audit** (`created_at`, `updated_at`) memakai UTC dengan presisi detik dan akhiran `Z`, dihasilkan `utcnow_iso()`.
- Validasi "masa depan" untuk absensi memakai tanggal lokal server (`date.today()`), bukan UTC. Dashboard boleh membaca tanggal masa depan (hasilnya nol); pencatatan absensi tetap menolaknya.
- Tanggal tidak boleh ditulis dengan format lain seperti `02-12-2026` atau `2026-02-30`.

---

## 8. Query penting

Contoh bentuk query yang dipakai (parameter `?` selalu dipakai dari kode):

```sql
-- Cek duplikat sebelum insert
SELECT *
FROM attendance
WHERE student_id = ? AND attendance_date = ?;

-- Rekap status pada rentang inklusif
SELECT
  SUM(CASE WHEN status = 'hadir' THEN 1 ELSE 0 END) AS hadir,
  SUM(CASE WHEN status = 'izin'  THEN 1 ELSE 0 END) AS izin,
  SUM(CASE WHEN status = 'sakit' THEN 1 ELSE 0 END) AS sakit,
  SUM(CASE WHEN status = 'alpa'  THEN 1 ELSE 0 END) AS alpa,
  COUNT(*) AS total
FROM attendance
WHERE attendance_date BETWEEN ? AND ?;

-- Rekap per kelas memakai snapshot
SELECT c.class_name, COUNT(*) AS total
FROM attendance a
JOIN classes c ON c.id = a.class_id
WHERE a.attendance_date BETWEEN ? AND ?
GROUP BY c.id;

-- Siswa aktif yang belum tercatat pada satu tanggal
SELECT s.*
FROM students s
JOIN classes c ON c.id = s.class_id
WHERE s.is_active = 1
  AND NOT EXISTS (
    SELECT 1 FROM attendance a
    WHERE a.student_id = s.id AND a.attendance_date = ?
  );
```

`NOT EXISTS` yang sama menghasilkan daftar sekaligus jumlah siswa belum tercatat pada dashboard, sehingga angka dan daftar tidak bisa berbeda.

---

## 9. Inisialisasi, test, dan backup

### Inisialisasi

```bash
python -m flask --app app init-db
```

Perintah ini menjalankan seluruh `schema.sql`, aman diulang karena memakai `IF NOT EXISTS`, dan mencetak path database yang dipakai.

### Test

- Fixture pytest membuat file SQLite di `tmp_path` untuk setiap test; database pengembang tidak disentuh.
- `TestConfig` memakai `:memory:` sebagai default, tetapi `tests/conftest.py` menimpanya dengan file temporer agar perilaku file/FK sama dengan produksi.
- `raw_connection` dipakai untuk menguji constraint SQLite tanpa row factory aplikasi.

### Backup

- Lokal: hentikan server, salin `instance/attendance.db`, lalu jalankan kembali. Menyalin file saat server aktif berisiko mendapat snapshot yang tidak konsisten.
- Docker: `docker stop attendance`, `docker cp attendance:/app/instance/attendance.db ./attendance-backup.db`, lalu `docker start attendance`.
- Named volume tetap ada saat container dihapus; volume hanya hilang bila dihapus eksplisit (`docker volume rm attendance_data`).

### Konkurensi

SQLite mengizinkan satu penulis pada satu waktu. Jalankan satu proses/server (atau satu container) per file database. Jangan menjalankan beberapa replika terhadap volume yang sama.

---

## 10. Limitasi skema

- Tanpa tahun ajaran; `class_name` unik global.
- Tanpa NISN.
- Tanpa riwayat kenaikan kelas/enrollment; hanya `students.class_id` saat ini dan snapshot di absensi.
- Satu absensi per hari; tidak ada tabel sesi/mata pelajaran.
- Tanpa pagination atau pencarian full-text.
- Tanpa migration framework; perubahan skema harus direncanakan dan disertai migrasi.
- Batas panjang teks adalah aturan service, bukan `CHECK` database.
- Tidak ada audit trail perubahan per field; hanya `created_at`/`updated_at` per baris.