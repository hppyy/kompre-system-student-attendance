"""Error terstruktur dan helper validasi tingkat aplikasi.

Aturan bentuk input (tipe, panjang, format, rentang) hidup di sini agar
tidak diduplikasi di setiap service. Aturan bisnis yang membutuhkan
database (keunikan, relasi, snapshot kelas) tetap berada di service.
"""

from __future__ import annotations

import re
from datetime import date
from typing import Any

from flask import jsonify, request
from werkzeug.exceptions import HTTPException

#: Status absensi yang diizinkan.
STATUSES: tuple[str, ...] = ("hadir", "izin", "sakit", "alpa")

#: Nilai gender yang diizinkan.
GENDERS: tuple[str, ...] = ("L", "P")

MAX_CLASS_NAME = 50
MAX_FULL_NAME = 100
MAX_NIS = 30
MAX_NOTES = 255

_ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_INTEGER = re.compile(r"^-?\d+$")

#: Batas atas integer bertanda 64-bit yang dapat disimpan SQLite.
MAX_SQLITE_INTEGER = 2**63 - 1

#: Penanda "field tidak dikirim" pada PUT parsial.
MISSING = object()


class ApiError(Exception):
    """Kesalahan yang dikembalikan ke klien sebagai JSON terstruktur."""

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

    def to_dict(self) -> dict[str, Any]:
        error: dict[str, Any] = {"code": self.code, "message": self.message}
        if self.fields:
            error["fields"] = self.fields
        return {"error": error}


def validation_error(field: str, message: str) -> ApiError:
    """ApiError 400 untuk satu field."""
    return ApiError(
        "validation_error",
        "Data yang dikirim tidak valid.",
        http_status=400,
        fields={field: message},
    )


def not_found(label: str) -> ApiError:
    """ApiError 404 untuk resource yang tidak ada."""
    return ApiError("not_found", f"{label} tidak ditemukan.", http_status=404)


# --------------------------------------------------------------------------
# Validasi bentuk input
# --------------------------------------------------------------------------


def as_text(
    value: Any,
    *,
    field: str,
    label: str,
    max_length: int,
    required: bool = True,
) -> str | None:
    """Memvalidasi string dan mengembalikan versi ``strip()``.

    Bila ``required=False`` dan nilainya kosong, hasilnya ``None`` sehingga
    kolom nullable dapat dikosongkan lewat PUT.
    """
    if value is None:
        if required:
            raise validation_error(field, f"{label} wajib diisi.")
        return None

    if not isinstance(value, str):
        raise validation_error(field, f"{label} harus berupa teks.")

    text = value.strip()

    if not text:
        if required:
            raise validation_error(field, f"{label} wajib diisi.")
        return None

    if len(text) > max_length:
        raise validation_error(
            field, f"{label} maksimal {max_length} karakter."
        )

    return text


def as_int(value: Any, *, field: str, label: str, minimum: int = 1) -> int:
    """Memvalidasi bilangan bulat positif (menolak boolean).

    String harus berupa digit dengan tanda minus opsional. Pemeriksaan ini
    ketat agar input seperti ``--1`` tidak lolos ke ``int()`` dan angka di
    luar rentang SQLite ditolak sebagai validasi, bukan error server.
    """
    if value is None or isinstance(value, bool):
        raise validation_error(field, f"{label} wajib berupa bilangan bulat.")

    if isinstance(value, int):
        number = value
    elif isinstance(value, str) and _INTEGER.fullmatch(value.strip()):
        number = int(value.strip())
    else:
        raise validation_error(field, f"{label} wajib berupa bilangan bulat.")

    if number < minimum:
        raise validation_error(field, f"{label} minimal {minimum}.")

    if number > MAX_SQLITE_INTEGER:
        raise validation_error(field, f"{label} terlalu besar.")

    return number


def as_bool(value: Any, *, field: str, label: str) -> bool:
    """Memvalidasi boolean; menerima true/false, 1/0, "true"/"false"."""
    if isinstance(value, bool):
        return value

    if isinstance(value, int) and value in (0, 1):
        return bool(value)

    if isinstance(value, str):
        text = value.strip().lower()
        if text in ("true", "1", "yes"):
            return True
        if text in ("false", "0", "no"):
            return False

    raise validation_error(field, f"{label} harus bernilai true atau false.")


def as_iso_date(
    value: Any,
    *,
    field: str,
    label: str,
    allow_future: bool = True,
    today: date | None = None,
) -> date:
    """Memvalidasi tanggal ISO ``YYYY-MM-DD`` secara ketat."""
    if value is None:
        raise validation_error(field, f"{label} wajib diisi.")

    if not isinstance(value, str):
        raise validation_error(field, f"{label} harus berformat YYYY-MM-DD.")

    text = value.strip()

    if not _ISO_DATE.match(text):
        raise validation_error(field, f"{label} harus berformat YYYY-MM-DD.")

    try:
        parsed = date.fromisoformat(text)
    except ValueError:
        raise validation_error(field, f"{label} bukan tanggal yang valid.") from None

    if not allow_future:
        reference = today or date.today()
        if parsed > reference:
            raise validation_error(
                field, f"{label} tidak boleh tanggal yang akan datang."
            )

    return parsed


