# QA Report — Phase 11 (Automated Testing and QA)

**Tanggal:** 3 Desember 2026
**Commit yang diuji:** `d13c1d1` (akhir Phase 10)
**Lingkungan:** Windows, Python dari `.venv`, server development Flask, SQLite temporer.

## 1. Metode

Dua lapisan pengujian dijalankan terpisah:

1. **Suite otomatis** — `python -m pytest -o addopts="" -q`.
2. **QA black-box** — harness terpisah dari pytest, berbicara ke server Flask asli lewat HTTP
   seperti pengguna, lalu memeriksa database SQLite hasilnya. Database diarahkan ke file
   temporer; `instance/attendance.db` tidak disentuh. Harness berada di
   `C:\Users\ACER\AppData\Local\Temp\opencode\qa_phase11.py` dan **tidak di-commit** karena
   berisi path mesin dan bersifat operasional, bukan bagian dari suite proyek.

**Catatan independensi:** percobaan menugaskan subagent QA terpisah ditolak oleh permission
harness (`Permission denied: subagent`). QA dijalankan inline dengan harness terpisah; dokumen
ini tidak mengklaim adanya agent QA independen yang benar-benar berjalan.

## 2. Hasil

| Lapisan | Hasil |
|---|---|
| Suite pytest | **454 passed** dalam **48,44 s** (24 file) |
| QA black-box | **168 pemeriksaan, 168 lulus, 0 gagal** |
| Log server QA | 0 traceback, 0 respons HTTP 500 |

Tidak ada defect aplikasi yang ditemukan pada QA black-box. Satu defect **dokumentasi**
ditemukan dan diperbaiki (bagian 4).

## 3. Cakupan QA black-box

| Area | Yang diverifikasi | Hasil |
|---|---|---|
| Kelas | Buat/daftar/cari/ambil/ubah; duplikat 409; hapus kelas kosong; hapus kelas berisi siswa aktif 409; hapus kelas berhistori → nonaktif; `include_inactive`; id `0` 400, id non-numerik 404 | Lulus |
| Siswa | Buat dengan/tanpa NIS; NIS duplikat 409 (termasuk milik siswa nonaktif); kelas tidak ada/nonaktif; gender, panjang nama, panjang NIS; pindah kelas; hapus dengan histori → nonaktif; hapus tanpa histori → terhapus | Lulus |
| Absensi | Catat; duplikat 409; tanggal masa depan 400; kelas tidak cocok 400; status salah 400; siswa/kelas nonaktif 400; snapshot kelas setelah siswa pindah; `PUT` parsial, `{}` valid, `created_at` tetap; tabrakan tanggal 409; `DELETE` 405 | Lulus |
| Bulk roster | Buat 3 record; simpan ulang meng-update 3 record tanpa mengubah `id`/`created_at`; status salah membatalkan seluruh batch; siswa ganda 400; kelas tidak cocok 400 | Lulus |
| Filter & urutan | Tanggal, kelas, siswa, status, rentang; batas inklusif; filter kosong = tanpa filter; `date` dicampur rentang 400; urutan kronologis `attendance_date, id` | Lulus |
| Dashboard | Hitungan per status, `recorded`, `unrecorded` dan daftarnya; hitungan kelas/siswa aktif; tanggal masa depan boleh dibaca; mode rentang (`unrecorded = null`); `date` + rentang 400 | Lulus |
| Rekap & laporan | Total dan persentase; `by_student`/`by_class`; satu hari; weekly Senin–Minggu (2–8 Nov 2026); monthly; periode kosong; validasi rentang/periode | Lulus |
| Error HTTP | 404, 405, 413 (>1 MB), 415, JSON rusak 400, envelope konsisten, tanpa traceback/SQL di body | Lulus |
| Halaman HTML | Dashboard, kelas, detail kelas nonaktif, siswa aktif + `include_inactive`, detail siswa nonaktif, input absensi kelas nonaktif (pesan "tidak aktif"), riwayat, rekap, laporan + tombol cetak, CSS `@media print`, halaman 404 | Lulus |
| XSS | Nama `<b>QA</b>` dirender sebagai `&lt;b&gt;QA&lt;/b&gt;`, tag mentah tidak muncul | Lulus |
| Integritas DB | 6 baris absensi sesuai API; tidak ada siswa/absensi yatim; tidak ada duplikat siswa+tanggal; index unik ada; FK `attendance` → `students` + `classes` | Lulus |

## 4. Temuan

### D-QA-1 — Dokumentasi memakai kode error yang tidak ada (diperbaiki)

- **Reproduksi:** `POST /api/attendance` dengan `attendance_date` `2026-12-10` (masa depan)
  mengembalikan **400 `validation_error`**.
- **Kontradiksi:** `docs/api-specification.md` baris 57 dan `docs/test-plan.md` baris 42
  menyebut **400 `invalid_date`**, padahal baris 43 dokumen yang sama menyatakan tidak ada
  kode `invalid_date`. Implementasi (`as_iso_date`) memang memakai `validation_error`.
- **Perbaikan:** kedua baris diubah menjadi `validation_error`. Tidak ada perubahan kode.

### Kesalahan harness (bukan defect aplikasi)

Pada iterasi pertama, delapan assertion gagal karena kesalahan penulis harness, bukan perilaku
aplikasi. Aplikasi **tidak** diubah untuk menyesuaikan ekspektasi yang salah.

1. Tanggal `2026-11-08` (hari Minggu) diperlakukan seolah `2026-11-03`, sehingga hitungan
   rentang salah. Ekspektasi dikoreksi: 2–3 Nov = 5 record, 3–8 Nov = 4 record.
2. `/students` setelah semua siswa dinonaktifkan tidak memuat "Ayu" — ini perilaku benar
   (default hanya siswa aktif). Assertion diubah untuk menguji default **dan**
   `include_inactive=true`.
3. Harness memanggil `api_error(..., raw=...)` padahal parameter itu belum ada; harness
   diperbaiki.

## 5. Batas QA

- Tidak memakai browser driver: HTML diverifikasi lewat HTTP dan assertion teks, bukan
  rendering visual atau interaksi JavaScript.
- Tidak menguji request paralel/race; keunikan siswa+tanggal diverifikasi di level DB.
- Tidak menguji performa/load dan tidak ada pengujian autentikasi (fitur ini memang tidak ada).
- Tidak menguji Docker (Phase 12) dan tidak menjalankan server produksi.

## 6. Perintah

```bash
# suite otomatis
python -m pytest -o addopts="" -q                       # 454 passed in 48.44s

# QA black-box (harness temporer, tidak di-commit)
python C:\Users\ACER\AppData\Local\Temp\opencode\qa_phase11.py   # 168/168 lulus
```

Harness membuat database baru di `C:\Users\ACER\AppData\Local\Temp\opencode\qa11-live.db`,
menjalankan `flask init-db`, menyalakan server pada port bebas (mulai 5093), lalu mematikan
server di blok `finally`.