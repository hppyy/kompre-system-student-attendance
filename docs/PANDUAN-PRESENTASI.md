# Panduan Presentasi - School Student Attendance Management System

**Untuk:** presentasi komprehensif proyek akademik
**Status:** Phase 13, disusun dari implementasi dan hasil test yang benar-benar dijalankan
**Cakupan:** siswa sekolah (VII-A, VIII-B, X-1) - **bukan** mahasiswa. Tidak ada NIM, fakultas, program studi, atau KRS.

> Dokumen ini **tidak memuat screenshot**. Semua tampilan yang disebut harus diperlihatkan langsung dari aplikasi yang berjalan. Angka test dan Docker berasal dari eksekusi nyata yang tercatat di `docs/phase-log.md`; jangan mengarang hasil baru.

---

## 1. Satu halaman yang wajib dihafal

| Pertanyaan | Jawaban singkat |
|---|---|
| Masalah apa yang diselesaikan? | Mencatat absensi harian siswa sekolah, riwayat, rekap, dan laporan periode dengan empat status: `hadir`, `izin`, `sakit`, `alpa`. |
| Stack? | Python 3.12, Flask, SQLite, HTML/CSS/vanilla JS, REST JSON, pytest, Docker. |
| Arsitektur? | Route tipis → service (aturan bisnis) → repository (SQL) → SQLite; entity dataclass hanya data. |
| Tabel? | `classes`, `students`, `attendance`; FK `ON DELETE RESTRICT`; satu absensi per siswa per hari. |
| Snapshot? | `attendance.class_id` menyimpan kelas saat absensi dicatat, sehingga pindah kelas tidak mengubah sejarah. |
| Endpoint? | 18 endpoint `/api`: kelas 5, siswa 5, absensi 7 (tanpa DELETE), dashboard 1. |
| Test? | **454 test / 24 file lulus**, QA black-box **168/168**, build + smoke Docker berhasil. |
| Limitasi utama? | Tanpa login/role, SQLite satu penulis, Flask development server, tanpa NISN/tahun ajaran/riwayat kenaikan kelas. |

Kalimat pembuka yang disarankan:

> "Saya membangun aplikasi absensi untuk **siswa sekolah**, bukan mahasiswa. Fokusnya satu alur yang utuh: kelola kelas dan siswa, catat absensi harian, jaga riwayat, lalu hasilkan rekap dan laporan. Saya akan menunjukkan implementasi, invariant yang dijaga, dan bukti pengujiannya."

---

## 2. Persiapan sebelum presentasi

### 2.1 Perangkat dan dependensi

