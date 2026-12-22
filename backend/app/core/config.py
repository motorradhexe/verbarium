"""Application configuration.

All settings are read from environment variables (see `.env.example` in the
repository root). Nothing here is Verbarium-domain specific yet — this is the
scaffolding every later feature hangs off.

In `production` the settings refuse combinations that only make sense on a
developer machine, so a misconfigured deployment fails at start-up instead of
running insecurely.
"""

import json
from functools import lru_cache
from typing import Annotated, Literal

from pydantic import Field, computed_field, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict
from sqlalchemy.engine import URL

#: The password docker-compose.yml uses for development. Refused in production.
DEV_POSTGRES_PASSWORD = "verbarium"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="VERBARIUM_",
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- Application ---------------------------------------------------
    app_name: str = "Verbarium"
    version: str = "0.1.0"
    environment: Literal["development", "production"] = "development"
    log_level: str = "info"

    # --- API -----------------------------------------------------------
    api_prefix: str = "/api"
    # `NoDecode` keeps pydantic-settings from JSON-parsing the raw value, so
    # the validator below can accept a plain comma-separated list.
    cors_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://localhost:5173"]
    )

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _split_cors_origins(cls, value: object) -> object:
        """Accept `a,b` as well as a JSON list `["a", "b"]`."""
        if isinstance(value, str):
            raw = value.strip()
            if raw.startswith("["):
                return json.loads(raw)
            return [origin.strip() for origin in raw.split(",") if origin.strip()]
        return value

    # --- Sessions ------------------------------------------------------
    session_cookie_name: str = "verbarium_session"
    session_lifetime_hours: int = 24 * 14
    #: Must be true when served over HTTPS, which is every real deployment.
    #: Off by default so that plain-HTTP local development works.
    session_cookie_secure: bool = False
    #: Minimum password length. No composition rules — length is what helps.
    min_password_length: int = 12
    #: Failed sign-ins per address before further attempts are refused. → D22
    login_max_failures: int = 5
    #: Window over which failures are counted, and so the longest lockout.
    login_failure_window_minutes: int = 15

    # --- Database ------------------------------------------------------
    # `sqlite` is the default for single-user and development setups,
    # `postgres` is recommended for team deployments.
    db_backend: Literal["sqlite", "postgres"] = "sqlite"

    # Full SQLAlchemy URL. When set, it wins over the individual settings
    # below — useful for managed databases or unusual connection options.
    database_url: str | None = None

    sqlite_path: str = "./data/verbarium.db"

    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_user: str = "verbarium"
    postgres_password: str = DEV_POSTGRES_PASSWORD
    postgres_db: str = "verbarium"

    @computed_field  # type: ignore[prop-decorator]
    @property
    def sqlalchemy_url(self) -> str:
        """The effective database URL used by the engine."""
        if self.database_url:
            return self.database_url
        if self.db_backend == "postgres":
            # Escapes user and password, so `@`, `%`, or `/` in a generated
            # password does not change what the URL means.
            return URL.create(
                "postgresql+psycopg",
                username=self.postgres_user,
                password=self.postgres_password,
                host=self.postgres_host,
                port=self.postgres_port,
                database=self.postgres_db,
            ).render_as_string(hide_password=False)
        return f"sqlite+pysqlite:///{self.sqlite_path}"

    @model_validator(mode="after")
    def _refuse_insecure_production(self) -> "Settings":
        if self.environment != "production":
            return self
        problems = []
        if not self.session_cookie_secure:
            problems.append(
                "VERBARIUM_SESSION_COOKIE_SECURE must be true: without it the "
                "session cookie is also sent over plain HTTP"
            )
        uses_postgres_settings = self.db_backend == "postgres" and not self.database_url
        if uses_postgres_settings and self.postgres_password in ("", DEV_POSTGRES_PASSWORD):
            problems.append(
                "VERBARIUM_POSTGRES_PASSWORD must be set, and not to the "
                "development default"
            )
        if problems:
            raise ValueError(
                "Refusing to start in production: " + "; ".join(problems) + "."
            )
        return self


@lru_cache
def get_settings() -> Settings:
    """Cached settings instance — import this, not `Settings()` directly."""
    return Settings()
