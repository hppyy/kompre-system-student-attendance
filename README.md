## Author

**Akun pemilik repository:** `hppyy`

Nama: Happy Sefia
NPM: 2371020077
kelompok: 10

Repository: [hppyy/kompre-system-student-attendance](https://github.com/hppyy/kompre-system-student-attendance)

# Buku Absen Sekolah — Student Attendance Management System

Aplikasi berbasis web untuk mengelola kelas/rombel, siswa sekolah, absensi harian,
riwayat kehadiran, rekap, dan laporan periode. Proyek pembelajaran ini menggunakan
Python, Flask, SQLite, REST API JSON, HTML/CSS/JavaScript vanilla, pytest, Git, dan Docker.

- **Lingkup:** siswa sekolah, misalnya kelas VII-A, VIII-B, atau X-1.
- **UI:** bahasa Indonesia, multi-halaman, dengan layout desktop dan mobile.
- **Penggunaan:** pembelajaran dan demo lokal oleh operator; bukan layanan produksi multi-pengguna.

## Deskripsi

Operator menyiapkan kelas, mendaftarkan siswa ke kelasnya, kemudian mencatat
kehadiran untuk tanggal tertentu. Sistem mendukung tepat empat status:
**hadir, izin, sakit, dan alpa**. Satu siswa hanya memiliki satu catatan per tanggal.
Koreksi memperbarui catatan yang sama, bukan membuat duplikat.

Halaman dibentuk oleh Flask dan template Jinja. JavaScript memakai Fetch API
untuk aksi tambah, ubah status aktif, hapus, dan simpan absensi. Pembukaan halaman
dan filter GET menggunakan HTML hasil render server, sehingga tidak semua
pembacaan data muncul sebagai request Fetch/XHR di browser.

## Fitur

- Dashboard jumlah kelas/siswa, ringkasan status, persentase, dan siswa belum tercatat.
- Pengelolaan kelas: daftar, pencarian, detail roster, tambah, aktif/nonaktif, dan hapus sesuai aturan referensi.
- Pengelolaan siswa: daftar, pencarian, filter kelas, profil, tambah, aktif/nonaktif, dan hapus tanpa riwayat.
- NIS opsional dan unik; gender opsional dengan nilai `L` atau `P`.
- Input roster per kelas/tanggal dengan empat status dan catatan opsional.
- Penyimpanan roster atomik: satu entri tidak valid membatalkan seluruh batch.
- Riwayat dengan filter tanggal, kelas, siswa, dan status.
- Rekap per siswa/status serta laporan mingguan, bulanan, atau rentang kustom.
- Laporan siap dicetak, dialog konfirmasi khusus, pesan sukses/error, dan panduan alur.
- REST API untuk kelas, siswa, absensi, rekap, laporan, dan dashboard.
- Validasi server, foreign key SQLite, pengujian otomatis, dan Docker dengan volume database.

## Teknologi

| Bagian | Teknologi |
|---|---|
| Bahasa | Python 3.12 |
| Web framework | Flask 3.1.3 |
| Database | SQLite melalui modul standar `sqlite3` |
| Frontend | HTML, CSS, Jinja, JavaScript vanilla, Fetch API |
| Pengujian | pytest 8.4.2, database sementara |
| Container | Docker |
| Versi kode | Git dan GitHub |

Tidak menggunakan ORM, framework frontend, atau proses build Node.js.

## Arsitektur Singkat

```text
Browser
  ├── Halaman HTML → Flask page routes → Services
  └── Fetch API    → Flask API routes  → Services
                                         ↓
                                    Repositories
                                         ↓
                                       SQLite
```

- **Routes:** menerima HTTP, membaca parameter, dan membentuk respons HTML/JSON.
- **Services:** validasi dan aturan bisnis kelas, siswa, absensi, serta laporan.
- **Repositories:** SQL terparameterisasi dan query agregasi.
- **Models:** dataclass entitas domain.
- **Database:** koneksi per konteks aplikasi dengan foreign key aktif.

Rincian: [Arsitektur](docs/architecture.md).

## Struktur Folder

```text
kompre-system-student-attendance/
├── app/
│   ├── __init__.py
│   ├── config.py
│   ├── database.py
│   ├── errors.py
│   ├── schema.sql
│   ├── models/
│   ├── repositories/
│   ├── services/
│   ├── routes/
│   ├── templates/
│   └── static/
│       ├── css/app.css
│       ├── js/app.js
│       └── favicon.svg
├── docs/
├── tests/
├── instance/                 # Database lokal; tidak disimpan di Git
├── .dockerignore
├── .gitignore
├── Dockerfile
├── pytest.ini
├── requirements.txt
├── run.py
└── README.md
```

## Instalasi

### Prasyarat

- Python 3.12 dan Git.
- PowerShell untuk contoh Windows, atau shell Linux/macOS.
- Docker opsional untuk menjalankan aplikasi dalam container.

### Windows PowerShell

```powershell
git clone https://github.com/hppyy/kompre-system-student-attendance.git
cd kompre-system-student-attendance
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m flask --app app init-db
.\.venv\Scripts\python.exe run.py
```

Jika `py` tidak tersedia, gunakan `python` yang menunjuk ke Python 3.12.
Aktivasi virtualenv tidak diperlukan jika executable `.venv` dipanggil langsung.

### Linux/macOS

```bash
git clone https://github.com/hppyy/kompre-system-student-attendance.git
cd kompre-system-student-attendance
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m flask --app app init-db
python run.py
```

## Menjalankan Aplikasi Lokal

Buka **http://127.0.0.1:5000/**. Tekan `Ctrl+C` untuk menghentikan server.
Pada penggunaan berikutnya, cukup jalankan `python run.py` melalui virtualenv.

`init-db` membuat tabel/index pada `instance/attendance.db`; aman dijalankan
ulang karena memakai `IF NOT EXISTS`. Jalankan perintah ini sebelum penggunaan
pertama. Server lokal tidak otomatis menginisialisasi skema saat `run.py` dijalankan.

Untuk lokasi database berbeda, atur environment **sebelum** init-db dan startup:

```powershell
$env:DATABASE = "C:\data\attendance.db"
.\.venv\Scripts\python.exe -m flask --app app init-db
.\.venv\Scripts\python.exe run.py
```

Gunakan path absolut. Konfigurasi lain meliputi `SECRET_KEY` dan `FLASK_DEBUG`.
Debug mati secara default. `.env.example` merupakan referensi konfigurasi;
file `.env` tidak dimuat otomatis.

Health check: **http://127.0.0.1:5000/health**.

## Alur Penggunaan

1. **Kelas:** tambahkan rombel sekolah.
2. **Siswa:** masukkan siswa dan tentukan kelasnya.
3. **Isi absensi:** pilih kelas serta tanggal, klik **Tampilkan roster**, pilih status, lalu **Simpan absensi**.
4. **Riwayat:** pilih filter dan periksa catatan yang sudah tersimpan.
5. **Rekap:** tentukan tanggal mulai/selesai untuk melihat total dan persentase.
6. **Laporan:** pilih periode dan kelas, klik **Tampilkan**, lalu **Cetak**.

Kelas dan siswa cukup disiapkan sekali. Untuk kegiatan harian, langsung gunakan
menu Isi absensi. Untuk koreksi, buka kelas/tanggal yang sama lalu simpan ulang.
Form tambah kelas/siswa dikosongkan setelah sukses; simpan absensi kembali ke
pilihan kelas/tanggal kosong. Jika gagal, isian dipertahankan agar bisa diperbaiki.

## Database

| Tabel | Isi |
|---|---|
| `classes` | Nama rombel unik, status aktif, timestamp |
| `students` | NIS, nama lengkap, gender, kelas, status aktif, timestamp |
| `attendance` | Siswa, snapshot kelas, tanggal, status, catatan, timestamp |

Aturan penting:

- Siswa berada di satu kelas saat ini; siswa aktif harus berada di kelas aktif.
- `UNIQUE(student_id, attendance_date)` mencegah absensi ganda.
- Status dibatasi database dan service ke `hadir`, `izin`, `sakit`, `alpa`.
- `attendance.class_id` mempertahankan konteks kelas saat pencatatan.
- Foreign key memakai `ON DELETE RESTRICT`; riwayat tidak dihapus berantai.
- Tanggal memakai ISO `YYYY-MM-DD`; rentang laporan inklusif.
- Pencatatan tanggal masa depan ditolak, tetapi dashboard boleh membacanya.
- Persentase dihitung dari catatan tersimpan, bukan jumlah hari sekolah.
- NIS opsional tetapi unik, termasuk NIS siswa nonaktif.

Rincian: [Desain database](docs/database.md).

### Hapus, nonaktifkan, dan aktifkan

| Aksi/kondisi | Hasil |
|---|---|
| Nonaktifkan siswa melalui PUT `is_active: false` | Profil/riwayat tetap tersimpan; keluar dari roster aktif |
| Aktifkan siswa melalui PUT `is_active: true` | Kembali aktif jika kelasnya aktif |
| DELETE siswa tanpa riwayat | Hapus permanen, HTTP 200 |
| DELETE siswa dengan riwayat, aktif maupun nonaktif | HTTP 409 `student_has_attendance`; status/riwayat tidak berubah |
| Nonaktifkan/hapus kelas dengan siswa aktif | HTTP 409 `class_not_empty` |
| DELETE kelas yang masih dirujuk siswa nonaktif atau absensi | Kelas dinonaktifkan untuk menjaga referensi |
| DELETE kelas tanpa siswa/riwayat | Hapus permanen |

Centang **Tampilkan nonaktif** untuk melihat atau mengaktifkan kembali siswa.
Aturan siswa terbaru: [Status dan penghapusan siswa](docs/student-lifecycle.md).

## REST API

Base URL lokal: `http://127.0.0.1:5000`. Endpoint `/api` mengembalikan JSON;
halaman antarmuka mengembalikan HTML.

### Daftar endpoint

| Method | URL | Keterangan |
|---|---|---|
| GET, POST | `/api/classes` | Daftar/cari dan tambah kelas |
| GET, PUT, DELETE | `/api/classes/<id>` | Detail, pembaruan parsial, hapus/nonaktif sesuai referensi |
| GET, POST | `/api/students` | Daftar/filter dan tambah siswa |
| GET, PUT, DELETE | `/api/students/<id>` | Detail, pembaruan parsial, hapus tanpa riwayat |
| GET, POST | `/api/attendance` | Riwayat/filter dan pencatatan satu siswa |
| GET, PUT | `/api/attendance/<id>` | Detail dan koreksi absensi |
| POST | `/api/attendance/bulk` | Upsert roster satu kelas/tanggal secara atomik |
| GET | `/api/attendance/recap` | Rekap rentang tanggal |
| GET | `/api/attendance/report` | Laporan mingguan/bulanan/kustom |
| GET | `/api/dashboard` | Ringkasan harian atau rentang |

Tidak ada endpoint DELETE absensi. PUT mendukung pembaruan parsial; field yang
tidak dikirim tidak berubah. Filter query kosong berarti tidak difilter.

### Format respons

Respons sukses mengikuti endpoint, berupa objek atau daftar; tidak memakai
envelope `success/data`. Contoh sukses penghapusan siswa tanpa riwayat:

```json
{"id": 7, "deleted": true}
```

Contoh respons penolakan penghapusan (HTTP 409):

```json
{
  "error": {
    "code": "student_has_attendance",
    "message": "Siswa memiliki riwayat absensi dan tidak dapat dihapus. Gunakan Nonaktifkan untuk mengeluarkannya dari roster aktif."
  }
}
```

Error validasi dapat menyertakan objek `fields` di dalam `error`.

### Contoh membuat kelas

```powershell
$body = @{ class_name = "VII-A" } | ConvertTo-Json
Invoke-RestMethod -Method Post `
  -Uri "http://127.0.0.1:5000/api/classes" `
  -ContentType "application/json" -Body $body
```

Gunakan ID kelas dari respons saat mendaftarkan siswa. Mengirim nama kelas yang
sudah digunakan menghasilkan konflik 409.

### Status HTTP

| Status | Kondisi |
|---|---|
| 200 | Pembacaan, pembaruan, atau penghapusan berhasil |
| 201 | Pencatatan/pembuatan berhasil, termasuk penyimpanan bulk |
| 400 | Input, ID, tanggal, status, atau JSON tidak valid |
| 404 | Resource/route tidak ditemukan |
| 405 | Method tidak didukung |
| 409 | Duplikat atau konflik aturan referensi/riwayat |
| 413 | Body melebihi batas 1 MB |
| 415 | Media type body bukan JSON |
| 500 | Error internal dengan pesan aman |

Kontrak lengkap: [Spesifikasi REST API](docs/api-specification.md).
Untuk penghapusan siswa, gunakan aturan terbaru di bagian lifecycle di atas.

## Penanganan Error

Validasi dilakukan di server. SQL memakai parameter, Jinja melakukan escaping,
dan pesan JavaScript menggunakan `textContent`. Error internal tidak mengirim
traceback atau SQL kepada pengguna. Debugger mati secara default.

Dialog Hapus, Nonaktifkan, dan Aktifkan dibedakan melalui judul, penjelasan,
tombol, serta warna. Error aksi API menampilkan status HTTP dan pesan server.
Penolakan penghapusan siswa dengan riwayat tidak mengubah status siswa tersebut.

## Pengujian

Jalankan dari root proyek:

```powershell
.\.venv\Scripts\python.exe -m pytest -o addopts="" -q
```

Hasil suite terakhir yang teramati pada 3 Desember 2026: **468 passed in 70.87s**.
Hasil tersebut diperoleh setelah perbaikan aturan hapus/nonaktif siswa. Perubahan
JavaScript reset form sesudahnya diperiksa dengan `node --check`, tanpa mengulang
seluruh suite. Angka ini adalah catatan verifikasi, bukan jaminan otomatis untuk
setiap perubahan berikutnya.

Test memakai database sementara, bukan database pengguna. Cakupan meliputi
constraint SQLite, CRUD, validasi, duplikat, referensi kelas, bulk atomik,
filter, batas tanggal, perhitungan rekap, respons API, dan render halaman.

Rincian: [Rencana pengujian](docs/test-plan.md) dan
[Laporan QA Phase 11](docs/qa-report-phase-11.md).

## Docker

### Build image

```powershell
docker build -t student-attendance-system .
```

### Jalankan dengan penyimpanan persisten

```powershell
docker volume create attendance_data
docker run -d --name attendance -p 5000:5000 `
  -v attendance_data:/app/instance student-attendance-system
```

Buka **http://127.0.0.1:5000/**. Hentikan server lokal terlebih dahulu jika
memakai port yang sama. Container menjalankan `init-db` sebelum startup.

```powershell
docker inspect --format "{{.State.Health.Status}}" attendance
docker logs attendance
docker stop attendance
docker rm attendance
```

Menghapus container tidak menghapus named volume `attendance_data`. SQLite berada
di `/app/instance/attendance.db`. Image memakai Python 3.12 slim dan user non-root
`appuser`, dengan healthcheck `/health`. Jalankan satu container per volume.

Build/smoke Docker pernah diverifikasi pada fase Docker; image perlu dibangun
ulang untuk membawa perubahan terbaru. Repository ini menyediakan Dockerfile,
bukan konfigurasi Docker Compose. Container memakai Flask development server.

## Tampilan Aplikasi

| Halaman | Route |
|---|---|
| Dashboard | `/` |
| Kelas dan detail roster | `/classes`, `/classes/<id>` |
| Siswa dan profil | `/students`, `/students/<id>` |
| Isi absensi | `/attendance` |
| Riwayat | `/attendance/history` |
| Rekap | `/recap` |
| Laporan dan cetak | `/report` |

Identitas visual memakai kertas hangat, tinta hijau gelap, serta aksen merah.
Menu dan form menyesuaikan lebar layar. Tabel lebar digeser di dalam kotaknya;
roster input absensi menjadi susunan vertikal pada mobile.

## Troubleshooting

### Flask tidak ditemukan

Instal dependency dan jalankan aplikasi dengan Python dari virtualenv, bukan
interpreter lain:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run.py
```

### Error tabel tidak ditemukan

Jalankan `python -m flask --app app init-db` dengan virtualenv dan nilai
`DATABASE` yang sama seperti server.

### Tampilan lama atau navbar tidak sesuai

Tekan **Ctrl + Shift + R**. Pastikan server dijalankan dari repository ini.
Setelah perubahan kode Python, hentikan server dengan `Ctrl+C`, lalu jalankan
ulang. Template otomatis dimuat ulang, tetapi perubahan service Python tetap
memerlukan restart server saat code reloader tidak aktif.

### Respons REST API tidak muncul di Fetch/XHR

Pembukaan halaman menggunakan HTML hasil render Flask. Untuk melihat request API,
buka F12 → Network → centang **Keep log / Preserve log** → Fetch/XHR, kemudian
lakukan aksi simpan. Klik request `/api/...` lalu tab **Response**.

GET tanpa perubahan data dapat dicoba dari Console:

```javascript
fetch('/api/dashboard').then(response => response.json()).then(console.log);
```

### Siswa tidak hilang setelah dinonaktifkan

Nonaktif bukan hapus. Jika filter **Tampilkan nonaktif** dicentang, profil tetap
terlihat. Siswa dengan riwayat tidak boleh dihapus; DELETE menghasilkan 409.

### Port 5000 sudah digunakan

Hentikan server sebelumnya atau gunakan port alternatif:

```powershell
.\.venv\Scripts\python.exe -m flask --app app run --port 5050
```

Akses `http://127.0.0.1:5050/`.

### Data Docker tidak persisten

Pastikan volume dipasang pada `/app/instance`. Jangan menghapus volume jika ingin
mempertahankan data. Untuk backup sederhana, hentikan container, salin database
dengan `docker cp`, lalu jalankan kembali container.

## Dokumentasi

- [Desain dan requirement](docs/phase-1-design.md)
- [Arsitektur](docs/architecture.md)
- [Database](docs/database.md)
- [Spesifikasi API](docs/api-specification.md)
- [Aturan siswa terbaru](docs/student-lifecycle.md)
- [Rencana pengujian](docs/test-plan.md)
- [Laporan QA Phase 11](docs/qa-report-phase-11.md)
- [Catatan implementasi](docs/implementation-notes.md)
- [Jejak fase](docs/phase-log.md)
- [Panduan presentasi](docs/PANDUAN-PRESENTASI.md)

Dokumen perencanaan dan laporan fase mencatat keadaan pada fase tersebut.
Perubahan lifecycle siswa terbaru dijelaskan pada `docs/student-lifecycle.md`.

## Batasan

- Untuk pembelajaran lokal; tanpa autentikasi, otorisasi, atau multi-role.
- Tidak ada pagination, NISN, tahun ajaran, sesi absensi, atau riwayat kenaikan kelas.
- Tidak ada endpoint hapus absensi; koreksi dilakukan dengan pembaruan.
- Belum ada mekanisme migrasi skema atau backup otomatis.
- Nama kelas dan NIS unik secara global, termasuk data nonaktif.
- SQLite memiliki keterbatasan penulis bersamaan; bukan sistem terdistribusi.
- Docker menjalankan development server; deployment produksi membutuhkan rancangan tambahan.
- Review independen melalui subagent sebelumnya terblokir; jangan menganggap audit inline sebagai review independen.
