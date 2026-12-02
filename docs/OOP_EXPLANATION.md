# Penjelasan OOP — Sistem Absensi Siswa Sekolah

Dokumen ini menjelaskan penggunaan Object-Oriented Programming (OOP) pada
**Buku Absen Sekolah**, berdasarkan kode yang ada di proyek ini. Contoh berkaitan
dengan kelas/rombel, siswa, dan absensi, bukan transaksi inventaris.

File utama:

- `app/models/entities.py` — dataclass `SchoolClass`, `Student`, dan `Attendance`.
- `app/repositories/classes.py` — `ClassRepository`.
- `app/repositories/students.py` — `StudentRepository`.
- `app/repositories/attendance.py` — `AttendanceRepository`.
- `app/services/class_service.py` — `ClassService`.
- `app/services/student_service.py` — `StudentService`.
- `app/services/attendance_service.py` — `AttendanceService`.
- `app/services/report_service.py` — `ReportService`.
- `app/errors.py` — `ApiError` dan fungsi validasi bersama.
- `tests/test_entities.py`, `tests/test_repositories.py`, dan test service — bukti perilaku.

## 1. Class dan object

**Class** adalah cetakan, sedangkan **object** adalah instance dari cetakan itu.
Contoh berikut dapat dijalankan dari root proyek dengan Python virtualenv:

```python
from app.models import SchoolClass

kelas_a = SchoolClass(
    id=1,
    class_name="VII-A",
    is_active=True,
    created_at="2026-12-02T00:00:00Z",
    updated_at="2026-12-02T00:00:00Z",
)
kelas_b = SchoolClass(
    id=2,
    class_name="VII-B",
    is_active=True,
    created_at="2026-12-02T00:00:00Z",
    updated_at="2026-12-02T00:00:00Z",
)

print(kelas_a.class_name)  # VII-A
print(kelas_b.class_name)  # VII-B
```

Kedua object berasal dari class yang sama, tetapi memiliki data berbeda.
Membuat object ini **tidak menyimpan data ke database**. Nilai ID dan timestamp
di atas hanya contoh; penyimpanan aplikasi dilakukan melalui service/repository.

| Class | Atribut |
|---|---|
| `SchoolClass` | `id`, `class_name`, `is_active`, `created_at`, `updated_at` |
| `Student` | `id`, `nis`, `full_name`, `gender`, `class_id`, `is_active`, `created_at`, `updated_at` |
| `Attendance` | `id`, `student_id`, `class_id`, `attendance_date`, `status`, `notes`, `created_at`, `updated_at` |

Ketiganya memakai `@dataclass(frozen=True)`. Dataclass menghasilkan method seperti
`__init__`, `__repr__`, dan `__eq__`, sehingga constructor tidak perlu ditulis
manual untuk setiap atribut.

### Method `from_row()`

Entity menyediakan factory method untuk mengubah baris SQLite menjadi object:

```python
@classmethod
def from_row(cls, row: Row) -> "SchoolClass":
    return cls(
        id=row["id"],
        class_name=row["class_name"],
        is_active=bool(row["is_active"]),
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )
```

`cls` menunjuk class yang dipanggil. Konversi `bool()` mengubah nilai SQLite
`0`/`1` menjadi `False`/`True`. `ClassRepository` benar-benar menggunakan method
ini saat membaca kelas.

**Batas implementasi:** repository siswa dan absensi terutama mengembalikan
dictionary. Keduanya juga menyediakan helper `to_entity()`, tetapi alur service
utama tidak selalu mengonversi hasil query menjadi entity. Karena itu, tidak
tepat menyebut seluruh aplikasi bekerja hanya dengan object domain.

## 2. Encapsulation

Encapsulation mengelompokkan data dan operasi yang berkaitan, serta menyediakan
batas yang jelas untuk mengakses atau mengubahnya.

### Entity bersifat immutable

Pada proyek ini, atribut entity dapat dibaca secara publik, tetapi assignment
biasa setelah object dibuat ditolak oleh `frozen=True`:

```python
from dataclasses import FrozenInstanceError

try:
    kelas_a.class_name = "VIII-A"
except FrozenInstanceError:
    print("Atribut entity tidak dapat diubah langsung.")
```

