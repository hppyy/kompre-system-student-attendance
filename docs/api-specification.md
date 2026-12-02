# API Specification — School Student Attendance Management System

Semua endpoint berprefix `/api` dan mengembalikan **JSON**. Id pada path memakai konverter `int:` agar `/api/attendance/recap` tidak bentrok dengan `/api/attendance/<id>`.

Tanggal selalu ISO `YYYY-MM-DD`. Boolean dikirim sebagai `true`/`false`.

---

## 1. Error envelope

Semua error `/api` memakai bentuk yang sama:

```json
{
  "error": {
    "code": "duplicate_attendance",
    "message": "Absensi siswa ini pada 2026-12-02 sudah tercatat.",
    "fields": { "student_id": "sudah tercatat pada tanggal tersebut" }
  }
}
```

`fields` opsional dan hanya berisi field yang gagal validasi. Body error tidak pernah memuat traceback. Pesan `message` berbahasa Indonesia; `code` tetap bahasa Inggris agar stabil untuk klien.

| HTTP | `code` | Kapan |
|---|---|---|
| 400 | `validation_error` | field wajib kosong, format salah, nilai di luar aturan |
| 400 | `invalid_status` | status bukan salah satu dari 4 nilai |
| 400 | `invalid_gender` | gender bukan `L`/`P` |
| 400 | `invalid_range` | `start_date > end_date` atau hanya satu batas dikirim |
| 400 | `class_mismatch` | `class_id` tidak sama dengan kelas siswa saat ini |
| 400 | `inactive_reference` | siswa/kelas yang dirujuk nonaktif |
| 404 | `not_found` | id pada path tidak ada |
| 405 | `method_not_allowed` | method tidak didukung |
| 409 | `duplicate_attendance` | absensi siswa+tanggal sudah ada |
| 409 | `duplicate_class` | `class_name` sudah dipakai |
| 409 | `duplicate_nis` | NIS sudah dipakai |
| 409 | `class_not_empty` | kelas masih memiliki siswa **aktif** (lihat D14) |
| 413 | `payload_too_large` | body melebihi `MAX_CONTENT_LENGTH` (1 MB) |
| 415 | `unsupported_media_type` | body bukan `application/json` (lihat D15) |
| 500 | `internal_error` | kegagalan tak terduga, pesan generik |

Catatan: **tidak ada** kode `invalid_date` tersendiri. Tanggal yang salah format atau mustahil (mis. `2026-02-30`) dilaporkan sebagai `validation_error` dengan `fields` menunjuk `start_date`/`end_date`/`attendance_date`.

Pesan `message` untuk error bawaan Flask (404, 405, 413, 415) juga berbahasa Indonesia dan tidak memuat detail internal. Contoh: `"Alamat yang diminta tidak ditemukan."`, `"Method tidak didukung untuk alamat ini."`.

## 2. Tabel validasi

| Field | Aturan | Error |
|---|---|---|
| `class_name` | wajib, `strip()`, 1–50 char, unik global | 400 `validation_error` / 409 `duplicate_class` |
| `full_name` | wajib, `strip()`, 1–100 char | 400 `validation_error` |
| `nis` | opsional, 1–30 char, unik global, kosong → `null` | 400 / 409 `duplicate_nis` |
| `gender` | opsional, `L` atau `P` (case-insensitive), disimpan uppercase | 400 `invalid_gender` |
| `class_id` | wajib, integer, harus ada & aktif | 400 `validation_error` / `inactive_reference` |
| `student_id` | wajib, integer, harus ada & aktif | 400 `validation_error` / `inactive_reference` |
| `attendance_date` | wajib, ISO valid, tidak boleh masa depan | 400 `validation_error` |
| `status` | wajib, salah satu `hadir`/`izin`/`sakit`/`alpa` setelah `strip().lower()` | 400 `invalid_status` |
| `notes` | opsional, maks 255 char, kosong → `null` | 400 `validation_error` |
| `is_active` | opsional, boolean | 400 `validation_error` |
| `start_date`/`end_date` | wajib berpasangan, `start_date <= end_date` | 400 `invalid_range` |
| `period` | `weekly` / `monthly` / `custom` | 400 `validation_error` |

