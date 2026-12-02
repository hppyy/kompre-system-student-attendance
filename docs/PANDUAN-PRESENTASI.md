# Panduan Presentasi — Buku Absen Sekolah

Status: diperbarui pada 3 Desember 2026 sesuai implementasi proyek absensi siswa
saat ini. Panduan untuk demonstrasi langsung **10–15 menit**. Gunakan aplikasi
dan output yang benar-benar dijalankan; jangan mengarang hasil test, build
Docker, data pengguna, atau kontribusi pengerjaan.

## 1. Tujuan presentasi

Menjelaskan bahwa proyek ini memiliki alur yang lengkap:

- Aplikasi pengelolaan kelas/rombel, siswa, absensi, riwayat, rekap, dan laporan.
- Aturan satu absensi per siswa per tanggal dan empat status yang valid.
- Riwayat tetap terjaga ketika siswa dinonaktifkan.
- REST API JSON dengan validasi server dan penanganan error.
- OOP melalui entity, service, repository, dan exception.
- Pengujian otomatis, Docker, dokumentasi, dan repository Git yang nyata.

Lingkupnya **siswa sekolah**, bukan mahasiswa. Tidak ada NIM, fakultas, KRS,
NISN, tahun ajaran, atau beberapa sesi absensi per hari.

## 2. Persiapan sebelum masuk

1. Pastikan Python 3.12, virtualenv, dan dependency sudah tersedia. Jalankan
   perintah dari root repository.

   ```powershell
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   .\.venv\Scripts\python.exe -m pytest -o addopts="" -q
   ```

   Hasil full suite terakhir yang tercatat sebelum commit `fa5afd6` adalah
   **468 passed in 52.66s**. Pemeriksaan terarah setelah penulisan dokumentasi
   OOP menghasilkan **146 passed in 11.58s**. Keduanya adalah catatan eksekusi
   sebelumnya; gunakan output aktual jika menjalankan ulang.

2. Siapkan **database demo terpisah**, bukan database pengguna:

   ```powershell
   $env:DATABASE = "$PWD\instance\demo-presentasi.db"
   $env:FLASK_DEBUG = "0"
   .\.venv\Scripts\python.exe -m flask --app app init-db
   .\.venv\Scripts\python.exe run.py
   ```

   Buka `http://127.0.0.1:5000/`. Jalankan `init-db` sebelum startup pertama;
   `run.py` tidak otomatis membuat skema. Environment ini berlaku pada terminal
   tersebut. Hentikan server lama lebih dahulu jika port 5000 sedang digunakan.

3. Siapkan browser, editor kode, dan terminal kedua untuk API/test. Di terminal
   API, tentukan alamat server:

   ```powershell
   $base = "http://127.0.0.1:5000"
   ```

4. Siapkan tab dashboard, kelas, siswa, isi absensi, riwayat, rekap, dan laporan.
   Gunakan tanggal hari ini atau lampau karena pencatatan masa depan ditolak.

5. Opsional: build image sebelum presentasi agar tidak menunggu unduhan:

   ```powershell
   docker build -t student-attendance-system .
   ```

6. Setelah demo, hentikan server. Hanya jika data demo sudah tidak diperlukan,
   hapus file demo secara spesifik dan bersihkan environment terminal:

   ```powershell
   Remove-Item .\instance\demo-presentasi.db
   Remove-Item Env:DATABASE
   ```

   Jangan menghapus `instance/attendance.db` atau database berisi data nyata.
   Demo berikutnya pada file baru memerlukan `init-db` lagi.

## 3. Alokasi waktu 15 menit

| Waktu | Bagian | Yang ditunjukkan |
|---|---|---|
| 0–1 menit | Pembuka | Tujuan, lingkup sekolah, stack |
| 1–3 menit | Demo aplikasi | Kelas → siswa → absensi → riwayat/rekap |
| 3–5 menit | Dasar pemrograman | Variabel, tipe, kondisi, loop, fungsi, list/dict |
| 5–7 menit | OOP | Entity immutable, service, repository, exception, composition |
| 7–10 menit | API dan error | JSON, HTTP, validasi, hapus ber-riwayat |
| 10–12 menit | Docker | Build, run, healthcheck, named volume |
| 12–14 menit | Test dan kegagalan | Test fokus, duplikat, bulk atomik |
| 14–15 menit | Penutup | Batasan, pembelajaran, repository |