Dari root repository:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -o addopts="" -q
```

Hasil yang harus terlihat: **454 passed**. Jika jumlahnya berbeda, jangan mengklaim 454; periksa perubahan kode atau environment.

### 2.2 Database demo terpisah

Gunakan database demo, **jangan** memakai `instance/attendance.db` yang berisi data pengembangan.

```powershell
$env:DATABASE = "$PWD\instance\demo-presentasi.db"
$env:FLASK_DEBUG = "0"
.\.venv\Scripts\python.exe -m flask --app app init-db
.\.venv\Scripts\python.exe run.py
```

Buka <http://127.0.0.1:5000>. Health check: <http://127.0.0.1:5000/health>.

Untuk memulai demo dari nol, hentikan server lalu hapus **hanya** file demo:

```powershell
Remove-Item .\instance\demo-presentasi.db
```

**Jangan** menghapus `instance/attendance.db`, karena itu database pengembangan, bukan database demo.

### 2.3 Jika port 5000 dipakai

```powershell
$env:DATABASE = "$PWD\instance\demo-presentasi.db"
.\.venv\Scripts\python.exe -m flask --app app run --port 5001
```

Ganti URL demo menjadi port 5001.

### 2.4 Docker (opsional)

Jika waktu memungkinkan dan Docker tersedia:

```bash
docker build -t student-attendance-system .
docker volume create attendance_data
docker run -d --name attendance -p 5000:5000 -v attendance_data:/app/instance -e SECRET_KEY=ganti-di-lingkungan-nyata student-attendance-system
```

Jangan mengklaim Docker berjalan bila Docker tidak tersedia. Bukti Phase 12 boleh disebut sebagai hasil verifikasi sebelumnya, bukan demo live.

### 2.5 Tab yang disiapkan

1. `/` - dashboard
2. `/classes` - kelas
3. `/students` - siswa
4. `/attendance` - input absensi
5. `/attendance/history` - riwayat
6. `/recap` - rekap
7. `/report` - laporan
8. Editor kode: `app/schema.sql`, `app/services/attendance_service.py`, `tests/test_schema.py`

---

## 3. Alokasi waktu (20 menit)

| Menit | Bagian | Isi |
|---|---|---|
| 0-2 | Pembukaan | masalah, scope siswa sekolah, tujuan demo |
| 2-5 | Arsitektur | alur request, layer, OOP composition |
| 5-8 | Database dan aturan | ERD, constraint, snapshot, soft deactivate |
| 8-16 | Demo langsung | kelas → siswa → absensi → riwayat → dashboard → rekap → laporan |
| 16-18 | Keamanan dan test | validasi, error, 454 test, QA, Docker |
| 18-20 | Penutup dan Q&A | limitasi, rencana produksi, pertanyaan |

Untuk presentasi 10-15 menit: lewati Docker live dan satu bagian rekap, tetapi tetap sebutkan hasil test. Jangan mempercepat demo dengan mengorbankan penjelasan invariant.

---

## 4. Naskah dan alur presentasi

### 4.1 Pembukaan (2 menit)

Poin yang disampaikan:

1. Ini sistem **siswa sekolah**, contoh kelas VII-A/VIII-B/X-1.
2. Empat status: `hadir`, `izin`, `sakit`, `alpa`.
3. Satu record per siswa per hari.
4. Tujuan: alur operator dari data master sampai laporan, dengan histori yang tidak hilang.

Jangan mulai dengan daftar teknologi. Mulai dari masalah dan alur kerja.

### 4.2 Arsitektur (3 menit)

Tunjukkan `docs/architecture.md` atau diagram:

```text
Browser → Flask routes → services → repositories → SQLite
```

Jelaskan:

- Route hanya parse request dan format response.
- Service memegang aturan bisnis: status, duplikat, kecocokan kelas, tanggal, rekap.
- Repository memegang seluruh SQL dengan parameter `?`.
- Entity (`SchoolClass`, `Student`, `Attendance`) adalah dataclass beku tanpa query/validasi.
- Satu koneksi SQLite per request; FK diaktifkan di setiap koneksi; koneksi ditutup saat teardown.
- Form memakai `fetch()` ke API, sehingga validasi tetap di server, bukan diduplikasi di JavaScript.

Jika ditanya OOP/inheritance: jelaskan bahwa proyek memakai **composition**, bukan inheritance. Tidak ada hierarki domain yang membutuhkan polymorphism. OOP terlihat dari enkapsulasi koneksi dan tanggung jawab, bukan dari banyak class turunan.

### 4.3 Database dan invariant (3 menit)

Tunjukkan `app/schema.sql`:

- `classes.class_name` unik global.
- `students.nis` unik parsial (hanya bila tidak NULL); `gender` hanya `L`/`P`.
- `attendance.status` di-`CHECK` tepat empat nilai.
- `UNIQUE (student_id, attendance_date)`.
- Semua FK `ON DELETE RESTRICT`.
- `attendance.class_id` adalah snapshot.

Tekankan pertahanan duplikat berlapis: service memeriksa, database constraint menjamin, `IntegrityError` menjadi **409**.

### 4.4 Demo (8 menit)

Langkah rinci ada di bagian 5. Saat demo, ucapkan **apa yang sedang dibuktikan**, bukan sekadar "klik ini":

- "Saya tambah kelas; nama duplikat akan ditolak."
- "Saya simpan roster; ini upsert, bukan insert yang membuat duplikat."
- "Saya koreksi status; record yang sama diperbarui, bukan ditambah."
- "Saya pindah kelas lewat API; histori lama tetap menunjuk kelas lama."

### 4.5 Test, keamanan, dan Docker (2 menit)

- 454 test, 24 file; test memakai database temporer per test.
- QA black-box 168/168 pada server asli.
- SQL selalu parameterized; XSS diuji; mass assignment diuji; debug mati secara default; error API tidak membocorkan stack trace.
- Docker: image non-root, healthcheck, named volume; data bertahan setelah restart dan penggantian container.

### 4.6 Penutup (1-2 menit)

Sampaikan dengan jujur:

- Sistem ini alat operator tunggal di jaringan lokal.
- Belum ada autentikasi/HTTPS/WSGI produksi.
- SQLite single-writer.
- Langkah produksi: auth/role, WSGI server, HTTPS, backup rutin, migration framework.
- Yang sudah terbukti: alur utama, invariant, test, QA, dan Docker.

---

## 5. Demo langkah demi langkah

Gunakan tanggal **hari ini** (atau tanggal lampau), karena pencatatan absensi menolak tanggal masa depan. Data contoh di bawah cukup kecil agar cepat.

### Langkah 0 - Kondisi awal

Buka `/`. Jika database demo baru:

- Kelas aktif **0**
- Siswa aktif **0**
- Absensi tercatat **0**
- Belum tercatat **0**

Sebutkan bahwa dashboard dihitung dari database, bukan angka statis.

### Langkah 1 - Tambah kelas

Buka `/classes`.

1. Isi "Nama Kelas": `VII-A` → Simpan.
2. Isi `VIII-B` → Simpan.
3. Coba isi `VII-A` lagi → harus muncul pesan error duplikat (409), bukan baris baru.

Yang harus terlihat: dua baris kelas dengan status **Aktif** dan jumlah siswa aktif 0.

### Langkah 2 - Tambah siswa

Buka `/students`.

Tambahkan:

| NIS | Nama lengkap | Gender | Kelas |
|---|---|---|---|
| `2026001` | Ayu Lestari | P | VII-A |
| (kosong) | Budi Santoso | L | VII-A |
| `2026002` | Citra Dewi | P | VIII-B |

Poin yang dibuktikan:

- NIS opsional: Budi tidak punya NIS.
- NIS unik: coba `2026001` lagi → error 409.
- Kelas harus aktif dan ada.

Buka `/classes` lagi: VII-A menampilkan 2 siswa aktif, VIII-B 1 siswa aktif.

### Langkah 3 - Catat absensi VII-A

Buka `/attendance`, pilih kelas `VII-A` dan tanggal hari ini, klik **Tampilkan roster**.

Isi:

- Ayu Lestari → `hadir`, catatan `Hadir tepat waktu`
- Budi Santoso → `alpa`, catatan `Tanpa keterangan`
- Citra tidak ada di roster karena kelas berbeda.

Klik **Simpan absensi**. Pesan yang harus muncul:

```text
Tersimpan: 2 (baru 2, diperbarui 0).
```

Buka `/attendance/history`, filter kelas VII-A dan tanggal hari ini: dua record.

### Langkah 4 - Simpan ulang (upsert, bukan duplikat)

Kembali ke `/attendance`, kelas VII-A, tanggal yang sama. Roster menampilkan status tersimpan.

Ubah Budi menjadi `sakit`, biarkan Ayu tetap `hadir` (atau hanya pilih Budi), lalu simpan.

Pesan yang harus muncul kurang lebih:

```text
Tersimpan: ... (baru 0, diperbarui ...).
```

Yang dibuktikan:

- Record siswa+tanggal yang sama diperbarui di tempat.
- Tidak ada baris kedua.
- `id` dan `created_at` tetap; `updated_at` berubah.

### Langkah 5 - Riwayat dan koreksi

Buka `/attendance/history`:

- Filter kelas VII-A → dua record.
- Filter status `sakit` → hanya Budi.
- Filter tanggal/rentang → batas inklusif.
- Urutan kronologis (`attendance_date`, lalu `id`).

Jelaskan: koreksi tidak menghapus record. Tidak ada tombol hapus absensi; API `DELETE` mengembalikan 405.

### Langkah 6 - Dashboard

Buka `/`, isi **Tanggal** = hari ini, klik Tampilkan.

Yang harus terlihat:

- Kelas aktif 2 dari 2.
- Siswa aktif 3 dari 3.
- Absensi tercatat 2.
- Belum tercatat 1 (Citra, kelas VIII-B).
- Status: `hadir` 1, `sakit` 1, `izin` 0, `alpa` 0.

Jelaskan: daftar "belum tercatat" dan angkanya berasal dari satu query `NOT EXISTS`, jadi tidak mungkin berbeda.

Coba juga rentang tanggal: kolom "Belum tercatat" berisi `-` karena tidak punya satu acuan hari.

### Langkah 7 - Rekap

Buka `/recap`, pilih rentang hari ini sampai hari ini (atau awal bulan sampai hari ini), tanpa filter kelas.

Yang harus terlihat:

- Total 2.
- `hadir` 1, `sakit` 1, `izin` 0, `alpa` 0.
- Persentase konsisten (50% dan 50% bila total 2).
- Rekap per siswa Ayu dan Budi masing-masing total 1.

Filter kelas VII-A → angka tetap 2. Filter kelas VIII-B → total 0.

### Langkah 8 - Laporan periode dan cetak

Buka `/report`:

1. Pilih `Bulanan`, tanggal acuan hari ini → total bulan berjalan = 2.
2. Pilih `Mingguan` → rentang Senin-Minggu yang memuat hari ini.
3. Pilih `Kustom`, isi tanggal awal dan akhir yang sama → satu hari, inklusif.
4. Klik **Cetak** → dialog print browser; navigasi dan form disembunyikan oleh CSS cetak.

Jelaskan: laporan per kelas memakai `attendance.class_id` (snapshot), sehingga siswa yang pindah kelas tidak memindahkan absensi lama.

### Langkah 9 - Aturan hapus (pilih salah satu, jangan merusak demo)

**Opsi A - kelas masih berisi siswa aktif:**

Di `/classes`, klik **Hapus** pada VII-A, konfirmasi. Harus muncul pesan:

> Kelas masih memiliki siswa aktif. Pindahkan atau nonaktifkan siswa terlebih dahulu.

Ini membuktikan **409** `class_not_empty` dan mencegah roster menggantung.

**Opsi B - siswa punya histori:**

Di `/students`, klik **Hapus** pada Ayu, konfirmasi. Siswa menjadi **Nonaktif**, bukan terhapus. Centang "Tampilkan nonaktif" untuk melihatnya; buka detail/riwayat untuk membuktikan absensi lama tetap ada.

Jangan menghapus kelas/siswa yang akan dipakai langkah berikutnya. Lakukan di akhir.

### Langkah 10 - Bukti API (opsional, 1 menit)

Dari PowerShell:

```powershell
Invoke-RestMethod "http://127.0.0.1:5000/api/dashboard?date=$(Get-Date -Format yyyy-MM-dd)" |
  ConvertTo-Json -Depth 5
