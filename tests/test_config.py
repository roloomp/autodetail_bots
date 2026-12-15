import pytest
from pydantic import ValidationError

from autodetail_bots.config import DbSettings, Settings

URL = "postgresql+asyncpg://user:pass@localhost:5432/db"


def test_db_settings_do_not_need_bot_token(monkeypatch):
    monkeypatch.delenv("BOT_TOKEN", raising=False)
    monkeypatch.setenv("DATABASE_URL", URL)
    assert DbSettings(_env_file=None).database_url == URL


def test_db_settings_ignore_other_variables_in_env_file(tmp_path, monkeypatch):
    monkeypatch.delenv("BOT_TOKEN", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    env_file = tmp_path / ".env"
    env_file.write_text(f"BOT_TOKEN=123:abc\nDATABASE_URL={URL}\n", encoding="utf-8")
    assert DbSettings(_env_file=env_file).database_url == URL


def test_settings_require_bot_token(monkeypatch):
    monkeypatch.delenv("BOT_TOKEN", raising=False)
    monkeypatch.setenv("DATABASE_URL", URL)
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_settings_read_both_values(monkeypatch):
    monkeypatch.setenv("BOT_TOKEN", "123:abc")
    monkeypatch.setenv("DATABASE_URL", URL)
    settings = Settings(_env_file=None)
    assert settings.bot_token == "123:abc"
    assert settings.database_url == URL
