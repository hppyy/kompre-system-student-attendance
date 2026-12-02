# Test Plan — School Student Attendance Management System

Stack: pytest + Flask test client + SQLite sementara (temporary database). Semua tanggal deterministik; test tidak boleh menyentuh database pengembang.

Rencana awal (Phase 1): **74 test** dalam 11 file.

Realisasi per akhir Phase 14: **467 test** dalam **24 file** - seluruhnya lulus, ditambah **QA black-box 168/168** pada server asli dan **smoke container Docker** (bukan bagian dari pytest; lihat `docs/qa-report-phase-11.md`, `docs/final-audit.md`, dan `docs/phase-log.md`). Setiap aturan bisnis di `docs/phase-1-design.md` punya minimal satu assertion.

> Angka di bawah adalah kondisi per akhir Phase 14, diverifikasi dengan `pytest --collect-only` pada working tree dan dengan menjalankan suite di setiap commit Phase 2-14 (lihat `docs/phase-log.md`). Rencana awal sengaja dipertahankan agar selisihnya terlihat, bukan ditimpa.

---

## 1. Fixture (`tests/conftest.py`)

| Fixture | Isi |
|---|---|
| `database_path` | file SQLite di direktori temporer (`tmp_path`), terisolasi per test |
| `app` | app factory dengan `TestConfig` yang menimpa `DATABASE`, `TESTING=True`, lalu `init_db()` |
| `client` | `app.test_client()` |
| `db` | koneksi langsung untuk assertion level DB (dengan `PRAGMA foreign_keys=ON`) |
| `raw_connection` | koneksi mentah tanpa row factory untuk menguji constraint SQLite |
| `make_class` | membuat kelas, nama otomatis unik (VII-A, VII-B, …) |
| `make_student` | membuat siswa dengan `nis`/`gender`/`class_id` yang bisa diatur |
| `make_attendance` | membuat record absensi; `class_id` diambil dari siswa bila tidak diberikan |

Catatan: fixture `seed` yang direncanakan di Phase 1 **tidak dipakai**. Diganti oleh `make_class` / `make_student` / `make_attendance` karena test butuh komposisi data berbeda-beda, dan fixture builder lebih jelas daripada satu dataset besar bersama.

FK diuji lewat `raw_connection`: tanpa `PRAGMA foreign_keys=ON` per koneksi, semua test FK menjadi tidak bermakna.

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
- `2026-02-30`, `02-12-2026`, `2026-13-01` → 400 `validation_error`.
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
- DELETE kelas yang masih berisi siswa **aktif** → 409 `class_not_empty`.
- PUT kelas dengan siswa aktif dan `is_active=false` → 409; kelas tidak berubah.
- DELETE kelas dengan histori absensi → 200 `deactivated`, baris tetap ada, `GET` masih 200.
- DELETE kelas yang hanya berisi siswa nonaktif tanpa histori → 200 `deactivated` (FK tetap menjaga baris siswa).
- DELETE kelas kosong tanpa histori → 200 `deleted`, baris hilang.
- DELETE siswa dengan histori → `deactivated`; tanpa histori → `deleted`.
- Siswa nonaktif tidak bisa diaktifkan kembali bila kelasnya nonaktif → 400 `inactive_reference`.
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

Rencana Phase 1 dipertahankan di kolom "Rencana"; kolom "Realisasi" adalah file dan jumlah yang benar-benar ada.