```

atau:

```powershell
$today = Get-Date -Format yyyy-MM-dd
Invoke-RestMethod "http://127.0.0.1:5000/api/attendance/recap?start_date=$today&end_date=$today" |
  ConvertTo-Json -Depth 5
```

Tunjukkan response JSON dan envelope error. Untuk error, jelaskan tanpa harus memicu:

- `DELETE /api/attendance/1` → 405.
- Body bukan JSON → 415.
- Duplikat absensi → 409.
- Id tidak ada → 404.
- Validasi → 400 dengan `fields`.

### Langkah 11 - Snapshot kelas (opsional, jika ditanya)

Pindahkan Budi dari VII-A ke VIII-B lewat API:

```powershell
Invoke-RestMethod -Method Put `
  -Uri "http://127.0.0.1:5000/api/students/2" `
  -ContentType "application/json" `
  -Body '{"class_id": 2}'
```

Lalu buka rekap VII-A untuk tanggal absensi lama: record Budi tetap di VII-A. Rekap VIII-B tidak menambahkan record lama. Ini membuktikan snapshot, bukan "kelas siswa saat ini".

Gunakan id yang benar dari response; jangan menebak. Jangan lakukan ini jika demo akan dilanjutkan dengan data tersebut.

---

## 6. Penjelasan konsep (untuk ditanya penguji)

