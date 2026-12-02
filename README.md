# Student Attendance Management System — School Students (Siswa)

Aplikasi web manajemen absensi **siswa sekolah** (VII-A, VIII-B, X-1) — **bukan** mahasiswa. Tidak ada NIM, fakultas, program studi, atau KRS.

Repository: <https://github.com/hppyy/kompre-system-student-attendance>

## Teknologi

Python 3.12 · Flask · SQLite · HTML/CSS/vanilla JS · REST API (JSON) · pytest · Docker

## Status proyek

| Phase | Status |
|---|---|
| 1 — Analysis and Planning | **Selesai, disetujui owner** |
| 2 — Project Setup | **Selesai** — skeleton Flask, health check, test runner |
| 3 — Database and Domain Models | **Selesai** — koneksi SQLite, skema, entity, test constraint |
| 4 — Repositories and Core Services | **Selesai** — repository, service absensi/rekap, error envelope |
| 5 — Class and Student Management | **Selesai** — service + API + halaman kelas & siswa |
| 6 — Attendance Recording | **Selesai** — roster upsert, riwayat, halaman absensi |
| 7 — Dashboard and Frontend Integration | **Selesai** — dashboard, daftar belum tercatat, navigasi & CSS responsif |
| 8 — Recap and Period Reports | **Selesai** — rekap per siswa/kelas/status, laporan periode, halaman cetak |
| 9 — REST API Completion | **Selesai** — audit 18 endpoint, filter kosong, pesan error Indonesia, test kontrak |
| 10 — Error Handling and Security Basics | **Selesai** — handler 500, audit SQL/input, escaping, debug mati default |
| 11 — Automated Testing and QA | **Selesai** — 454 test lulus, QA black-box 168/168, temuan dokumentasi diperbaiki |
| 12 — Docker | **Selesai** — image non-root, healthcheck, volume SQLite, build & smoke terverifikasi |
| 13 — Git, Documentation, and Presentation | **Selesai** — arsitektur/database/panduan presentasi, audit Git |
| 14 — Final Audit and Handover | Belum dimulai |

## Dokumentasi

**Perencanaan (Phase 1):**

- `docs/phase-1-design.md` — requirement, keputusan desain, arsitektur, class design, ERD/DDL, aturan bisnis, page map.
- `docs/architecture.md` — arsitektur aktual: layer, komponen, alur request, transaksi, keamanan, runtime, limitasi.
- `docs/database.md` — skema aktual, data dictionary, constraint, invariant, kebijakan hapus, backup/persistensi.
- `docs/api-specification.md` — kontrak endpoint, error envelope, tabel validasi, contoh response.
- `docs/test-plan.md` - rencana test awal, realisasi per Phase 13, fixture, dan defect yang paling mungkin lolos.

**Pelaksanaan:**

- `docs/phase-log.md` — jejak per phase: yang dibangun, file, perintah verifikasi, hasil test nyata, deviasi.
- `docs/implementation-notes.md` — keputusan yang **berubah** setelah Phase 1 (D13–D25), lengkap dengan alasan dan bukti test.
- `docs/qa-report-phase-11.md` — metode, cakupan, hasil (168/168), batas, dan temuan QA black-box.

**Presentasi:**

- `docs/PANDUAN-PRESENTASI.md` — naskah, demo langkah demi langkah, Q&A, bukti test, fallback, dan checklist.

Dokumen perencanaan dipertahankan sebagai catatan sejarah. Bila berbeda dengan kode, `implementation-notes.md` adalah rujukan yang berlaku.

## Keputusan desain utama

- Siswa sekolah dengan **NIS** opsional & unik; tanpa NISN.
- **Gender** opsional dengan nilai terkontrol `L`/`P`.
- Tanpa tahun ajaran; `class_name` unik global.
- Satu absensi per siswa per hari (`UNIQUE student_id, attendance_date`).
- Status absensi tepat empat: `hadir`, `izin`, `sakit`, `alpa`.
- `attendance.class_id` adalah snapshot kelas saat absensi dicatat.
- Soft deactivate + `ON DELETE RESTRICT`; hard delete hanya bila tanpa histori.
- Tanpa autentikasi (aplikasi operator tunggal) — limitasi yang diterima.

