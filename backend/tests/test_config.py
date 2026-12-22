"""Production settings refuse what only belongs on a developer machine."""

import pytest
from pydantic import ValidationError
from sqlalchemy.engine import make_url

from app.core.config import Settings

SECURE_POSTGRES = {
    "environment": "production",
    "session_cookie_secure": True,
    "db_backend": "postgres",
    "postgres_password": "a long and private password",
}


def make(**values: object) -> Settings:
    # _env_file=None: the developer's own .env must not leak into the test.
    return Settings(_env_file=None, **values)  # type: ignore[call-arg]


def test_development_accepts_the_defaults() -> None:
    settings = make(environment="development")
    assert settings.session_cookie_secure is False


def test_production_with_secure_settings_starts() -> None:
    assert make(**SECURE_POSTGRES).environment == "production"


def test_production_refuses_an_insecure_cookie() -> None:
    with pytest.raises(ValidationError, match="SESSION_COOKIE_SECURE"):
        make(**{**SECURE_POSTGRES, "session_cookie_secure": False})


@pytest.mark.parametrize("password", ["", "verbarium"])
def test_production_refuses_a_missing_or_default_password(password: str) -> None:
    with pytest.raises(ValidationError, match="POSTGRES_PASSWORD"):
        make(**{**SECURE_POSTGRES, "postgres_password": password})


def test_a_full_database_url_replaces_the_password_check() -> None:
    settings = make(
        **{**SECURE_POSTGRES, "postgres_password": ""},
        database_url="postgresql+psycopg://app:secret@db.internal/verbarium",
    )
    assert settings.sqlalchemy_url.startswith("postgresql+psycopg://app:")


def test_production_on_sqlite_needs_no_database_password() -> None:
    settings = make(environment="production", session_cookie_secure=True, db_backend="sqlite")
    assert settings.sqlalchemy_url.startswith("sqlite")


def test_both_problems_are_reported_together() -> None:
    with pytest.raises(ValidationError) as caught:
        make(environment="production", db_backend="postgres", postgres_password="")
    message = str(caught.value)
    assert "SESSION_COOKIE_SECURE" in message
    assert "POSTGRES_PASSWORD" in message


@pytest.mark.parametrize("password", ["p@ss", "100%25", "a/b:c?d#e", "plain+word=="])
def test_special_characters_in_the_password_survive(password: str) -> None:
    settings = make(
        db_backend="postgres",
        database_url=None,
        postgres_host="db",
        postgres_db="terms",
        postgres_password=password,
    )

    url = make_url(settings.sqlalchemy_url)

    assert (url.host, url.password, url.database) == ("db", password, "terms")