### 6.1 Alur satu request

`GET /api/attendance?...`:

1. Flask mencocokkan route.
2. Route membuat `AttendanceService(get_db())`.
3. Service menormalkan filter, memvalidasi tanggal/status/id, memanggil repository.
4. Repository menjalankan SQL parameterized dan mengembalikan baris.
5. Route mengubah hasil menjadi JSON.

Tidak ada SQL di route/service dan tidak ada aturan bisnis di repository.

### 6.2 OOP yang dipakai

- Entity immutable: `@dataclass(frozen=True)`.
- Enkapsulasi: repository menyembunyikan detail SQL; service menyembunyikan aturan.
- Composition: `AttendanceService` memiliki tiga repository; `StudentService` memiliki `ClassService`.
- Tidak ada inheritance/ABC karena tidak ada perilaku yang bervariasi per tipe. Memaksakan inheritance akan menambah class tanpa manfaat. Jika ditanya "di mana polymorphism?", jawab jujur: tidak diperlukan untuk domain ini; yang ditekankan adalah single responsibility dan composition.

### 6.3 Mengapa duplikat tidak mungkin

Tiga lapis:

1. Service mencari `(student_id, attendance_date)` sebelum insert.
2. Database punya `UNIQUE (student_id, attendance_date)`.
3. `IntegrityError` ditangkap menjadi 409.

