-- Skema database School Student Attendance Management System.
--
-- Catatan penting:
-- * `PRAGMA foreign_keys = ON` TIDAK ditulis di sini karena pragma tersebut
--   tidak berlaku di dalam transaksi. Pragma dijalankan pada setiap koneksi
--   di app/database.py.
-- * SQLite tidak dapat menambahkan CHECK lewat ALTER TABLE, sehingga DDL ini
--   harus benar sejak awal. `PRAGMA user_version` dipakai untuk mendeteksi
--   perubahan skema.
-- * Semua tanggal disimpan sebagai TEXT ISO `YYYY-MM-DD` agar perbandingan
--   leksikografis sama dengan urutan kronologis.

CREATE TABLE IF NOT EXISTS classes (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    class_name  TEXT    NOT NULL,
    is_active   INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at  TEXT    NOT NULL,
    updated_at  TEXT    NOT NULL
);

-- Nama kelas unik global, termasuk kelas nonaktif.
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

-- NIS unik hanya bila diisi.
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
    -- Satu record absensi per siswa per hari.
    UNIQUE (student_id, attendance_date)
);

CREATE INDEX IF NOT EXISTS ix_attendance_date_class
    ON attendance (attendance_date, class_id);

CREATE INDEX IF NOT EXISTS ix_attendance_class ON attendance (class_id);

PRAGMA user_version = 1;