Untuk 10 menit, persiapkan sebagian data demo sebelumnya, ringkas penjelasan
kode, dan tampilkan satu bukti per bagian. Nyatakan data mana yang sudah
disiapkan. Hindari menunggu build Docker selama presentasi singkat.

## 4. Script per bagian

### 0–1 menit — Pembuka

Ucapkan:

> Proyek ini adalah Buku Absen Sekolah untuk mengelola kelas, siswa, dan
> kehadiran harian. Saya menggunakan Python 3.12, Flask, SQLite, HTML/CSS,
> JavaScript vanilla, pytest, dan Docker. Fokusnya adalah alur yang lengkap:
> pencatatan, validasi, riwayat, rekap, API, serta pengujian.

Tunjukkan repository dan `README.md` secara singkat:
<https://github.com/hppyy/kompre-system-student-attendance>.

### 1–3 menit — Demo aplikasi

Gunakan database demo kosong untuk angka berikut. Jika sudah berisi data,
sesuaikan penjelasan dengan hasil aktual.

1. Buka dashboard; tunjukkan ringkasan awal.
2. Buka **Kelas**, tambahkan `VII-A Demo`.
3. Buka **Siswa**, tambahkan `Ayu Demo` dan `Budi Demo` ke kelas itu.
   NIS boleh dikosongkan; nama ini adalah data simulasi.
4. Buka **Isi absensi**, pilih kelas dan tanggal hari ini, lalu tampilkan roster.
5. Pilih Ayu `hadir` dan Budi `izin`, kemudian simpan.
6. Tunjukkan pesan sukses dan buka **Riwayat**: ada dua catatan.
7. Buka kembali kelas/tanggal yang sama. Ubah Budi menjadi `sakit`, lalu simpan.
8. Tunjukkan riwayat tetap dua catatan, bukan tiga. Ini pembaruan melalui upsert.
9. Pada dashboard/rekap untuk tanggal yang sama: total 2, `hadir` 1,
   `sakit` 1, `izin` 0, `alpa` 0. Persentase hadir 50% dari catatan tersimpan.
10. Buka **Laporan**, pilih periode yang mencakup tanggal demo, lalu tunjukkan
    tombol **Cetak**. Batalkan dialog cetak jika tidak perlu mencetak.

Jelaskan bahwa form tambah kelas/siswa direset setelah sukses. Setelah simpan
absensi, pilih kembali kelas/tanggal untuk memeriksa atau mengoreksi. Isian
dipertahankan saat aksi gagal agar dapat diperbaiki.

### 3–5 menit — Dasar pemrograman

Tunjukkan potongan kode yang relevan, bukan seluruh file.

**Variabel dan tipe data** — `app/models/entities.py`:

```python
id: int
full_name: str
class_id: int
is_active: bool
nis: str | None
```

- `int` untuk ID, `str` untuk nama/status/tanggal ISO.
- `bool` untuk status aktif, `None` untuk data opsional.
- Dictionary untuk payload API dan banyak hasil query.
- Type hint menjelaskan tipe; validasi runtime tetap dilakukan service/helper.

**Kondisi dan operator** — `app/errors.py`, fungsi `as_int()`:

```python
if value is None or isinstance(value, bool):
    raise validation_error(field, f"{label} wajib berupa bilangan bulat.")

if number < minimum:
    raise validation_error(field, f"{label} minimal {minimum}.")
```

Boolean sengaja ditolak karena `bool` merupakan turunan `int` di Python.
Operator `or`, `is`, dan `<` menentukan apakah input dapat diproses.

**Loop, list, set, dictionary** — `AttendanceService.save_roster()`:

```python
rows: list[dict[str, Any]] = []
seen_students: set[int] = set()

for index, entry in enumerate(entries):
    # Validasi setiap entri sebelum dikumpulkan untuk disimpan.
    ...
```

Potongan ini diringkas; buka kode lengkap untuk menunjukkan `seen_students`
mencegah siswa berulang dalam satu payload dan `rows` menampung data tervalidasi.