Dua request berurutan tanpa jeda diuji: satu 201, satu 409, `COUNT(*)` tetap 1. Ini bukan reliance pada JavaScript.

### 6.4 Snapshot kelas

- `students.class_id` = kelas saat ini.
- `attendance.class_id` = kelas saat absensi dicatat.
- Rekap per kelas dan laporan membaca `attendance.class_id`.
- Pindah kelas tidak mengubah record lama.

### 6.5 Rentang inklusif

Semua query memakai `attendance_date BETWEEN ? AND ?`. `start_date == end_date` berarti satu hari. Tidak ada `end_date + 1` atau perbandingan end-exclusive.

### 6.6 Persentase

`round(100 * jumlah / total, 2)`, total 0 → 0.0. Keempat status selalu ada di response (zero-filled), sehingga UI tidak perlu menebak key yang hilang.

### 6.7 Transaksi bulk

`upsert_many()` memakai `with connection:`: insert/update seluruh batch, commit sekali. Satu entri tidak valid atau satu constraint gagal → rollback total. Response membedakan `created` dan `updated`.

### 6.8 Hapus dan histori

- `ON DELETE RESTRICT` melindungi baris yang dirujuk.
- Kelas dengan siswa aktif → 409.
- Kelas dengan histori/siswa nonaktif → deaktivasi.
- Siswa dengan histori → deaktivasi.
- Tanpa histori → hard delete.
- Tidak ada endpoint hapus absensi; koreksi via PUT.

### 6.9 Keamanan

- SQL parameterized; nama kolom dari whitelist.
- Mass assignment dicegah; field server tidak bisa ditimpa.
- XSS: Jinja autoescape, `textContent`, tanpa `|safe`.
- Debug mati default; 500 API generik tanpa stack trace.
- Batas body 1 MB.

### 6.10 Test