Semantik **PUT**: update parsial. Field yang tidak dikirim tidak berubah; mengirim `null` mengosongkan field nullable (`nis`, `notes`, `gender`). Body `{}` valid dan tidak mengubah apa pun (tetap **200**).

Aturan query string untuk seluruh endpoint baca:

- Nilai kosong (`?class_id=`, `?date=`) dianggap **tidak dikirim**, bukan filter kosong. Ini agar form HTML dengan opsi "Semua …" berperilaku benar.
- `include_inactive` bernilai `true`/`1`/`yes` (case-insensitive) → sertakan nonaktif; nilai lain atau kosong → `false`. Filter ini opsional, jadi nilai tak dikenal tidak menghasilkan 400.
- Filter id (`class_id`, `student_id`) yang bukan bilangan bulat positif → **400** `validation_error`. Id yang valid tetapi tidak ada datanya → **200** dengan hasil kosong.
- Body dengan `Content-Type: application/json` tetapi JSON rusak → **400** `validation_error`; `Content-Type` selain JSON → **415**.

Id pada path memakai konverter `int:` dan dimulai dari 1. Id `0` pada path → **400** `validation_error`; segmen non-numerik (mis. `/api/classes/abc`) tidak cocok dengan route → **404** `not_found`.

Semua endpoint yang mengembalikan array JSON di level atas terurut `id ASC` tanpa pagination, **kecuali** riwayat absensi (`GET /api/attendance`) yang terurut `attendance_date ASC, id ASC` agar kronologis.

## 3. Classes

### `GET /api/classes`
Query: `q` (cari di `class_name`, case-insensitive), `include_inactive` (`true` untuk menyertakan nonaktif; default `false`).

```json
[
  { "id": 1, "class_name": "VII-A", "is_active": true,
    "created_at": "2026-12-02T10:00:00Z", "updated_at": "2026-12-02T10:00:00Z" }
]
```

### `POST /api/classes`
```json
{ "class_name": "VII-A" }
```
→ **201** dengan objek kelas. `class_name` duplikat → **409** `duplicate_class`.

### `GET /api/classes/<int:id>`
→ **200** objek kelas, atau **404** `not_found`.

### `PUT /api/classes/<int:id>`
```json
{ "class_name": "VII-B", "is_active": true }
```
Semua field opsional. → **200** objek kelas terbaru.
Jika `is_active` diubah menjadi `false` saat masih ada siswa aktif, response **409** `class_not_empty`; pindahkan atau nonaktifkan siswa terlebih dahulu.

### `DELETE /api/classes/<int:id>`
| Kondisi | Response |
|---|---|
| masih ada siswa **aktif** | **409** `class_not_empty` |
| masih ada siswa **nonaktif**, atau ada histori absensi | **200** `{ "id": 1, "deactivated": true }` |
| tanpa siswa (aktif/nonaktif) dan tanpa histori | **200** `{ "id": 1, "deleted": true }` |

Kelas yang hanya berisi siswa nonaktif tidak dianggap "terisi" untuk 409, tetapi tetap **dideaktivasi** karena baris siswa dilindungi `ON DELETE RESTRICT` (D14).

## 4. Students

### `GET /api/students`
Query: `class_id`, `q` (cari di `full_name` dan `nis`), `include_inactive` (default `false`).

```json
[
  { "id": 12, "nis": "2026001", "full_name": "Ayu Lestari", "gender": "P",
    "class_id": 3, "class_name": "VII-A", "is_active": true,
    "created_at": "2026-12-02T10:00:00Z", "updated_at": "2026-12-02T10:00:00Z" }
]
```

### `POST /api/students`
```json
{ "nis": "2026001", "full_name": "Ayu Lestari", "gender": "P", "class_id": 3 }
```
→ **201** objek siswa. `nis` duplikat → **409** `duplicate_nis`.

### `GET /api/students/<int:id>`
→ **200** objek siswa (termasuk `class_name`), atau **404**.

### `PUT /api/students/<int:id>`
Semua field opsional, termasuk `class_id` (pindah kelas) dan `is_active`.
→ **200** objek siswa terbaru.
`is_active=true` hanya diterima bila kelas siswa aktif; bila tidak, response **400** `inactive_reference`.

### `DELETE /api/students/<int:id>`
| Kondisi | Response |
|---|---|
| ada histori absensi | **200** `{ "id": 12, "deactivated": true }` |
| tanpa histori | **200** `{ "id": 12, "deleted": true }` |

