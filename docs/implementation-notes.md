# Implementation Notes — Keputusan yang Berubah Setelah Phase 1

Dokumen ini mencatat **deviasi nyata** dari `docs/phase-1-design.md` dan `docs/api-specification.md` yang terjadi saat implementasi Phase 2-12. Tujuannya agar pembaca tidak membandingkan kode dengan dokumen yang sudah usang, dan agar setiap perubahan punya alasan yang bisa dipertanggungjawabkan saat presentasi.

Aturan: setiap entri wajib menyebut **apa yang berubah**, **mengapa**, **bukti test**, dan **dampak**.

---

## D13 — Bulk roster menjadi *upsert*, bukan insert-only

| | |
|---|---|
| **Kontrak awal** | `phase-1-design.md` §6.1: "Bulk save roster: satu transaksi, all-or-nothing. Satu baris tidak valid → seluruh batch dibatalkan (400/409)." `api-specification.md` §5: response `{"saved": n, "records": [...]}` |
| **Kenyataan sekarang** | `POST /api/attendance/bulk` adalah **upsert**. Record `(student_id, attendance_date)` yang sudah ada **diperbarui di tempat** (`id` dan `created_at` tetap), record baru di-insert. Response menambah field `created` dan `updated`. |
| **Alasan** | Rancangan awal hanya memikirkan insert. Akibatnya, guru yang membuka kembali tanggal yang sudah pernah diisi lalu menekan "Simpan" selalu mendapat **409** dan tidak bisa mengoreksi roster. `AGENTS.md` §4 mewajibkan: *"Editing attendance updates the existing record; it must not create a duplicate."* Upsert adalah satu-satunya perilaku yang memenuhi aturan itu tanpa memaksa guru mengoreksi satu per satu lewat PUT. |
| **Bukti** | `tests/test_attendance_upsert.py::test_save_roster_updates_existing_record_in_place` (id tetap, `created_at` tetap, `COUNT(*)=1`), `::test_save_roster_mixes_insert_and_update`, `tests/test_api_attendance.py::test_bulk_twice_updates_instead_of_duplicating` |
| **Dampak** | 409 untuk roster **tidak lagi dipakai**. 409 tetap berlaku untuk `POST /api/attendance` (semantik *create*). Endpoint bulk tetap atomik: satu entri tidak valid → nol baris berubah. |

---

## D14 — `class_not_empty` hanya menghitung siswa **aktif**

| | |
|---|---|
| **Kontrak awal** | `phase-1-design.md` §6.2: "masih ada siswa terdaftar di kelas itu → 409 `class_not_empty`" — tanpa kualifikasi status aktif. |
| **Kenyataan sekarang** | `DELETE /api/classes/<id>` memakai `ClassRepository.count_students(class_id, active_only=True)`. Kelas yang hanya berisi siswa **nonaktif** tidak menghasilkan 409. |
| **Alasan** | Ada dua kelompok siswa: aktif dan nonaktif (yang sudah tidak bersekolah tetapi menyimpan histori absensi). Kelompok kedua tidak bisa dipindahkan atau dihapus karena dilindungi `ON DELETE RESTRICT` dan masih dirujuk data historis. Jika mereka ikut dihitung, kelas seperti itu **tidak akan pernah bisa dihapus maupun dinonaktifkan** — jalan buntu operasional. Solusinya: siswa aktif → 409 (pindahkan dulu); hanya siswa nonaktif → kelas **dinonaktifkan** (`is_active = 0`), bukan di-hard-delete, karena FK tetap akan menolak. |
| **Bukti** | `tests/test_class_service.py` (kelas dengan siswa aktif → `class_not_empty`; kelas dengan siswa nonaktif → `deactivated`) |
| **Dampak** | `DELETE` kelas punya tiga hasil, bukan dua: **409** (ada siswa aktif), **200 `deactivated`** (ada histori absensi **atau** ada siswa nonaktif), **200 `deleted`** (kosong dan tanpa histori). |

---

## D15 — Body non-JSON mengembalikan **415**, bukan 400

| | |
|---|---|
| **Kontrak awal** | `test-plan.md` §2 memang sudah menulis "Body bukan JSON → 415", tetapi `phase-1-design.md` tidak menyebutkannya dan tabel validasi tidak membedakan format vs isi. |
| **Kenyataan sekarang** | `json_body()` menolak request dengan `Content-Type` selain JSON memakai `ApiError("unsupported_media_type", ..., http_status=415)`. |
| **Alasan** | 400 berarti "isi data salah", 415 berarti "format yang dikirim tidak didukung". Membedakannya membuat klien tahu apakah harus memperbaiki payload atau header. Ini juga alasan `415` ada di peta `_HTTP_CODES`. |
| **Bukti** | `tests/test_errors.py` (helper `json_body` menolak non-JSON dengan 415), `tests/test_error_handlers.py` |
| **Dampak** | Body JSON yang **rusak** (`Content-Type` benar, sintaks salah) tetap **400**, bukan 415 — keduanya jalur berbeda. |