- Unit: service, helper validasi, repository.
- Integrasi: schema, FK, constraint, snapshot.
- API: status code, envelope, filter, bulk, tanpa DELETE.
- UI: render halaman, form, empty state.
- Keamanan: SQLi, mass assignment, XSS.
- QA black-box terpisah: 168 pemeriksaan pada server asli.
- Docker: build/start/health/persistensi.

---

## 7. Q&A yang paling mungkin muncul

| Pertanyaan | Jawaban |
|---|---|
| Kenapa Flask, bukan Django? | Scope kecil, satu operator, butuh kontrol eksplisit dan mudah dijelaskan. Django membawa admin/ORM/migration yang tidak diminta. |
| Kenapa SQLite? | Nol konfigurasi, file mudah dibackup, cukup untuk satu operator. Limitasi single-writer dinyatakan. |
| Kenapa tidak pakai ORM? | Skema hanya tiga tabel; SQL parameterized di repository lebih transparan untuk pembelajaran. ORM akan menambah abstraction yang tidak dibutuhkan. |
| Bagaimana mencegah absensi ganda? | Cek service + unique constraint database + mapping `IntegrityError` ke 409. |
| Bagaimana jika dua operator menyimpan bersamaan? | SQLite satu penulis; unique constraint menjadi backstop. Satu request menang, yang lain 409. Aplikasi tidak dirancang untuk multi-proses. |
| Mengapa absensi masa depan ditolak? | Absensi adalah catatan kejadian; dashboard tetap boleh membaca tanggal masa depan dan menampilkan nol. |
| Mengapa tidak ada hapus absensi? | Histori harus auditable; koreksi memakai PUT sehingga `id` tetap. |
| Bagaimana siswa pindah kelas? | `PUT /api/students/<id>` dengan `class_id` baru; absensi lama tetap snapshot kelas lama. UI saat ini tidak menyediakan form pindah; API melakukannya. |
| Bagaimana kelas dihapus? | Jika masih ada siswa aktif → 409; jika ada histori/nonaktif → deaktivasi; jika kosong tanpa histori → hard delete. |
| Di mana inheritance/polymorphism? | Tidak dipakai karena tidak perlu; composition dan single responsibility adalah desain yang dipilih. |
| Apa yang belum aman? | Tanpa autentikasi/otorisasi/rate limit/HTTPS. Untuk publik, itu wajib ditambahkan. |
| Apakah test benar-benar independen? | Suite pytest independen per test (DB temporer). QA Phase 11 dijalankan inline dengan harness terpisah; dokumen tidak mengklaim subagent QA independen karena dispatch ditolak. |
| Berapa test? | 454 test di 24 file, semuanya lulus; QA 168/168; Docker smoke terpisah. |
| Apakah Docker produksi? | Bukan. Non-root, healthcheck, volume, tetapi masih Flask development server. |
| Bagaimana backup? | Hentikan server/container, salin file DB; jangan copy saat aktif. Docker: `docker cp` setelah stop. |
| Apa rencana pengembangan? | Auth/role, WSGI + HTTPS, migration framework, pagination, browser E2E, dan bila diminta riwayat kelas/enrollment. |

---

## 8. Bukti dan cara mereproduksi

### Test suite

```powershell
.\.venv\Scripts\python.exe -m pytest -o addopts="" -q
```

Per akhir Phase 13: **454 passed**. Angka per file ada di `docs/test-plan.md`; riwayat per commit di `docs/phase-log.md`.

### QA black-box

Laporan lengkap: `docs/qa-report-phase-11.md`. Ringkasnya: server Flask asli + database temporer, **168 pemeriksaan / 168 lulus**, tanpa traceback dan tanpa HTTP 500. QA ini bukan bagian dari pytest.

### Docker

Laporan: `docs/phase-log.md` bagian Phase 12. Ringkasnya: image **49.172.253 byte**, container non-root (UID 10001), healthy, smoke CRUD berhasil, data bertahan setelah restart dan penggantian container. Build dan smoke dijalankan pada Docker 29.7.2.

### Perintah health check

```powershell
Invoke-RestMethod http://127.0.0.1:5000/health
```