## 5. Attendance

### `GET /api/attendance`
Query: `date`, `class_id`, `student_id`, `status`, `start_date`, `end_date`.

```json
[
  { "id": 101, "student_id": 12, "student_name": "Ayu Lestari", "nis": "2026001",
    "class_id": 3, "class_name": "VII-A", "attendance_date": "2026-12-02",
    "status": "hadir", "notes": null,
    "created_at": "2026-12-02T10:05:00Z", "updated_at": "2026-12-02T10:05:00Z" }
]
```

`date` dan `start_date`/`end_date` tidak boleh dicampur dalam satu request → 400 `validation_error`.

### `POST /api/attendance`
```json
{ "student_id": 12, "class_id": 3, "attendance_date": "2026-12-02",
  "status": "hadir", "notes": null }
```
→ **201** objek absensi.
- duplikat siswa+tanggal → **409** `duplicate_attendance`
- `class_id` ≠ kelas siswa saat ini → **400** `class_mismatch`
- siswa/kelas tidak ada atau nonaktif → **400**

### `POST /api/attendance/bulk`
Simpan roster satu kelas untuk satu tanggal. **Upsert**, bukan insert-only.

```json
{
  "class_id": 3,
  "attendance_date": "2026-12-02",
  "entries": [
    { "student_id": 12, "status": "hadir", "notes": null },
    { "student_id": 13, "status": "sakit", "notes": "Demam" }
  ]
}
```
→ **201**
```json
{
  "saved": 2,
  "created": 1,
  "updated": 1,
  "records": [ ...objek absensi... ]
}
```

Perilaku per entri:

| Kondisi `(student_id, attendance_date)` | Aksi | Dihitung sebagai |
|---|---|---|
| belum ada | `INSERT` | `created` |
| sudah ada | `UPDATE` di tempat — `id` dan `created_at` **tidak berubah** | `updated` |

Seluruh batch berjalan dalam **satu transaksi**. Satu entri tidak valid (status salah, siswa nonaktif, `class_id` tidak cocok, siswa ganda dalam payload) → seluruh batch dibatalkan dan **tidak ada baris yang berubah** → 400.

Menyimpan ulang tanggal yang sama **tidak** menghasilkan 409. Ini perbedaan yang disengaja dari `POST /api/attendance` biasa; lihat D13 di `docs/implementation-notes.md`.

### `GET /api/attendance/<int:id>`
→ **200** objek absensi, atau **404**.

### `PUT /api/attendance/<int:id>`
Semua field opsional (`student_id`, `class_id`, `attendance_date`, `status`, `notes`). Memperbarui record yang sama; `id` tidak berubah.
→ **200** objek absensi. Bila perubahan menabrak record lain → **409** `duplicate_attendance`.

### Tidak ada `DELETE /api/attendance/<int:id>`
Koreksi dilakukan dengan PUT agar histori tidak hilang. Endpoint ini sengaja tidak disediakan.

## 6. Recap

### `GET /api/attendance/recap`
Query wajib: `start_date`, `end_date`. Opsional: `class_id`, `student_id`.

```json
{
  "start_date": "2026-12-01",
  "end_date": "2026-12-31",
  "class_id": null,
  "student_id": null,
  "total": 30,
  "by_status": { "hadir": 25, "izin": 2, "sakit": 1, "alpa": 2 },
  "percentage": { "hadir": 83.33, "izin": 6.67, "sakit": 3.33, "alpa": 6.67 },
  "by_student": [
    { "student_id": 12, "nis": "2026001", "full_name": "Ayu Lestari",
      "class_id": 3, "class_name": "VII-A",
      "hadir": 10, "izin": 0, "sakit": 0, "alpa": 1, "total": 11,
      "percentage": { "hadir": 90.91, "izin": 0.0, "sakit": 0.0, "alpa": 9.09 } }
  ]
}
```

Aturan: semua status selalu ada (zero-filled); `percentage = round(100*count/total, 2)`; `total = 0` → `0.0` dan response tetap **200**. Rekap per kelas memakai `attendance.class_id` (snapshot), bukan kelas siswa saat ini. `class_id` dan `student_id` pada response menggemakan filter yang dipakai (`null` bila tidak difilter). Nilai query kosong (`?class_id=`) dianggap tidak difilter; nilai non-numerik → **400** `validation_error`. `start_date == end_date` valid (satu hari, kedua batas inklusif).

