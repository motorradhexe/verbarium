"""How the application's own engine is set up."""

import pytest

from app.core.config import get_settings
from app.db.session import engine


@pytest.mark.skipif(get_settings().db_backend != "sqlite", reason="SQLite settings")
def test_sqlite_enforces_foreign_keys_and_logs_ahead():
    with engine.connect() as connection:
        assert connection.exec_driver_sql("PRAGMA foreign_keys").scalar() == 1
        assert connection.exec_driver_sql("PRAGMA journal_mode").scalar() == "wal"