Expected:

```json
{"service": "student-attendance", "status": "ok"}
```

---

## 9. Jika demo gagal

| Gejala | Tindakan |
|---|---|
| Port 5000 sibuk | Jalankan Flask di `--port 5001`; ganti URL. |
| Database terkunci | Pastikan hanya satu server/container memakai file/volume itu; tutup proses lain. |
| Halaman kosong setelah tambah data | Cek console server dan response API; reload halaman. |
| Tanggal absensi ditolak | Gunakan tanggal hari ini atau lampau; bukan masa depan. |
| Data demo berantakan | Hentikan server, hapus **hanya** `instance/demo-presentasi.db`, init ulang, jalankan lagi. |
| Docker tidak tersedia | Jangan demo live; sebutkan hasil Phase 12 dan tunjukkan `Dockerfile` + `docs/phase-log.md`. |
| Test count berbeda | Jangan mengklaim 454; jalankan suite dan laporkan angka aktual. |
| JS error | Tunjukkan API lewat `Invoke-RestMethod`; validasi tetap terbukti di server. |

Prinsip: lebih baik mengakui kegagalan environment daripada memalsukan hasil.

---

## 10. File yang perlu ditunjukkan saat presentasi

| File | Untuk membuktikan |
|---|---|
| `app/__init__.py` | app factory, registrasi blueprint, error handler |
| `app/database.py` | koneksi per request, `PRAGMA foreign_keys = ON`, `init_db` |
| `app/schema.sql` | constraint, unique, FK, CHECK status |
| `app/models/entities.py` | entity dataclass, `from_row` |
| `app/services/attendance_service.py` | validasi, duplikat, mismatch, upsert |
| `app/repositories/attendance.py` | SQL parameterized, transaksi batch, agregat |
| `app/errors.py` | envelope, validasi, handler 500/415/405 |
| `app/static/js/app.js` | `fetch`, pengumpulan roster, `textContent` |
| `tests/test_schema.py` | FK, unique, CHECK |
| `tests/test_attendance_service.py` | aturan bisnis absensi |
| `tests/test_api_contract.py` | filter kosong, urutan, PUT `{}`, 413, 405 |
| `tests/test_security.py` | SQLi, mass assignment, escaping |
| `Dockerfile` | non-root, healthcheck, volume path |

Jangan membaca seluruh file. Tunjukkan 5-10 baris yang relevan, lalu jelaskan.

---

## 11. Checklist akhir

- [ ] Database demo terpisah dan berisi data yang diinginkan.
- [ ] Server berjalan, `/health` merespons `{"status":"ok"}`.
- [ ] Semua tab halaman sudah dibuka.
- [ ] Test suite dijalankan dan hasilnya dicatat apa adanya.
- [ ] Tanggal demo bukan tanggal masa depan untuk absensi.
- [ ] Angka dashboard/rekap/laporan dicocokkan dengan data yang baru dibuat.
- [ ] Limitasi disebut: tanpa auth, SQLite single-writer, dev server, tanpa NISN/tahun ajaran/riwayat kenaikan kelas.
- [ ] Tidak ada klaim screenshot atau test yang tidak dijalankan.
- [ ] Siap menjelaskan file kode yang ditunjuk, bukan hanya menghafal slide.

---

## 12. Integritas akademik

- Repository ini berisi kode yang benar-benar dijalankan; dokumentasi menjelaskan implementasi aktual.
- Angka 454 test, 168/168 QA, dan hasil Docker berasal dari eksekusi yang tercatat. Jika dijalankan ulang, hasil harus dilaporkan apa adanya.
- Tidak ada screenshot palsu atau klaim penulis lain.
- Presenter harus memahami alur, invariant, dan trade-off; pertanyaan "mengapa" lebih penting daripada menghafal angka.
- Keterbatasan bukan hal yang disembunyikan: tanpa autentikasi dan SQLite single-writer adalah keputusan scope yang disengaja untuk proyek pembelajaran ini.