## 7. Report

### `GET /api/attendance/report`
Query: `period` (`weekly` | `monthly` | `custom`), `date` (untuk weekly/monthly; default hari ini), `start_date` + `end_date` (wajib untuk `custom`), `class_id` opsional. Bila `period` tidak dikirim, nilainya dianggap `custom` sehingga `start_date` dan `end_date` wajib ada; tanpa keduanya → **400** `invalid_range`.

- `weekly`: Senin–Minggu pada minggu yang memuat `date` (bila `date` hari Minggu, minggu tetap mulai Senin sebelumnya).
- `monthly`: tanggal 1 sampai akhir bulan dari `date`, termasuk Februari kabisat.
- `custom`: memakai `start_date` dan `end_date` apa adanya (inklusif).

```json
{
  "period": "monthly",
  "start_date": "2026-12-01",
  "end_date": "2026-12-31",
  "class_id": null,
  "totals": { "hadir": 250, "izin": 12, "sakit": 8, "alpa": 5, "recorded": 275 },
  "percentage": { "hadir": 90.91, "izin": 4.36, "sakit": 2.91, "alpa": 1.82 },
  "by_class": [
    { "class_id": 3, "class_name": "VII-A",
      "totals": { "hadir": 120, "izin": 5, "sakit": 3, "alpa": 2, "recorded": 130 },
      "percentage": { "hadir": 92.31, "izin": 3.85, "sakit": 2.31, "alpa": 1.54 } }
  ],
  "by_status": { "hadir": 250, "izin": 12, "sakit": 8, "alpa": 5 }
}
```

Periode tanpa data → **200** dengan semua total 0.

## 8. Dashboard

### `GET /api/dashboard`
Query: `date` (default hari ini) **atau** `start_date` + `end_date`.

```json
{
  "date": "2026-12-02",
  "start_date": "2026-12-02",
  "end_date": "2026-12-02",
  "classes": { "total": 4, "active": 4 },
  "students": { "total": 96, "active": 94 },
  "attendance": { "hadir": 80, "izin": 5, "sakit": 3, "alpa": 2,
                  "recorded": 90, "unrecorded": 4 },
  "unrecorded_students": [
    { "id": 15, "nis": "2026010", "full_name": "Budi Santoso", "gender": "L",
      "class_id": 3, "class_name": "VII-A", "is_active": true,
      "created_at": "2026-12-02T10:00:00Z", "updated_at": "2026-12-02T10:00:00Z" }
  ],
  "percentage": { "hadir": 88.89, "izin": 5.56, "sakit": 3.33, "alpa": 2.22 }
}
```

Aturan:

- Mode satu hari: `date` berisi tanggal terpilih; `start_date` dan `end_date` sama dengan `date`.
- Mode rentang: `date` bernilai `null`, `unrecorded` bernilai `null`, dan `unrecorded_students` bernilai `[]`, karena "belum tercatat" tidak punya satu acuan hari.
- `unrecorded` adalah `len(unrecorded_students)`, bukan `students.active - recorded`. Daftar berasal dari satu query `NOT EXISTS` sehingga angka dan daftar tidak mungkin berbeda (D20).
- `unrecorded_students` hanya berisi siswa aktif, terurut `class_name`, lalu `full_name`.
- Mengirim `date` bersama `start_date`/`end_date` → **400** `validation_error`.
- Tanggal masa depan boleh dibaca (hasilnya nol), berbeda dari pencatatan absensi yang menolaknya (D19).

## 9. Contoh pemakaian

```bash
curl -X POST http://localhost:5000/api/classes \
  -H "Content-Type: application/json" \
  -d '{"class_name":"VII-A"}'

curl -X POST http://localhost:5000/api/students \
  -H "Content-Type: application/json" \
  -d '{"nis":"2026001","full_name":"Ayu Lestari","gender":"P","class_id":1}'

curl -X POST http://localhost:5000/api/attendance \
  -H "Content-Type: application/json" \
  -d '{"student_id":1,"class_id":1,"attendance_date":"2026-12-02","status":"hadir"}'

curl "http://localhost:5000/api/attendance/recap?start_date=2026-12-01&end_date=2026-12-31"
```