---

## D16 — Error 500 sengaja tidak ditangani saat `TESTING=True`

| | |
|---|---|
| **Kontrak awal** | `AGENTS.md` §7: "500 unexpected server error. Do not expose stack traces." |
| **Kenyataan sekarang** | `register_error_handlers()` hanya memasang `@app.errorhandler(Exception)` bila `app.config["TESTING"]` **false**. Saat test berjalan, bug **naik ke permukaan** sebagai kegagalan test, bukan ditelan menjadi 500 JSON generik. |
| **Alasan** | Handler 500 yang aktif saat test akan menyamarkan bug: test yang seharusnya gagal justru melihat response 500 yang "rapi". Menonaktifkannya saat test membuat defect terlihat. |
| **Bukti** | `tests/test_error_handlers.py` menguji jalur `/api` tanpa `TESTING`; verifikasi 500 sungguhan dijadwalkan di Phase 10 dengan aplikasi non-testing. |
| **Dampak** | Perilaku 500 **belum terverifikasi end-to-end**. Ini limitasi yang harus ditutup di Phase 10 dan tidak boleh diklaim lulus sebelum ada test yang benar-benar mematikan flag `TESTING`. |

---

## D17 — Nama file test mengikuti isi nyata, bukan rencana

| | |
|---|---|
| **Kontrak awal** | `test-plan.md` §3 merencanakan 11 file: `test_services_attendance.py`, `test_services_report.py`, `test_repo_classes.py`, `test_repo_students.py`, `test_repo_attendance.py`, `test_api_errors.py`, `test_ui_smoke.py`, dan seterusnya. |
| **Kenyataan sekarang** | **19 file** dengan nama berbeda: `test_attendance_service.py`, `test_report_service.py`, `test_repositories.py` (satu file untuk tiga repository), `test_pages.py`, `test_pages_dashboard.py`, dan seterusnya. |
| **Alasan** | Repository kelas/siswa/absensi cukup kecil sehingga dipisah per-file justru memecah test yang berbagi fixture dan pola yang sama. Sebaliknya, halaman dan API dipisah per fitur karena ditulis pada phase berbeda. Nama file mengikuti modul yang diuji (`test_<modul>.py`), bukan lapisan abstrak. |
| **Bukti** | `pytest --collect-only` → 19 file, 363 test per Phase 7. Rincian di `docs/test-plan.md` §3. |
| **Dampak** | `test-plan.md` §3 sudah diperbarui agar menampilkan **realisasi**, dengan rencana awal dipertahankan sebagai kolom pembanding. |

---

## D18 — `GET /api/dashboard` dikerjakan di Phase 7, bukan Phase 9

| | |
|---|---|
| **Kontrak awal** | `AGENTS.md` §11 menaruh "REST API Completion" di Phase 9; `phase-1-design.md` §7 mencantumkan dashboard di page map. |
| **Kenyataan sekarang** | Endpoint `GET /api/dashboard` dan service-nya selesai bersama halaman `/` pada Phase 7. |
| **Alasan** | Halaman dashboard tidak mungkin dibangun tanpa sumber data. Membangun halaman dengan query sendiri lalu menggantinya di Phase 9 akan menduplikasi aturan agregasi. Endpoint ini bagian dari fitur, bukan pelengkapnya. |
| **Bukti** | `tests/test_api_dashboard.py` (16 test) |
| **Dampak** | Phase 9 tetap mengerjakan recap/report dan audit konsistensi kontrak. Yang tersisa di sana bukan dashboard. |

---

## D19 — Dashboard menerima tanggal masa depan, pencatatan absensi tidak

| | |
|---|---|
| **Kontrak awal** | `phase-1-design.md` §6.1: "Tanggal masa depan ditolak → 400." Tidak ada pembedaan baca vs tulis. |
| **Kenyataan sekarang** | `AttendanceService._attendance_date()` memakai `allow_future=False`; `ReportService.dashboard()` memakai `as_iso_date()` default (`allow_future=True`). |
| **Alasan** | Aturan itu ada untuk mencegah **salah tahun saat menyimpan** data. Dashboard hanya membaca; melihat tanggal besok menghasilkan hitungan nol dan tidak merusak apa pun. Memblokirnya justru menghalangi pemeriksaan rencana. |
| **Bukti** | `tests/test_api_dashboard.py::test_dashboard_allows_future_date_because_it_only_reads`; aturan tulis tetap diuji `tests/test_attendance_service.py` dan `tests/test_api_attendance.py` |
| **Dampak** | Dua jalur punya aturan berbeda dan itu disengaja. Jangan menyamakan keduanya tanpa alasan. |

