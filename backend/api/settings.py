"""Environment-backed application settings."""

from __future__ import annotations

from pathlib import Path

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[1]
SQLITE_FALLBACK = BACKEND_ROOT / "local.sqlite3"


class RuntimeSettings(BaseSettings):
    """Shared runtime environment flags."""

    model_config = SettingsConfigDict(extra="ignore")

    app_env: str = Field(
        default="",
        validation_alias=AliasChoices("APP_ENV", "ENVIRONMENT"),
    )

    @property
    def production(self) -> bool:
        return self.app_env.casefold() == "production"


class DatabaseSettings(RuntimeSettings):
    """Database URL selection for production and preview."""

    database_url: str | None = Field(default=None, validation_alias="DATABASE_URL")

    def resolved_url(self) -> str:
        if self.database_url:
            if self.production and not self.database_url.startswith("postgresql"):
                raise RuntimeError("Production requires PostgreSQL over TLS.")
            return self.database_url

        if self.production:
            raise RuntimeError("Production requires DATABASE_URL.")

        return f"sqlite:///{SQLITE_FALLBACK}"


class AuthSettings(RuntimeSettings):
    """Authentication, session and throttling settings."""

    session_lifetime_seconds: int = Field(
        default=28800,
        validation_alias="SESSION_LIFETIME_SECONDS",
    )
    sign_in_max_attempts: int = Field(
        default=5,
        validation_alias="SIGN_IN_MAX_ATTEMPTS",
    )
    sign_in_window_seconds: int = Field(
        default=300,
        validation_alias="SIGN_IN_WINDOW_SECONDS",
    )

    @property
    def cookie_secure(self) -> bool:
        return self.production


class SeedPreviewSettings(RuntimeSettings):
    """Preview login seed and credential display settings."""

    seed_admin_email: str | None = Field(
        default=None,
        validation_alias="SEED_ADMIN_EMAIL",
    )
    seed_admin_password: str | None = Field(
        default=None,
        validation_alias="SEED_ADMIN_PASSWORD",
    )
    seed_admin_role: str = Field(
        default="employee",
        validation_alias="SEED_ADMIN_ROLE",
    )
    seed_initial_login: bool = Field(
        default=False,
        validation_alias="SEED_INITIAL_LOGIN",
    )
    seed_admin_force_reset: bool = Field(
        default=False,
        validation_alias="SEED_ADMIN_FORCE_RESET",
    )
    show_login_credentials: bool = Field(
        default=False,
        validation_alias="SHOW_LOGIN_CREDENTIALS",
    )