## Struktur proyek

```text
app/
├── __init__.py      app factory
├── config.py        konfigurasi + TestConfig
├── database.py      koneksi SQLite, FK pragma, init_db
├── schema.sql       DDL
├── errors.py        ApiError + validasi input + JSON error handler
├── models/          dataclass entity
├── repositories/    akses SQL (classes, students, attendance)
├── services/        aturan bisnis (kelas, siswa, absensi, rekap/laporan)
├── routes/          blueprint halaman + API
├── templates/       layout dan halaman (dashboard, kelas, siswa, absensi, rekap, laporan)
└── static/          CSS (termasuk aturan cetak) dan JavaScript
tests/               suite pytest (24 file)
docs/                desain, arsitektur, database, API, test, QA, panduan presentasi
Dockerfile
.dockerignore
```

## Halaman yang tersedia

| Route | Isi |
|---|---|
| `/` | dashboard: kartu kelas/siswa, ringkasan 4 status + persentase, siswa belum tercatat |
| `/classes` | daftar kelas, pencarian, tambah, aktif/nonaktif, hapus |
| `/classes/<id>` | detail kelas + roster siswa |
| `/students` | daftar siswa, filter kelas, pencarian, tambah |
| `/students/<id>` | profil siswa + ringkasan absensi |
| `/attendance` | input absensi harian per kelas (roster 4 status + catatan) |
| `/attendance/history` | riwayat absensi dengan filter tanggal/kelas/siswa/status |
| `/recap` | rekap per status dan per siswa untuk rentang tanggal, filter kelas/siswa |
| `/report` | laporan periode mingguan/bulanan/kustom, tabel per kelas, siap dicetak |

Form memakai `fetch()` ke REST API sehingga validasi hanya ada di service.

## REST API

**18 endpoint** berprefix `/api`: kelas (5), siswa (5), absensi (7, tanpa DELETE), dashboard (1). Kontrak lengkap ada di `docs/api-specification.md`.

Semua error memakai envelope yang sama; `code` berbahasa Inggris agar stabil untuk klien, `message` berbahasa Indonesia:

```json
{ "error": { "code": "not_found", "message": "Alamat yang diminta tidak ditemukan." } }
```

Aturan yang berlaku di seluruh endpoint:

- Body wajib `Content-Type: application/json` → selain itu **415**; JSON rusak → **400**.
- Update parsial: field yang tidak dikirim tidak berubah, `{}` valid, dan `null` mengosongkan field nullable.
- Filter query kosong (`?class_id=`) berarti "tidak difilter", bukan nilai kosong yang error.
- Id path dimulai dari 1; id `0` → **400**, segmen non-numerik → **404**.
- List tanpa pagination; riwayat absensi terurut kronologis (`attendance_date`, lalu `id`).
- Koreksi absensi memakai PUT; `DELETE /api/attendance/<id>` sengaja tidak disediakan (**405**).

## Rekap dan laporan periode

`GET /api/attendance/recap` menerima `start_date` + `end_date` (wajib) dan filter opsional `class_id`/`student_id`. Response selalu memuat keempat status (zero-filled), `total`, `percentage`, dan `by_student`.

`GET /api/attendance/report` menerima `period` (`weekly` | `monthly` | `custom`), `date` untuk periode relatif, atau `start_date` + `end_date` untuk `custom`, plus `class_id` opsional.

- `weekly` — Senin sampai Minggu pada minggu yang memuat `date`.
- `monthly` — tanggal 1 sampai akhir bulan, termasuk Februari kabisat.
- `custom` — rentang yang diberikan, inklusif.

Rentang selalu inklusif: `2026-11-02` sampai `2026-11-02` adalah satu hari. Laporan dikelompokkan memakai `attendance.class_id` (snapshot), sehingga siswa yang pindah kelas tidak memindahkan absensi lamanya. Halaman `/report` punya tombol cetak; `@media print` menyembunyikan navigasi, form, dan pesan flash.