---

## D20 — `unrecorded` dihitung dari daftar siswa, bukan dari pengurangan

| | |
|---|---|
| **Kontrak awal** | `ReportService.dashboard()` menghitung `unrecorded = max(students_active - recorded, 0)`. |
| **Kenyataan sekarang** | `unrecorded = len(unrecorded_students)`, dengan `unrecorded_students` berasal dari satu query `NOT EXISTS` di `StudentRepository.list_unrecorded()`. |
| **Alasan** | Pengurangan mengandaikan setiap baris absensi mewakili siswa **aktif**. Bila ada absensi milik siswa yang kemudian dinonaktifkan, angkanya bisa meleset dari kenyataan, dan dashboard akan menampilkan "3 belum tercatat" sementara daftarnya berisi 2 siswa. Satu query untuk daftar dan jumlah membuat keduanya mustahil berbeda. |
| **Bukti** | `tests/test_repositories.py` (`list_unrecorded` per tanggal, urutan, pengecualian nonaktif), `tests/test_api_dashboard.py::test_dashboard_lists_exactly_the_unrecorded_active_students` |
| **Dampak** | `unrecorded_students` adalah `[]` dan `unrecorded` adalah `null` pada mode rentang tanggal, karena "belum tercatat" tidak punya satu acuan hari. |

---

## D21 - Nilai query kosong berarti "tidak difilter"

| | |
|---|---|
| **Kontrak awal** | `api-specification.md` hanya menyebut `class_id`/`student_id`/`date` sebagai query opsional; tidak ada aturan untuk nilai kosong. |
| **Kenyataan sekarang** | `errors.blank_to_none()` mengubah `""` menjadi `None` di seluruh endpoint baca: `resolve_range()`, `resolve_period()`, filter id rekap/laporan, `list_records()`, `StudentService.list()`, dan `dashboard()`. `?class_id=` berarti semua kelas, `?date=` berarti hari ini. |
| **Alasan** | Form HTML selalu mengirim field kosong: `<option value="">Semua kelas</option>` menghasilkan `?class_id=`, bukan parameter yang hilang. Tanpa normalisasi, `?class_id=` akan diperlakukan sebagai filter id tak valid, dan `?date=` (string kosong, bukan `None`) gagal dengan "harus berformat" padahal pengguna tidak mengisinya. Aturan yang sama untuk semua endpoint baca mencegah klien menebak-nebak. |
| **Bukti** | `tests/test_report_service.py` (`treats_blank_*`), `tests/test_api_contract.py` (filter kosong pada attendance, students, dashboard), `tests/test_api_recap_report.py::test_recap_empty_class_filter_is_ignored`, `tests/test_pages_recap_report.py::test_recap_page_ignores_blank_class_filter` |
| **Dampak** | String kosong dan parameter yang tidak dikirim berperilaku sama di seluruh endpoint baca. Tanggal wajib yang kosong tetap 400 (pesan "wajib"), bukan 400 format. Filter id non-kosong yang bukan bilangan bulat tetap 400. |

---

## D22 - Filter id divalidasi sebagai integer positif, bukan diteruskan mentah

| | |
|---|---|
| **Kontrak awal** | `ReportService.recap()`/`report()` menerima `class_id`/`student_id` dan meneruskannya ke repository tanpa validasi; diasumsikan pemanggil mengirim integer. |
| **Kenyataan sekarang** | `report_service._optional_id()` memakai `as_int()` sehingga `?class_id=abc`, `?class_id=0`, dan `?class_id=-1` menghasilkan **400** `validation_error`. |
| **Alasan** | Route HTTP menerima string. Tanpa validasi, `?class_id=abc` diam-diam menjadi daftar kosong, dan pengguna tidak tahu filternya salah. Konsisten dengan `GET /api/attendance` yang sudah memvalidasi filternya lewat `as_int()`. |
| **Bukti** | `tests/test_report_service.py` (`rejects_non_numeric_*`), `tests/test_api_recap_report.py` (recap & report) |
| **Dampak** | Filter id yang tidak ada (mis. `class_id=999`) tetap **200** dengan hasil kosong: itu filter yang valid, hanya tidak ada datanya. Yang ditolak hanya bentuk yang bukan id. |

---

## D23 - Riwayat absensi terurut kronologis, bukan `id`