**Fungsi** — tunjukkan `as_status()` atau `as_int()` di `app/errors.py`.
Helper dipakai ulang, sedangkan aturan yang memerlukan data tersimpan berada
di service. Empat status yang diterima: `hadir`, `izin`, `sakit`, `alpa`.

### 5–7 menit — OOP

Buka `app/models/entities.py`, `app/services/attendance_service.py`, dan
`app/errors.py`. Penjelasan lengkap tersedia di [OOP_EXPLANATION.md](OOP_EXPLANATION.md).

**Class dan object**

```python
from app.models import SchoolClass

kelas = SchoolClass(
    id=1, class_name="VII-A", is_active=True,
    created_at="2026-12-02T00:00:00Z",
    updated_at="2026-12-02T00:00:00Z",
)
print(kelas.class_name)
```

`SchoolClass` adalah class; `kelas` adalah object. Contoh ini hanya membuat
object dalam memori, tidak menyimpan kelas ke database.

**Encapsulation dan immutable**

Entity memakai `@dataclass(frozen=True)`. Assignment biasa seperti
`kelas.class_name = "VIII-A"` menimbulkan `FrozenInstanceError`. Entity hanya
merepresentasikan data; validasi bisnis tidak berada di constructor dataclass.
Perubahan data aplikasi dikoordinasikan service dan disimpan repository.

**Inheritance**

```python
class ApiError(Exception):
    ...
```

`ApiError` mewarisi mekanisme exception Python dan menambahkan kode error,
pesan, status HTTP, serta rincian field. Ini contoh inheritance nyata.

**Composition dan batas polymorphism**

```python
self.attendance = AttendanceRepository(connection)
self.students = StudentRepository(connection)
self.classes = ClassRepository(connection)
```

`AttendanceService` **memiliki** repository, bukan mewarisinya. Inilah composition.
Proyek tidak memakai subclass untuk hadir/izin/sakit/alpa atau override method
domain seperti transaksi masuk/keluar. Jangan mengklaim pola itu ada.
`ApiError` dapat diperlakukan sebagai `Exception`, tetapi bukan contoh
polymorphism domain dengan beberapa implementasi perilaku.

`ClassRepository` menggunakan `SchoolClass.from_row()`. Repository siswa dan
absensi terutama mengembalikan dictionary; jangan menyebut semua hasil query
selalu berupa entity.

Bukti: `test_school_class_from_row` dan `test_entities_are_immutable` pada
`tests/test_entities.py`.

### 7–10 menit — API, JSON, validasi, dan error

Tunjukkan `app/routes/api_attendance.py`, `app/errors.py`, serta
`app/services/student_service.py`.

```text
Request JSON → Flask route → Service → Repository → SQLite
                                ↓
                       ApiError bila ditolak
                                ↓
                    Handler → JSON + status HTTP
```

Halaman GET dirender oleh Flask/Jinja. Aksi form menggunakan Fetch API;
tidak semua pembukaan halaman akan terlihat pada filter Fetch/XHR.

**Demo GET dari terminal kedua:**

```powershell
$base = "http://127.0.0.1:5000"
$today = Get-Date -Format yyyy-MM-dd
Invoke-RestMethod "$base/api/dashboard?date=$today" | ConvertTo-Json -Depth 6
Invoke-RestMethod "$base/api/students" | ConvertTo-Json -Depth 6
```

**Demo validasi nama kelas kosong:**

```powershell
curl.exe -i -X POST "$base/api/classes" `
  -H "Content-Type: application/json" --data-binary '{}'