Contoh ini melanjutkan object `kelas_a` pada bagian 1. Perubahan data tersimpan
dilakukan melalui service dan repository, bukan dengan assignment pada entity.
Ini adalah pembatasan mutasi object, bukan mekanisme keamanan atau validasi
seluruh aturan bisnis.

### Aturan bisnis berada di service

Entity hanya merepresentasikan data. Constructor dataclass tidak otomatis
memvalidasi status absensi, keberadaan kelas, atau keunikan NIS. Type hint juga
tidak otomatis menolak tipe yang salah saat runtime.

`AttendanceService` mengelompokkan pemeriksaan siswa aktif, kelas aktif,
kecocokan kelas, tanggal, status, dan duplikat sebelum penyimpanan. Helper seperti
`_active_student()` dan `_ensure_not_duplicate()` memakai awalan `_` sebagai
konvensi internal Python, bukan private mutlak.

`StudentService.delete()` menjaga aturan penghapusan: siswa dengan riwayat
ditolak dengan HTTP 409, baik aktif maupun nonaktif. Nonaktifkan dilakukan
melalui pembaruan `is_active`, bukan efek samping DELETE.

Repository membungkus SQL, sedangkan constraint database menjadi perlindungan
terakhir. Contohnya `UNIQUE(student_id, attendance_date)` tetap mencegah duplikat
jika dua request masuk hampir bersamaan.

## 3. Validasi dan exception

Helper di `app/errors.py` digunakan bersama oleh service:

| Helper | Tanggung jawab |
|---|---|
| `as_text()` | Memeriksa teks wajib/opsional, membuang spasi tepi, dan membatasi panjang |
| `as_int()` | Memeriksa bilangan bulat, batas minimum, dan batas integer SQLite |
| `as_bool()` | Mengonversi nilai boolean yang didukung |
| `as_iso_date()` | Memeriksa format dan keabsahan tanggal ISO |
| `as_status()` | Membatasi status ke `hadir`, `izin`, `sakit`, `alpa` |
| `as_notes()` | Memvalidasi catatan opsional |

Contoh yang dapat dijalankan tanpa database:

```python
from app.errors import ApiError, as_int, as_status

print(as_int("12", field="student_id", label="ID siswa"))  # 12
print(as_status("hadir"))  # hadir

try:
    as_int(True, field="student_id", label="ID siswa")
except ApiError as error:
    print(error.http_status)  # 400
    print(error.to_dict())
```

Boolean ditolak untuk ID karena Python menganggap `bool` sebagai turunan `int`.
String angka seperti `"12"` diterima agar nilai dari parameter HTTP dapat
diproses. Angka pecahan dan ID di luar rentang integer SQLite ditolak.

`ApiError` menyimpan `code`, `message`, `http_status`, dan `fields`. Method
`to_dict()` membentuk struktur error yang kemudian digunakan handler HTTP:

```python
error = ApiError(
    "student_has_attendance",
    "Siswa memiliki riwayat absensi dan tidak dapat dihapus.",
    http_status=409,
)
print(error.to_dict())
# {'error': {'code': 'student_has_attendance',
#            'message': 'Siswa memiliki riwayat absensi dan tidak dapat dihapus.'}}
```

Contoh di atas memperlihatkan bentuk object error; pesan DELETE aktual juga
memberikan arahan untuk menggunakan Nonaktifkan. `to_dict()` sendiri tidak
mengirim HTTP: handler aplikasi yang membentuk respons dan statusnya.

## 4. Inheritance

Inheritance berarti sebuah class mewarisi perilaku dari class induk.
Contoh nyata pada proyek ini adalah:

```python
class ApiError(Exception):
    def __init__(
        self,
        code: str,
        message: str,
        http_status: int = 400,
        fields: dict[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.http_status = http_status
        self.fields = dict(fields or {})
```

- `ApiError` mewarisi mekanisme exception dari `Exception`.
- `super().__init__(message)` menginisialisasi bagian induknya.
- Error dapat dilempar dengan `raise`, ditangkap dengan `except ApiError`, dan
  juga dikenali sebagai `Exception`.