Nilai query kosong dari form (`?class_id=`, `?date=`) dianggap "tidak difilter". Filter id non-numerik ditolak **400**, bukan diam-diam menghasilkan daftar kosong.

## Dashboard

`GET /api/dashboard` dan halaman `/` menerima salah satu dari:

- `date` — ringkasan satu hari;
- `start_date` + `end_date` — ringkasan rentang inklusif;
- tanpa parameter — hari ini.

`date` dan rentang tidak boleh dicampur → **400**. Tanggal masa depan **boleh dibaca** di dashboard (hanya menampilkan nol), sedangkan pencatatan absensi tetap menolaknya.

`unrecorded_students` dan angka `unrecorded` berasal dari satu query yang sama (`NOT EXISTS`), sehingga jumlah dan daftar tidak mungkin berbeda. Pada mode rentang, keduanya bernilai `[]`/`null` karena "belum tercatat" tidak punya satu acuan hari.

## Pencatatan absensi

`POST /api/attendance/bulk` menyimpan roster satu kelas untuk satu tanggal sebagai **upsert**:

- record baru → di-insert (`created`)
- siswa+tanggal yang sudah ada → diperbarui di tempat, `id` dan `created_at` tetap (`updated`)

Seluruh batch berjalan dalam satu transaksi. Satu entri tidak valid membatalkan semuanya, sehingga roster tidak pernah tersimpan setengah. Koreksi satu record memakai `PUT /api/attendance/<id>`; endpoint hapus absensi sengaja tidak disediakan.

## Kebijakan hapus

| Kondisi | Hasil |
|---|---|
| Kelas masih punya siswa aktif | **409** `class_not_empty` |
| Kelas/siswa punya histori absensi | **deactivate** (`is_active = 0`) |
| Tanpa histori | **hard delete** |

Riwayat absensi tidak pernah hilang: baris yang dirujuk dilindungi `ON DELETE RESTRICT`.

## Lapisan

- **routes** — hanya parse request, panggil service, format response.
- **services** — seluruh aturan bisnis: status, duplikat, kecocokan kelas, rentang tanggal, persentase.
- **repositories** — seluruh SQL, termasuk query agregat rekap.
- **models** — dataclass entity tanpa query maupun validasi.

## Keamanan

- SQL selalu memakai parameter `?`. F-string hanya menyusun nama kolom dari whitelist tetap (`status`, daftar kolom UPDATE) dan potongan agregat statis — tidak pernah dari input klien.
- Semua nilai divalidasi di service sebelum menyentuh database: tipe, panjang, status, gender, tanggal, keberadaan dan keaktifan relasi.
- Field yang dikelola server (`id`, `created_at`, `updated_at`, `is_active` saat create) tidak bisa ditimpa lewat payload.
- Jinja autoescape aktif dan tidak ada filter `|safe`; JavaScript memakai `textContent` untuk pesan, bukan `innerHTML`.
- Body lebih dari **1 MB** → **413**; `Content-Type` bukan JSON → **415**; JSON rusak → **400**.
- Error tak terduga → **500** `internal_error` dengan pesan generik tanpa stack trace. Detail hanya masuk log server. Diuji dengan `TESTING=False`.
- Werkzeug debugger **mati secara default**. Hanya menyala bila `FLASK_DEBUG=1` dan hanya untuk development; konsol interaktif debugger tidak boleh terbuka di lingkungan nyata.
- Tidak ada secret di repository. `.env`, `instance/`, dan `.opencode/` di-ignore; `.env.example` hanya berisi placeholder.

Limitasi keamanan yang diterima: tanpa autentikasi/otorisasi dan tanpa rate limiting, sehingga siapa pun yang bisa menjangkau server dapat membaca dan menulis data. Aplikasi ini alat operator tunggal di jaringan lokal, bukan layanan publik. Flask development server juga bukan server produksi.

Konfigurasi agent OpenCode (`.opencode/`) bersifat lokal dan tidak di-commit ke repository.