```

Tunjukkan status 400 dan objek `error` pada output aktual. Respons sukses
mengikuti endpoint, bukan envelope inventaris `success/message/data`.

**Demo perlindungan riwayat:**

1. Buka daftar siswa dan klik **Hapus** pada Ayu Demo yang sudah tercatat.
2. Tunjukkan dialog merah, konfirmasi, lalu error **HTTP 409**.
3. Pastikan siswa masih aktif dan riwayatnya tetap ada.
4. Klik **Nonaktifkan**: dialog berbeda; profil dan riwayat tetap disimpan.
5. Centang **Tampilkan nonaktif**, terapkan filter. DELETE siswa ini tetap
   ditolak 409 walaupun sudah nonaktif.
6. Klik **Aktifkan** untuk mengembalikannya ke roster jika kelas masih aktif.

Di DevTools: Network → **Keep log / Preserve log** → Fetch/XHR → pilih request
DELETE → periksa status dan Response. Contoh respons aktual yang diharapkan:

```json
{
  "error": {
    "code": "student_has_attendance",
    "message": "Siswa memiliki riwayat absensi dan tidak dapat dihapus. Gunakan Nonaktifkan untuk mengeluarkannya dari roster aktif."
  }
}
```

Untuk menunjukkan penghapusan berhasil, gunakan siswa demo tambahan yang
**belum memiliki absensi**. Jangan menggunakan siswa utama demo.

| Status | Contoh |
|---|---|
| 200 | GET/PUT/DELETE berhasil sesuai endpoint |
| 201 | Data berhasil dibuat atau bulk berhasil disimpan |
| 400 | Nama kosong, status salah, tanggal tidak valid, JSON rusak |
| 404 | ID resource tidak ditemukan |
| 405 | DELETE absensi tidak disediakan |
| 409 | Duplikat atau hapus siswa dengan riwayat |
| 413 | Body melebihi batas 1 MB |
| 415 | Body dikirim dengan media type yang tidak didukung |
| 500 | Error internal dengan pesan aman, tanpa traceback dalam respons |

Jangan menyalin klaim inventaris tentang lock timeout 503: kontrak tersebut
bukan bukti perilaku aplikasi absensi ini.

### 10–12 menit — Docker

Tunjukkan `Dockerfile`:

- Base image `python:3.12-slim`.
- Dependency dipasang sebelum source aplikasi disalin.
- User runtime non-root `appuser`, UID 10001.
- SQLite di `/app/instance/attendance.db`.
- Healthcheck `/health`, port container 5000.
- Startup menjalankan `init-db`, kemudian Flask pada `0.0.0.0:5000`.

Gunakan port host **5001** agar tidak bertabrakan dengan demo lokal:

```powershell
docker build -t student-attendance-system .
docker volume create attendance_demo_data
docker run --detach --name attendance-demo `
  --publish 5001:5000 `
  --volume attendance_demo_data:/app/instance `
  student-attendance-system
```

Buka `http://127.0.0.1:5001/`. Database container **terpisah** dari database
demo lokal; data di port 5000 tidak otomatis muncul di port 5001.
Tambahkan kelas `Docker Demo`, lalu:

```powershell
docker inspect --format "{{.State.Health.Status}}" attendance-demo
docker stop attendance-demo
docker start attendance-demo
```

Muat ulang halaman dan periksa kelas masih ada. Untuk membuktikan data bertahan
bahkan setelah container diganti, jika waktu cukup:

```powershell
docker stop attendance-demo
docker rm attendance-demo
docker run --detach --name attendance-demo `
  --publish 5001:5000 `
  --volume attendance_demo_data:/app/instance `
  student-attendance-system
```

Named volume menyimpan database di luar lifecycle container. Jangan menghapus
volume yang datanya masih diperlukan. Proyek tidak menyediakan Docker Compose;
gunakan perintah Docker di atas. Container masih memakai development server.

Jika Docker tidak tersedia, jelaskan keterbatasan itu. Hasil Phase 12 pada
`docs/phase-log.md` boleh disebut sebagai verifikasi sebelumnya, bukan bukti
bahwa image perubahan terbaru baru saja berhasil dijalankan.

### 12–14 menit — Test dan skenario gagal

Jalankan test fokus yang cepat:

```powershell
.\.venv\Scripts\python.exe -m pytest -o addopts="" -q `
  tests/test_entities.py::test_entities_are_immutable `
  tests/test_student_service.py::test_delete_student_with_history_is_rejected `
  tests/test_attendance_upsert.py::test_save_roster_updates_existing_record_in_place `
  tests/test_attendance_upsert.py::test_save_roster_rejects_invalid_entry_and_saves_nothing