`SchoolClass`, `Student`, dan `Attendance` tidak membentuk hierarki inheritance
domain. `@dataclass` adalah decorator, bukan bukti bahwa `Student` mewarisi
`SchoolClass`. Relasi siswa dengan kelas disimpan melalui `class_id`.

Tidak ada subclass `AbsensiHadir`, `AbsensiIzin`, `AbsensiSakit`, atau
`AbsensiAlpa`: keempat status merupakan nilai data pada record absensi.

## 5. Polymorphism dan composition

### Polymorphism

Polymorphism berarti object berbeda dapat digunakan melalui kontrak yang sama,
dengan perilaku sesuai tipe object tersebut.

Contoh terbatas yang sudah didukung struktur proyek adalah `ApiError` dapat
diperlakukan sebagai `Exception`:

```python
from app.errors import ApiError

try:
    raise ApiError("not_found", "Siswa tidak ditemukan.", http_status=404)
except Exception as error:
    print(str(error))  # Siswa tidak ditemukan.
```

Untuk penanganan kesalahan bisnis, aplikasi memakai handler yang lebih spesifik
agar `code`, `fields`, dan `http_status` tetap tersedia.

Proyek ini **belum menggunakan polymorphism domain melalui method yang
di-override oleh beberapa subclass**, seperti contoh transaksi masuk/keluar pada
inventaris. Adanya method bernama `get()` di beberapa repository saja bukan
bukti bahwa aplikasi menggunakannya secara polymorphic.

### Composition: pola yang lebih dominan

Service menyusun pekerjaan dengan bantuan object repository:

```python
class AttendanceService:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self.attendance = AttendanceRepository(connection)
        self.students = StudentRepository(connection)
        self.classes = ClassRepository(connection)
```

Ini merupakan relasi **has-a**: `AttendanceService` memiliki object repository,
bukan **is-a** atau pewarisan dari repository. Ketiganya menerima koneksi yang
sama agar pekerjaan database dapat dikoordinasikan.

Pembagian tanggung jawab:

- Service memutuskan **apakah tindakan diperbolehkan**.
- Repository menangani **bagaimana data dibaca/disimpan**.
- Entity merepresentasikan **data domain** ketika digunakan.
- Route menerjemahkan **request dan response HTTP**.

## 6. Konsep dasar lain yang terlihat di kode

| Konsep | Contoh nyata |
|---|---|
| Variabel/atribut | `student_id`, `class_id`, `self.attendance` |
| Tipe data | `int` untuk ID, `str` untuk status, `bool` untuk aktif, `None` untuk nilai opsional |
| Operator | `==`, `!=`, `<`, `>`, `and`, `or` pada validasi |
| Kondisi | Pemeriksaan siswa tidak ditemukan atau absensi sudah tercatat |
| Fungsi | `as_int()`, `as_status()`, `validation_error()` |
| Instance method | `AttendanceService.create()`, `StudentService.delete()` |
| Class method | `SchoolClass.from_row()` |
| List dan loop | Pemrosesan daftar `entries` saat menyimpan roster |
| Dictionary | Payload API, record siswa/absensi, dan `ApiError.to_dict()` |
| Tuple | `ATTENDANCE_STATUSES` dan `GENDERS` |
| Exception | `ApiError`, `sqlite3.IntegrityError`, `try/except` |
| Penanda khusus | `MISSING = object()` untuk membedakan field PUT yang tidak dikirim dari nilai `None` |

## 7. Mengapa OOP ini memiliki peran nyata

- `ClassRepository` membuat object `SchoolClass` dari hasil query, sehingga
  data kelas memiliki atribut yang jelas dan immutable.
- `AttendanceService` mengoordinasikan validasi serta penyimpanan melalui
  beberapa repository.
- `StudentService` memisahkan perubahan status aktif dari penghapusan permanen.
- `ReportService` mengoordinasikan pengolahan laporan sesuai periode.
- `ApiError` membawa detail kesalahan dari logika aplikasi menuju handler HTTP.

Desain ini memakai **entity sederhana, service, dan repository**, bukan model
domain yang menyimpan seluruh perilaku bisnis pada entity. Perlindungan aturan
absensi merupakan kerja bersama service dan database.

### Bukti dari pengujian

