"""Test helper validasi dan handler error JSON."""

from datetime import date

import pytest

from app.errors import (
    ApiError,
    as_bool,
    as_gender,
    as_int,
    as_iso_date,
    as_notes,
    as_status,
    as_text,
)


def test_api_error_serializes_code_and_message():
    error = ApiError("duplicate_attendance", "Sudah tercatat.", http_status=409)

    assert error.to_dict() == {
        "error": {"code": "duplicate_attendance", "message": "Sudah tercatat."}
    }
    assert error.http_status == 409


def test_api_error_includes_fields_when_present():
    error = ApiError(
        "validation_error", "Tidak valid.", fields={"status": "nilai tidak dikenal"}
    )

    assert error.to_dict()["error"]["fields"] == {"status": "nilai tidak dikenal"}


def test_as_text_strips_and_returns_value():
    assert as_text("  VII-A  ", field="class_name", label="Nama kelas", max_length=50) == "VII-A"


def test_as_text_rejects_empty_required():
    with pytest.raises(ApiError):
        as_text("   ", field="class_name", label="Nama kelas", max_length=50)


def test_as_text_rejects_too_long():
    with pytest.raises(ApiError):
        as_text("x" * 51, field="class_name", label="Nama kelas", max_length=50)


def test_as_text_optional_empty_becomes_none():
    assert as_text(
        "  ", field="nis", label="NIS", max_length=30, required=False
    ) is None


def test_as_text_rejects_non_string():
    with pytest.raises(ApiError):
        as_text(123, field="class_name", label="Nama kelas", max_length=50)


def test_as_int_accepts_int_and_numeric_string():
    assert as_int(5, field="class_id", label="Kelas") == 5
    assert as_int("7", field="class_id", label="Kelas") == 7


@pytest.mark.parametrize("raw", [None, True, False, "abc", 1.5, 0, -3])
def test_as_int_rejects_invalid(raw):
    with pytest.raises(ApiError):
        as_int(raw, field="class_id", label="Kelas")


@pytest.mark.parametrize("raw", ["--1", "---5", "9" * 30, 2**63])
def test_as_int_rejects_malformed_or_oversized(raw):
    with pytest.raises(ApiError):
        as_int(raw, field="class_id", label="Kelas")


def test_as_bool_accepts_common_forms():
    assert as_bool(True, field="is_active", label="Aktif") is True
    assert as_bool(0, field="is_active", label="Aktif") is False
    assert as_bool("false", field="is_active", label="Aktif") is False
    assert as_bool(" TRUE ", field="is_active", label="Aktif") is True


def test_as_bool_rejects_other_values():
    with pytest.raises(ApiError):
        as_bool("mungkin", field="is_active", label="Aktif")


def test_as_iso_date_parses_valid_date():
    assert as_iso_date("2026-12-02", field="d", label="Tanggal") == date(2026, 12, 2)


@pytest.mark.parametrize(
    "raw", ["2026-02-30", "02-12-2026", "2026-13-01", "", None, 20261202]
)
def test_as_iso_date_rejects_invalid(raw):
    with pytest.raises(ApiError):
        as_iso_date(raw, field="d", label="Tanggal")


def test_as_iso_date_rejects_future_when_disallowed():
    with pytest.raises(ApiError):
        as_iso_date(
            "2026-12-03",
            field="d",
            label="Tanggal",
            allow_future=False,
            today=date(2026, 12, 2),
        )


def test_as_iso_date_accepts_today_when_future_disallowed():
    assert as_iso_date(
        "2026-12-02",
        field="d",
        label="Tanggal",
        allow_future=False,
        today=date(2026, 12, 2),
    ) == date(2026, 12, 2)


@pytest.mark.parametrize("raw", ["hadir", "Hadir", " HADIR "])
def test_as_status_normalizes(raw):
    assert as_status(raw) == "hadir"


@pytest.mark.parametrize("raw", ["bolos", "", None, 5])
def test_as_status_rejects_invalid(raw):
    with pytest.raises(ApiError) as error:
        as_status(raw)

    assert error.value.http_status == 400


@pytest.mark.parametrize("raw,expected", [("l", "L"), ("P", "P"), (" p ", "P")])
def test_as_gender_normalizes(raw, expected):
    assert as_gender(raw) == expected


def test_as_gender_empty_is_none():
    assert as_gender("  ") is None
    assert as_gender(None) is None


def test_as_gender_rejects_unknown_value():
    with pytest.raises(ApiError) as error:
        as_gender("X")

    assert error.value.code == "invalid_gender"


def test_as_notes_trims_and_allows_none():
    assert as_notes("  Demam  ") == "Demam"
    assert as_notes(None) is None
    assert as_notes("") is None