```

Test penghapusan siswa diparameterisasi untuk aktif/nonaktif, sehingga jumlah
kasus tidak harus sama dengan jumlah nama fungsi yang dipilih. Bacalah output
sebelum menyebut jumlah test lulus.

Cakupan yang dapat dijelaskan dari suite:

1. Nama kelas/siswa wajib diisi.
2. Nama kelas dan NIS duplikat ditolak.
3. Siswa harus merujuk kelas yang sesuai.
4. Status di luar empat nilai ditolak.
5. Pencatatan tanggal masa depan ditolak.
6. Satu siswa/tanggal tidak boleh memiliki record ganda.
7. Upsert memperbarui record lama tanpa membuat duplikat.
8. Entri bulk tidak valid tidak menyimpan sebagian roster.
9. DELETE siswa ber-riwayat tidak mengubah status aktif atau riwayat.
10. Filter tanggal inklusif dan total rekap sesuai catatan tersimpan.

Jelaskan perbedaan **validasi batch sebelum penulisan** dan **rollback transaksi
saat penulisan gagal**. `upsert_many()` di repository memakai transaksi
`with self.connection:`. Test entri tidak valid saja bukan bukti simulasi
semua jenis kegagalan database atau konkurensi antarproses.

Test memakai database sementara, bukan database pengguna. Jika hanya menjalankan
test fokus, katakan “test fokus ini lulus”, bukan “seluruh suite baru saja lulus”.

### 14–15 menit — Penutup

Ucapkan:

> Sistem ini menunjukkan alur pengelolaan kelas dan siswa sampai laporan
> kehadiran. Service memvalidasi aturan, database menjaga constraint, dan
> repository menangani SQL. Riwayat siswa terlindungi, API memberikan respons
> terstruktur, serta pengujian membantu memeriksa alur sukses dan gagal.

Sebutkan batasan aktual:

- Tanpa autentikasi, otorisasi multi-role, dan portal siswa/orang tua.
- Satu absensi per hari; tanpa sesi, NISN, tahun ajaran, atau riwayat kenaikan kelas.
- Tidak ada endpoint hapus absensi; koreksi memperbarui data, bukan audit log
  lengkap setiap perubahan.
- SQLite memiliki batas penulis bersamaan; penggunaan lokal menjadi fokus.
- Belum ada migrasi skema/backup otomatis; server Docker masih development server.
- Review independen melalui subagent sebelumnya terblokir; audit inline tidak
  disebut sebagai review independen.

Tutup dengan repository, README, dan dokumentasi OOP. Klaim Docker berjalan hanya
jika demo atau bukti eksekusinya memang tersedia.

## 5. Pertanyaan yang mungkin muncul

| Pertanyaan | Jawaban ringkas |
|---|---|
| Mengapa SQLite? | Ringan, tidak membutuhkan server terpisah, mudah dipelajari untuk lingkup lokal. |
| Mengapa tanpa ORM? | SQL, parameterisasi, constraint, dan transaksi terlihat langsung untuk pembelajaran. |
| Bagaimana mencegah absensi ganda? | Pemeriksaan service dan UNIQUE siswa/tanggal pada database. |
| Apa bedanya create dengan upsert roster? | Create menolak record duplikat; upsert memperbarui yang sudah ada dan membuat yang belum ada. |
| Mengapa hapus siswa menghasilkan 409? | Riwayat harus dipertahankan; gunakan Nonaktifkan. DELETE tidak mengubah status siswa. |
| Apakah siswa nonaktif boleh dihapus? | Hanya jika tidak memiliki riwayat absensi. |
| Bagaimana kelas dihapus? | Siswa aktif menyebabkan 409; referensi siswa nonaktif/absensi menyebabkan deaktivasi; tanpa referensi boleh dihapus. |
| Di mana atomicity? | Repository menyimpan batch dalam transaksi; seluruh batch commit atau dibatalkan saat gagal. |
| Apa fungsi snapshot kelas? | `attendance.class_id` mempertahankan kelas saat pencatatan, meski kelas siswa saat ini berubah. |
| Bagaimana rentang tanggal dihitung? | Tanggal awal dan akhir termasuk; rentang tanggal sama berarti satu hari. |
| Persentase hadir berdasarkan apa? | Jumlah catatan hadir dibagi total catatan tersimpan, bukan jumlah hari sekolah. |
| Di mana inheritance? | `ApiError` mewarisi `Exception`; entity tidak memakai hierarki domain. |
| Di mana polymorphism domain? | Tidak ada variasi subclass status absensi; pola dominan adalah composition service/repository. |
| Apakah frozen entity memvalidasi semua input? | Tidak. Frozen membatasi assignment atribut; helper, service, dan database menjaga validitas. |
| Mengapa GET halaman tidak muncul di Fetch/XHR? | Halaman dirender server; Fetch API terutama digunakan untuk aksi form. |
| Bagaimana data Docker bertahan? | Named volume dipasang di `/app/instance`. |
| Apakah aplikasi siap produksi? | Belum; antara lain membutuhkan autentikasi, server produksi, dan strategi operasional. |
| Apakah ini pekerjaan sendiri? | Jawab jujur sesuai kontribusi, bantuan yang digunakan, dan pemahaman kode. |

## 6. Bukti yang bisa ditunjukkan

| Klaim | Bukti |
|---|---|
| Test lulus | Output pytest aktual; catatan full suite sebelumnya 468 passed |
| Entity immutable | `tests/test_entities.py::test_entities_are_immutable` |
| Riwayat siswa terlindungi | `tests/test_student_service.py::test_delete_student_with_history_is_rejected` |
| Upsert tidak menggandakan record | `tests/test_attendance_upsert.py::test_save_roster_updates_existing_record_in_place` |
| Batch invalid tidak tersimpan sebagian | `tests/test_attendance_upsert.py::test_save_roster_rejects_invalid_entry_and_saves_nothing` |
| Constraint database | `app/schema.sql`, `tests/test_schema.py` |
| API berfungsi | Request/response nyata, `tests/test_api_students.py`, `tests/test_api_attendance.py` |
| Docker persisten | Build/run/recreate memakai volume yang sama dan pemeriksaan data aktual |
| QA terdahulu | `docs/qa-report-phase-11.md`; hasil fase itu, bukan run terbaru |
| Repository | `git log --oneline -5`, `git status`, serta remote GitHub |

Dokumentasi pendukung: [OOP](OOP_EXPLANATION.md),
[arsitektur](architecture.md), [database](database.md),
[API](api-specification.md), [lifecycle siswa](student-lifecycle.md),
dan [rencana pengujian](test-plan.md).

## 7. Jika demo gagal

| Gejala | Tindakan |
|---|---|
| Port 5000 dipakai | Hentikan server lama atau jalankan Flask dengan `--port 5002`; sesuaikan URL dan `$base`. |
| Tabel belum ada | Jalankan `init-db` dengan environment `DATABASE` yang sama seperti server. |
| Tampilan atau perilaku lama | Hard refresh dengan Ctrl+Shift+R; restart server setelah perubahan Python. |
| Tanggal ditolak | Gunakan tanggal hari ini/lampau dan periksa tanggal sistem. |
| Siswa tidak tampil | Periksa filter kelas dan pilihan Tampilkan nonaktif. |
| Database terkunci | Periksa proses lain yang menggunakan file yang sama; hentikan proses demo yang tidak diperlukan. |
| Docker tidak aktif | Tunjukkan Dockerfile dan bukti fase sebelumnya dengan menyebut keterbatasan environment. |
| Jumlah test berbeda | Laporkan angka aktual, bukan memaksakan angka dokumentasi. |
| UI gagal | Gunakan API atau pytest sebagai bukti terpisah; jelaskan bahwa demo UI belum berhasil. |

Jangan mengubah output atau mengarang hasil. Dokumentasi dan test client dapat
membantu menjelaskan kontrak, tetapi bukan pengganti klaim demo live yang gagal.

## 8. Checklist penutup

- [ ] Database demo terpisah dari data pengguna.
- [ ] Server lokal berjalan dan halaman dapat dibuka.
- [ ] Tanggal absensi valid dan data contoh dikenali sebagai simulasi.
- [ ] Satu alur sukses serta koreksi tanpa duplikat ditunjukkan.
- [ ] Error validasi atau konflik riwayat ditunjukkan.
- [ ] Hapus, Nonaktifkan, dan Aktifkan dijelaskan secara terpisah.
- [ ] Kode OOP dan alur API ditunjukkan.
- [ ] Total riwayat, dashboard, dan laporan dicocokkan.
- [ ] Docker ditunjukkan atau batasan environment dijelaskan.
- [ ] Test dijalankan dan output aktual dibaca.
- [ ] Batasan dan repository disebutkan.
- [ ] Tidak ada hasil atau klaim kontribusi yang dikarang.