def as_status(value: Any) -> str:
    """Menormalkan status absensi menjadi huruf kecil tanpa spasi tepi."""
    if not isinstance(value, str):
        raise validation_error("status", "Status wajib diisi.")

    normalized = value.strip().lower()

    if normalized not in STATUSES:
        raise ApiError(
            "invalid_status",
            "Status harus salah satu dari: hadir, izin, sakit, alpa.",
            http_status=400,
            fields={"status": "nilai tidak dikenal"},
        )

    return normalized


def as_gender(value: Any) -> str | None:
    """Menormalkan gender ke ``L``/``P``; kosong menjadi ``None``."""
    if value is None:
        return None

    if not isinstance(value, str):
        raise validation_error("gender", "Gender harus L atau P.")

    normalized = value.strip().upper()

    if not normalized:
        return None

    if normalized not in GENDERS:
        raise ApiError(
            "invalid_gender",
            "Gender harus L atau P.",
            http_status=400,
            fields={"gender": "nilai tidak dikenal"},
        )

    return normalized


def as_notes(value: Any) -> str | None:
    """Catatan opsional, maksimal 255 karakter, kosong menjadi ``None``."""
    return as_text(
        value,
        field="notes",
        label="Catatan",
        max_length=MAX_NOTES,
        required=False,
    )


def blank_to_none(value: Any) -> Any:
    """Query string kosong (``?class_id=``) berarti "tidak difilter"."""
    if isinstance(value, str) and value.strip() == "":
        return None
    return value


def query_flag(name: str) -> bool:
    """Membaca flag boolean dari query string; default ``False``.

    Nilai yang tidak dikenal diperlakukan sebagai ``False`` karena filter
    ini opsional: parameter yang tidak dikenali tidak boleh membuat
    seluruh halaman gagal.
    """
    return request.args.get(name, "").strip().lower() in ("1", "true", "yes")


def as_payload(payload: Any) -> dict[str, Any]:
    """Memastikan body request berupa objek JSON."""
    if not isinstance(payload, dict):
        raise validation_error("body", "Body request harus berupa objek JSON.")
    return payload


def json_body() -> dict[str, Any]:
    """Mengambil body JSON dari request aktif.

    Content-Type selain JSON ditolak dengan 415 agar klien tahu masalahnya
    adalah format, bukan isi field.
    """
    if not request.is_json:
        raise ApiError(
            "unsupported_media_type",
            "Body request harus berformat application/json.",
            http_status=415,
        )

    return as_payload(request.get_json(silent=True))


# --------------------------------------------------------------------------
# Flask error handler
# --------------------------------------------------------------------------

_HTTP_CODES = {
    400: "validation_error",
    404: "not_found",
    405: "method_not_allowed",
    413: "payload_too_large",
    415: "unsupported_media_type",
}

#: Pesan Indonesia untuk error HTTP bawaan Flask/Werkzeug.
_HTTP_MESSAGES = {
    400: "Permintaan tidak valid.",
    404: "Alamat yang diminta tidak ditemukan.",
    405: "Method tidak didukung untuk alamat ini.",
    413: "Body request melebihi batas ukuran.",
    415: "Body request harus berformat application/json.",
}


def register_error_handlers(app) -> None:
    """Mendaftarkan handler error JSON untuk jalur ``/api``.

    Handler exception umum hanya dipasang saat aplikasi tidak berjalan
    dalam mode testing, sehingga bug tetap terlihat saat menjalankan test.
    """

    @app.errorhandler(ApiError)
    def _handle_api_error(error: ApiError):
        return jsonify(error.to_dict()), error.http_status

    @app.errorhandler(HTTPException)
    def _handle_http_error(error: HTTPException):
        if not request.path.startswith("/api/"):
            return error

        return (
            jsonify(
                {
                    "error": {
                        "code": _HTTP_CODES.get(error.code, "http_error"),
                        "message": _HTTP_MESSAGES.get(
                            error.code, "Terjadi kesalahan pada permintaan."
                        ),
                    }
                }
            ),
            error.code,
        )

    if not app.config.get("TESTING"):

        @app.errorhandler(Exception)
        def _handle_unexpected(error: Exception):
            if isinstance(error, HTTPException):
                return _handle_http_error(error)

            if not request.path.startswith("/api/"):
                raise error

            app.logger.exception("Kesalahan tak terduga pada %s", request.path)
            return (
                jsonify(
                    {
                        "error": {
                            "code": "internal_error",
                            "message": "Terjadi kesalahan pada server.",
                        }
                    }
                ),
                500,
            )
