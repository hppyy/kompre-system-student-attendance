# Test Plan — School Student Attendance Management System

Stack: pytest + Flask test client + SQLite sementara (temporary database). Semua tanggal deterministik; test tidak boleh menyentuh database pengembang.

Target: **74 test**. Setiap aturan bisnis di `docs/phase-1-design.md` harus punya minimal satu assertion.

---

## 1. Fixture (`tests/conftest.py`)

| Fixture | Isi |
|---|---|
| `tmp_db_path` | file SQLite di direktori temporer, dihapus setelah test |
| `app` | app factory dengan `TestConfig` menunjuk `tmp_db_path`, `TESTING=True` |
| `client` | `app.test_client()` |
| `db` | koneksi langsung untuk assertion level DB |
| `seed` | kelas VII-A/VIII-B, siswa aktif + nonaktif, beberapa absensi |

Fixture `app` wajib meng-assert `PRAGMA foreign_keys` bernilai `1` — tanpa ini, semua test FK menjadi tidak bermakna.

## 2. Aturan testable (acuan assertion)

**Status & validasi**
- `"hadir"`, `" Hadir "`, `"HADIR"` → diterima, disimpan `hadir`. `""`, `null`, `"bolos"` → 400 `invalid_status`.
- `gender` `"p"` → disimpan `P`; `"X"` → 400 `invalid_gender`; kosong → `null`.
- `notes` > 255 char → 400; `""` → `null`.
- Body bukan JSON → 415 `unsupported_media_type`.

**Tanggal**
- `start_date == end_date` → 200, mencakup hari itu.
- `start_date > end_date` → 400 `invalid_range`.
- Hanya salah satu batas dikirim → 400.
- `2026-02-30`, `02-12-2026`, `2026-13-01` → 400 `invalid_date`.
- `2028-02-29` diterima; `2027-02-29` → 400.
- Tanggal masa depan untuk absensi → 400.
- Record pada `end_date` ikut terhitung; `end_date + 1` tidak.

**Duplikat & edit**
- POST kedua untuk siswa+tanggal sama → 409, `COUNT(*)` tetap 1.
- PUT pada record sendiri → 200, `COUNT(*)` tetap 1, `id` tidak berubah.
- PUT yang menabrak record lain → 409.
- Dua POST paralel (dua request berurutan tanpa jeda) → tepat satu 201 dan satu 409.

**Relasi & kelas**
- Absensi untuk `student_id` tidak ada → 400 (bukan 500).
- Absensi untuk siswa/kelas nonaktif → 400 `inactive_reference`.
- `class_id` ≠ kelas siswa → 400 `class_mismatch`.
- Insert absensi dengan `student_id` palsu di level DB → `IntegrityError` (bukti FK aktif).
- Setelah siswa pindah kelas: rekap kelas lama **tetap** menghitung record lama; rekap kelas baru tidak.

**Hapus / nonaktif**
- DELETE kelas yang masih berisi siswa → 409 `class_not_empty`.
- DELETE kelas dengan histori absensi → 200 `deactivated`, baris tetap ada, `GET` masih 200.
- DELETE kelas kosong tanpa histori → 200 `deleted`, baris hilang.
- DELETE siswa dengan histori → `deactivated`; tanpa histori → `deleted`.
- Siswa nonaktif tidak muncul di list default, muncul dengan `include_inactive=true`.

**Rekap & laporan**
- Rekap tanpa data → 200, semua status 0, `total` 0, `percentage` 0.0.
- `hadir + izin + sakit + alpa == total` selalu benar.
- `percentage` dibulatkan 2 desimal; jumlah konsisten dengan hitungan manual.
- Laporan `weekly` Senin–Minggu benar untuk tanggal yang jatuh di hari Minggu.
- Laporan `monthly` untuk Februari 2028 (29 hari) benar.
- Laporan periode kosong → 200 dengan total 0.

**Error & API hygiene**
- `/api/tidak-ada` → 404 JSON, `Content-Type: application/json`, body tanpa `Traceback`.
- Error 500 disimulasikan (monkeypatch) → JSON generik, tanpa stack trace.
- Method salah (mis. `DELETE /api/attendance/1`) → 405 JSON.
- List terurut `id ASC`.

**UI smoke**
- Dashboard, `/classes`, `/students`, `/attendance`, `/attendance/history`, `/recap`, `/report` semuanya 200 dan memuat penanda halaman.
- Roster kosong → 200, tidak error.
- Form absensi menampilkan 4 pilihan status.

## 3. Matriks test

| Urutan | Layer | File | Fokus | Jumlah |
|---|---|---|---|---|
| 1 | Unit | `test_services_attendance.py` | normalisasi status, validasi gender/notes, aturan duplikat, mismatch kelas | 10 |
| 2 | Unit | `test_services_report.py` | parse tanggal, rentang inklusif, preset weekly/monthly, persentase, zero-total | 8 |
| 3 | Integration | `test_repo_classes.py` | CRUD, unique `class_name`, deactivate/hard delete | 6 |
| 4 | Integration | `test_repo_students.py` | CRUD, unique `nis` (partial index), gender check, filter kelas | 6 |
| 5 | Integration | `test_repo_attendance.py` | create/update, unique constraint, FK enforcement, snapshot pindah kelas | 8 |
| 6 | API | `test_api_classes.py` | 200/201/400/404/409, search, `include_inactive` | 7 |
| 7 | API | `test_api_students.py` | 200/201/400/404/409, gender, filter kelas | 7 |
| 8 | API | `test_api_attendance.py` | CRUD, bulk atomik, duplikat, mismatch, filter | 10 |
| 9 | API | `test_api_recap_report.py` | recap/report/dashboard, batas tanggal, persentase | 6 |
| 10 | API | `test_api_errors.py` | envelope, 404/405/415/500 JSON, tanpa traceback | 3 |
| 11 | UI | `test_ui_smoke.py` | 7 halaman render, roster kosong, 4 status tampil | 3 |

Total: **74**.

## 4. Lima defect paling mungkin lolos

| # | Defect | Test penangkap |
|---|---|---|
| 1 | `PRAGMA foreign_keys` tidak aktif per koneksi | insert `student_id` palsu di level DB → `IntegrityError` |
| 2 | Duplikat dicegah hanya di JavaScript | dua POST sama → satu 201, satu 409, `COUNT(*)=1` |
| 3 | Rentang tanggal end-exclusive (`< end_date`) | record di `start_date` dan `end_date` keduanya muncul |
| 4 | Rekap memakai kelas siswa saat ini, bukan snapshot | pindah kelas lalu assert rekap kelas lama |
| 5 | Halaman HTML/stack trace bocor di jalur `/api` | assert `Content-Type: application/json` + tidak ada `Traceback` |

## 5. Eksekusi

```bash
python -m pytest -q
python -m pytest --cov=app --cov-report=term-missing
```

Hasil test dilaporkan apa adanya (passed/failed/skipped). Test yang tidak dapat dijalankan karena lingkungan (mis. Docker tidak tersedia) dilaporkan sebagai limitasi, bukan dianggap lulus.

## 6. Di luar cakupan test

- Load/performance testing.
- Test konkurensi nyata multi-proses (SQLite single-writer); yang diuji hanya perilaku double-submit berurutan.
- Test browser end-to-end (Selenium/Playwright) — UI diverifikasi lewat render template.
