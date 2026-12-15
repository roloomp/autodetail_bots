from pydantic_settings import BaseSettings, SettingsConfigDict


class DbSettings(BaseSettings):
    """Настройки базы. Нужны и боту, и Alembic (миграциям токен Telegram не нужен)."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str


class Settings(DbSettings):
    """Все настройки бота."""

    bot_token: str