| Lapisan | Rencana (Phase 1) | Realisasi (Phase 14) | Fokus | Jumlah |
|---|---|---|---|---|
| Setup | `test_health.py` | `test_health.py` | app factory, health check | 2 |
| DB | — | `test_database.py` | koneksi, FK pragma per koneksi, `init_db` idempoten | 7 |
| DB | — | `test_schema.py` | constraint, unique, FK, index, CHECK status | 21 |
| Domain | — | `test_entities.py` | dataclass entity konsisten dengan schema | 7 |
| Unit | `test_services_attendance.py` | `test_attendance_service.py` | normalisasi status, gender, notes, duplikat, mismatch kelas, tanggal masa depan | 41 |
| Unit | `test_services_report.py` | `test_report_service.py` | parse tanggal, rentang inklusif, preset weekly/monthly, persentase, zero-total, filter id, nilai query kosong, batas kalender | 41 |
| Unit | — | `test_errors.py` | helper validasi (`as_status`, `as_iso_date`, `as_int`, `as_notes`, `json_body`), id malformed/oversized | 43 |
| Unit | — | `test_class_service.py` | CRUD kelas, unique, `class_not_empty`, deactivate vs hard delete, nonaktif kelas berisi siswa aktif | 30 |
| Unit | — | `test_student_service.py` | CRUD siswa, NIS unik, gender, pindah kelas, deactivate, reaktivasi di kelas nonaktif | 38 |
| Unit | — | `test_attendance_upsert.py` | upsert roster, `id`/`created_at` tetap, filter riwayat | 16 |
| Integration | `test_repo_classes.py`, `test_repo_students.py`, `test_repo_attendance.py` | `test_repositories.py` | CRUD ketiga repository, unique constraint, FK enforcement, snapshot pindah kelas, `list_unrecorded` | 21 |
| API | `test_api_classes.py` | `test_api_classes.py` | 200/201/400/404/409, search, `include_inactive`, deactivation guard, id oversized | 18 |
| API | `test_api_students.py` | `test_api_students.py` | 200/201/400/404/409, gender, filter kelas | 14 |
| API | `test_api_attendance.py` | `test_api_attendance.py` | CRUD, bulk upsert, duplikat, mismatch, filter, tanpa DELETE, id oversized | 21 |
| API | — | `test_api_dashboard.py` | bentuk JSON, hitungan cocok dengan record, daftar belum tercatat, filter tanggal/rentang | 16 |
| API | `test_api_recap_report.py` | `test_api_recap_report.py` | recap/report: bentuk JSON, batas tanggal inklusif, filter kelas/siswa, snapshot, periode weekly/monthly/custom, periode kosong, validasi 400, batas kalender | 30 |
| API | `test_api_errors.py` | `test_error_handlers.py` | envelope, 404/405/415 JSON, pesan Indonesia, tanpa traceback, **500 generik dengan `TESTING=False`** | 11 |
| API | — | `test_api_contract.py` | filter kosong, urutan riwayat, PUT `{}`, JSON rusak, 413, id path 0/non-numerik | 11 |
| UI | `test_ui_smoke.py` | `test_pages.py` | halaman kelas & siswa render | 14 |
| UI | `test_ui_smoke.py` | `test_pages_attendance.py` | halaman absensi & riwayat, roster kosong, 4 status tampil | 12 |
| UI | — | `test_pages_dashboard.py` | dashboard render, kartu, 4 status, daftar belum tercatat, fallback input salah | 14 |
| UI | `test_ui_smoke.py` | `test_pages_recap_report.py` | rekap & laporan render, default periode, filter, empty state, fallback, tombol & CSS cetak, nav | 19 |
| Keamanan | — | `test_security.py` | SQL injection pada search/filter/nama, mass assignment, escaping HTML | 10 |
| Keamanan | — | `test_config.py` | parsing `FLASK_DEBUG`, default mati | 10 |

Total realisasi per Phase 14: **467 test, 24 file, semuanya lulus.**

Tidak ada item test otomatis yang tersisa. Docker diverifikasi terpisah pada Phase 12 (build, healthcheck, smoke HTTP, persistensi volume); detail ada di `docs/phase-log.md`.

## 3a. QA black-box Phase 11

QA dijalankan terpisah dari suite pytest: server Flask asli + database SQLite temporer, diuji lewat HTTP, lalu database diperiksa langsung. Hasil: **168 pemeriksaan, 168 lulus, 0 gagal**, log server tanpa traceback dan tanpa HTTP 500. Tidak ada defect aplikasi; satu kontradiksi dokumentasi (`invalid_date`) ditemukan dan diperbaiki. Metode, cakupan, temuan, dan batas lengkap ada di `docs/qa-report-phase-11.md`.

## 3b. Smoke Docker Phase 12

Image dibangun dari `Dockerfile`, container dijalankan sebagai non-root dengan named volume, healthcheck berstatus `healthy`, CRUD lewat HTTP berhasil, dan data bertahan setelah restart serta penggantian container. Ini smoke operasional, bukan test pytest; langkah lengkap ada di README bagian Docker dan `docs/phase-log.md`.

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
python -m pytest
```

Hasil test dilaporkan apa adanya (passed/failed/skipped). Test yang tidak dapat dijalankan karena lingkungan (mis. Docker tidak tersedia) dilaporkan sebagai limitasi, bukan dianggap lulus.

Catatan: `pytest.ini` sudah menyetel `addopts = -q`, sehingga `-q` tambahan menjadi `-qq` dan **menyembunyikan baris ringkasan** `N passed`. Untuk melihat jumlah test, jalankan:

```bash
python -m pytest -o addopts="" -q
```

Perintah coverage (`--cov=app`) **belum bisa dipakai**: `pytest-cov` tidak ada di `requirements.txt`. Angka coverage karena itu tidak pernah dilaporkan di dokumen ini.

## 6. Di luar cakupan test

- Load/performance testing.
- Test konkurensi nyata multi-proses (SQLite single-writer); yang diuji hanya perilaku double-submit berurutan.
- Test browser end-to-end (Selenium/Playwright) — UI diverifikasi lewat render template.