| | |
|---|---|
| **Kontrak awal** | `api-specification.md` §2: "Semua list mengembalikan array JSON terurut `id ASC`". |
| **Kenyataan sekarang** | `AttendanceRepository.list()` memakai `ORDER BY attendance_date ASC, id ASC` sejak Phase 4. Endpoint list lain tetap `id ASC`. |
| **Alasan** | Riwayat absensi dibaca per tanggal. Mengurutkan berdasarkan `id` membuat tanggal tampil acak begitu data dikoreksi atau diimpor tidak berurutan, dan halaman riwayat menampilkan urutan yang sama dengan API. Urutan kronologis adalah perilaku yang diinginkan, bukan kebetulan. |
| **Bukti** | `tests/test_api_contract.py::test_attendance_list_orders_by_date_then_id` (record dibuat dengan tanggal terbalik; hasil tetap kronologis dan `id` tidak menaik) |
| **Dampak** | Kontrak §2 diubah menjadi pengecualian eksplisit. Klien tidak boleh mengandalkan `id ASC` untuk riwayat absensi. |

---

## D24 - Werkzeug debugger mati secara default

| | |
|---|---|
| **Kontrak awal** | `run.py` sejak Phase 2 memanggil `app.run(debug=True)`. Tidak ada dokumen yang menyatakan ini perilaku yang diinginkan; README hanya menyebut `python -m flask --app app run`. |
| **Kenyataan sekarang** | `Config.DEBUG = env_flag("FLASK_DEBUG")` dengan default `False`; `run.py` memanggil `app.run()` sehingga mengikuti `app.debug`. |
| **Alasan** | Werkzeug debugger membuka konsol interaktif yang dapat mengeksekusi kode. `python run.py` adalah cara menjalankan yang didokumentasikan, jadi default-nya tidak boleh menyalakan debugger. Debug harus keputusan eksplisit, bukan efek samping. |
| **Bukti** | `tests/test_config.py` (parsing `FLASK_DEBUG`), smoke `python run.py`: output `Debug mode: off` dan tidak ada banner debugger |
| **Dampak** | Developer menyalakan debug dengan `FLASK_DEBUG=1`. `flask --app app run --debug` tetap berfungsi karena Flask CLI mengatur debug sendiri. |

---

## D25 - Container memakai Flask development server

| | |
|---|---|
| **Kontrak awal** | `AGENTS.md` Phase 12 meminta `Dockerfile`, verifikasi build/startup, dan dokumentasi persistensi SQLite; tidak menentukan server WSGI. |
| **Kenyataan sekarang** | `CMD` container menjalankan `flask --app app init-db && exec python -m flask --app app run --host=0.0.0.0 --port=5000`. Gunicorn/waitress tidak ditambahkan. |
| **Alasan** | Stack yang disetujui hanya Flask dan pytest; menambah WSGI server adalah dependency baru yang butuh persetujuan. Untuk demo lokal di jaringan sekolah, dev server memadai dan konsisten dengan cara proyek dijalankan di luar Docker. |
| **Bukti** | Build + smoke Phase 12; container sehat; log `Debug mode: off`, 0 traceback/500; data bertahan di named volume setelah restart dan penggantian container. |
| **Dampak** | Image **bukan** deployment produksi. README menyatakan batas ini dan langkah menuju produksi: WSGI server yang disetujui + HTTPS di depannya. |

---

## Ringkasan untuk presenter

Jika ditanya "apakah implementasi sama dengan desain?", jawabannya: **tidak sepenuhnya, dan itu didokumentasikan.**

- D13 dan D14 adalah perubahan **perilaku** yang lahir dari aturan di `AGENTS.md` (edit tidak boleh menduplikasi; histori tidak boleh hilang).
- D15 adalah penyempurnaan **semantik HTTP**.
- D16 adalah keputusan **proses** agar bug tidak tersamarkan.
- D17 adalah penyesuaian **struktur test** terhadap kode nyata.
- D18-D20 adalah konsekuensi **membangun dashboard**: endpoint ikut diselesaikan, aturan baca dibedakan dari aturan tulis, dan angka tidak boleh dihitung terpisah dari daftarnya.
- D21-D22 adalah konsekuensi **membangun halaman rekap/laporan**: form HTML mengirim string kosong, dan filter dari URL tetap harus divalidasi.
- D23 adalah temuan **audit Phase 9**: urutan kronologis riwayat absensi dipertahankan, dan kontrak yang keliru diperbaiki.
- D24 adalah temuan **audit Phase 10**: debugger yang menyala tanpa diminta dimatikan agar default aman.
- D25 adalah keputusan **Phase 12**: container memakai Flask development server karena WSGI server tambahan belum disetujui; batas produksi dinyatakan di README.

Tidak ada perubahan yang dilakukan untuk "mempermudah test". Setiap entri di atas punya test yang menegakkan perilaku barunya.