| File test | Perilaku yang diperiksa |
|---|---|
| `tests/test_entities.py` | Konversi baris ke entity, nilai nullable, immutable, konsistensi status/gender dengan schema |
| `tests/test_repositories.py` | Operasi persistence dan hasil query |
| `tests/test_attendance_service.py` | Validasi dan aturan pencatatan absensi |
| `tests/test_attendance_upsert.py` | Penyimpanan roster dan pembaruan catatan yang sudah ada |
| `tests/test_student_service.py` | Pengelolaan siswa dan perlindungan riwayat |
| `tests/test_errors.py` | Helper validasi dan struktur error |
| `tests/test_schema.py` | Constraint dan integritas database |

Contoh nama test yang bisa dicari langsung:
`test_school_class_from_row`, `test_student_from_row`,
`test_attendance_from_row`, dan `test_entities_are_immutable`.

Jalankan pemeriksaan terarah dari root proyek:

```powershell
.\.venv\Scripts\python.exe -m pytest -o addopts="" -q tests/test_entities.py tests/test_errors.py tests/test_student_service.py tests/test_attendance_service.py tests/test_attendance_upsert.py
```

Jumlah test inventaris pada contoh referensi tidak digunakan sebagai hasil
pengujian proyek absensi ini.

## 8. Latihan dan jawaban

1. **Apa perbedaan class `Student` dan object siswa?**
   `Student` adalah definisi struktur; object adalah instance dengan nilai
   atribut siswa tertentu.

2. **Mengapa assignment `kelas_a.class_name = "VIII-A"` gagal?**
   Karena `SchoolClass` memakai `@dataclass(frozen=True)`. Assignment biasa
   menimbulkan `FrozenInstanceError`.

3. **Apakah `frozen=True` otomatis memastikan status absensi valid?**
   Tidak. Ia membatasi perubahan atribut setelah konstruksi. Status diperiksa
   oleh helper/service dan constraint database.

4. **Di mana inheritance terlihat?**
   Pada `ApiError(Exception)`. Entity siswa tidak mewarisi entity kelas.

5. **Apakah empat status absensi merupakan polymorphism?**
   Tidak. Status tersebut adalah nilai string. Tidak ada empat subclass dengan
   override perilaku pencatatan.

6. **Mengapa `AttendanceService` memiliki beberapa repository?**
   Pencatatan absensi perlu membaca siswa, memeriksa kelas, dan menyimpan
   absensi. Composition membagi pekerjaan itu sesuai tanggung jawabnya.

7. **Apa yang terjadi jika siswa ber-riwayat dihapus?**
   Service melempar `ApiError` dengan status 409. Siswa dan riwayat tetap ada;
   status aktif tidak ikut berubah. Gunakan aksi Nonaktifkan jika diperlukan.

8. **Mengapa validasi duplikat tetap membutuhkan UNIQUE database?**
   Pemeriksaan service memberi pesan yang jelas, sedangkan constraint tetap
   menjaga keunikan saat ada request yang bersamaan.

## 9. Alur OOP yang sudah berjalan

### Pencatatan satu absensi

```text
POST /api/attendance
        ↓
Route menerima payload JSON
        ↓
AttendanceService.create(payload)
        ├── StudentRepository: membaca siswa
        ├── ClassRepository: membaca kelas
        ├── validasi aktif, kelas, tanggal, status, catatan, duplikat
        └── AttendanceRepository: menyimpan record
                    ↓
             SQLite + constraint
                    ↓
              Respons JSON
```

Jika validasi gagal, `ApiError` diterjemahkan menjadi respons error terstruktur.
Untuk pencatatan baru melalui `create()`, absensi yang sudah ada ditolak sebagai
duplikat. Untuk roster melalui `save_roster()`, record yang sudah ada diperbarui
dan record baru dibuat dalam satu transaksi atomik: satu entri tidak valid
membatalkan seluruh batch.

`class_id` pada absensi menyimpan konteks kelas saat pencatatan. Riwayat dan
laporan membaca data tersimpan, bukan menghitung dari object contoh di dokumen.

Dengan demikian, OOP pada proyek ini terutama membantu pembagian tanggung jawab
dan koordinasi operasi; aturan integritas tetap dijaga bersama oleh service,
repository, dan SQLite.
