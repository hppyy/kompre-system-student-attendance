"""Test konfigurasi: pembacaan flag environment dan default debug."""

import pytest

from app.config import env_flag


@pytest.mark.parametrize("value", ["1", "true", "TRUE", " yes "])
def test_env_flag_accepts_truthy_values(monkeypatch, value):
    monkeypatch.setenv("SAMPLE_FLAG", value)

    assert env_flag("SAMPLE_FLAG") is True


@pytest.mark.parametrize("value", ["", "0", "false", "no", "2"])
def test_env_flag_treats_other_values_as_false(monkeypatch, value):
    monkeypatch.setenv("SAMPLE_FLAG", value)

    assert env_flag("SAMPLE_FLAG") is False


def test_env_flag_defaults_to_false_when_missing(monkeypatch):
    monkeypatch.delenv("SAMPLE_FLAG", raising=False)

    assert env_flag("SAMPLE_FLAG") is False