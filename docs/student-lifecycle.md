# Status dan penghapusan siswa

- PUT `/api/students/<id>` dengan `is_active: false` menonaktifkan siswa. Profil dan riwayat absensi tetap tersimpan.
- PUT dengan `is_active: true` mengaktifkan kembali siswa jika kelasnya aktif.
- DELETE menghapus permanen hanya siswa tanpa riwayat absensi; respons 200 dengan `deleted: true`.
- DELETE siswa aktif maupun nonaktif yang memiliki riwayat ditolak dengan HTTP 409, kode `student_has_attendance`. Status dan riwayat tidak berubah.
- Aturan ini menggantikan perilaku lama DELETE siswa yang otomatis menonaktifkan siswa.
- UI menyediakan tombol terpisah dengan dialog konfirmasi Hapus (merah), Nonaktifkan (kuning), dan Aktifkan (hijau). Pesan gagal menampilkan status HTTP.
- Gunakan filter Tampilkan nonaktif untuk melihat dan mengaktifkan kembali siswa nonaktif.