## Menjalankan (setelah Phase 2)

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m flask --app app init-db
python -m flask --app app run
```

Health check: <http://127.0.0.1:5000/health> → `{"status": "ok", "service": "student-attendance"}`

Perintah `init-db` membuat `instance/attendance.db` beserta tabel dan index. Perintah ini aman dijalankan berulang karena semua statement memakai `IF NOT EXISTS`.

Konfigurasi dibaca dari environment variable. `.env.example` adalah daftar nilainya; file itu **tidak** dibaca otomatis karena `python-dotenv` tidak dipakai, jadi set variabelnya langsung di shell. File `.env` dan database lokal sudah dikecualikan di `.gitignore`.

`python run.py` menyalakan server development di port 5000 dengan debug **mati**. Set `FLASK_DEBUG=1` hanya bila memang ingin Werkzeug debugger (development). Untuk `flask --app app run`, flag `--debug`/`FLASK_DEBUG` berlaku sama.

## Docker

Build image:

```bash
docker build -t student-attendance-system .
```

Jalankan dengan **named volume** agar database SQLite bertahan:

```bash
docker volume create attendance_data
docker run -d --name attendance -p 5000:5000 -v attendance_data:/app/instance -e SECRET_KEY=ganti-di-lingkungan-nyata student-attendance-system
```

Health check: <http://127.0.0.1:5000/health>. Container memakai healthcheck internal ke `/health`; status bisa dilihat dengan `docker inspect --format "{{.State.Health.Status}}" attendance`.

**Cara kerja image:**

- Base `python:3.12-slim`, dependency dari `requirements.txt`, aplikasi disalin dari `app/`.
- Perintah start (`CMD`) menjalankan `flask --app app init-db` (idempoten) sebelum server; skema dibuat di volume saat start pertama.
- Berjalan sebagai user non-root `appuser` (UID 10001), bukan root.
- `SECRET_KEY` dan `DATABASE` dibaca dari environment. Tidak ada secret, `.env`, database lokal, test, atau dokumen yang masuk image (lihat `.dockerignore`).
- `DATABASE` default di container: `/app/instance/attendance.db`.

**Persistensi SQLite:**

- File database berada di `/app/instance/attendance.db`, di belakang named volume `attendance_data`.
- Data bertahan saat container di-`restart`, di-`stop`/`start`, bahkan dihapus dengan `docker rm`; volume tetap ada sampai dihapus eksplisit dengan `docker volume rm attendance_data`.
- Backup konsisten saat container berhenti: `docker stop attendance`, lalu `docker cp attendance:/app/instance/attendance.db ./attendance-backup.db`, lalu `docker start attendance`. Menyalin file saat server aktif berisiko mendapat snapshot SQLite yang tidak konsisten.
- Jalankan **satu** container per volume. SQLite mengizinkan satu penulis; jangan menjalankan beberapa replika terhadap volume yang sama.

**Batasan:** image menjalankan Flask development server (gunicorn/waitress bukan dependency yang disetujui), jadi cocok untuk demo dan jaringan lokal, bukan produksi. Untuk produksi, tambahkan WSGI server yang disetujui dan HTTPS di depannya.

## Menjalankan test

```bash
python -m pytest
```

Per akhir Phase 13: **454 test, semuanya lulus**, ditambah QA black-box **168/168** pada server asli dan smoke container Docker (lihat `docs/qa-report-phase-11.md` dan `docs/phase-log.md`). Untuk melihat baris ringkasan jumlah test, gunakan `python -m pytest -o addopts="" -q` - tanpa override itu, `addopts` di `pytest.ini` membuat output `-qq` dan menyembunyikan ringkasan.

## Limitasi yang diterima

Tanpa autentikasi/role; tanpa endpoint hapus absensi (koreksi via PUT); `class_name` dan `nis` unik global termasuk record nonaktif; tanpa pagination; tanpa NISN, tahun ajaran, dan riwayat kenaikan kelas. Docker memakai Flask development server dan SQLite satu penulis, bukan deployment produksi.
