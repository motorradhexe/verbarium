"""Migration tests.

The model tests build their schema with `create_all`. That says nothing about
whether the migrations produce the same thing — and the migrations are what
actually runs against a deployed database.
"""

import os
import subprocess
import sys
import uuid
from pathlib import Path

import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import create_engine, inspect, text

from app.db.base import Base

BACKEND_DIR = Path(__file__).resolve().parent.parent

EXPECTED_TABLES = {
    "workspace_settings",
    "languages",
    "users",
    "domains",
    "concepts",
    "concept_domains",
    "term_entries",
    "designations",
    "change_history",
    "review_comments",
}


def run_alembic(*args: str, database: Path, check: bool = True) -> subprocess.CompletedProcess:
    result = subprocess.run(
        [sys.executable, "-m", "alembic", *args],
        cwd=BACKEND_DIR,
        env={
            **os.environ,
            "VERBARIUM_DB_BACKEND": "sqlite",
            "VERBARIUM_SQLITE_PATH": str(database),
        },
        capture_output=True,
        text=True,
    )
    if check and result.returncode != 0:
        pytest.fail(f"alembic {' '.join(args)} failed:\n{result.stdout}\n{result.stderr}")
    return result


@pytest.fixture
def migrated_database(tmp_path) -> Path:
    database = tmp_path / "migrated.db"
    run_alembic("upgrade", "head", database=database)
    return database


def test_upgrade_creates_every_table(migrated_database: Path):
    engine = create_engine(f"sqlite+pysqlite:///{migrated_database}")

    tables = set(inspect(engine).get_table_names())

    assert EXPECTED_TABLES <= tables


def test_the_migrated_schema_matches_the_models(migrated_database: Path):
    """Catches a model change that nobody generated a migration for."""
    engine = create_engine(f"sqlite+pysqlite:///{migrated_database}")

    with engine.connect() as connection:
        context = MigrationContext.configure(connection, opts={"compare_type": True})
        differences = compare_metadata(context, Base.metadata)

    assert differences == [], f"Models and migrations have drifted apart: {differences}"


def test_downgrade_removes_everything(migrated_database: Path):
    run_alembic("downgrade", "base", database=migrated_database)
    engine = create_engine(f"sqlite+pysqlite:///{migrated_database}")

    remaining = set(inspect(engine).get_table_names()) - {"alembic_version"}

    assert remaining == set()


class TestDesignationMigration:
    """D20 moves synonyms and NoGo alternatives out of JSON lists into rows.

    Schema tests cannot see whether existing entries survive that; this one
    puts an entry in at the previous revision and reads it back.
    """

    BEFORE = "a46f32d215e7"

    def _seed(
        self,
        database: Path,
        synonyms: str = '["Mahlfeinheit", "mahlgrad"]',
        term: str = "Mahlgrad",
    ) -> str:
        engine = create_engine(f"sqlite+pysqlite:///{database}")
        user, concept, entry = (uuid.uuid4().hex for _ in range(3))
        stamp = "2026-01-01 00:00:00"
        with engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO users (id, email, display_name, password_hash, role,"
                    " is_active, created_at, updated_at)"
                    " VALUES (:id, 'a@example.org', 'A', 'x', 'admin', 1, :t, :t)"
                ),
                {"id": user, "t": stamp},
            )
            connection.execute(
                text("INSERT INTO languages (code, name, position, created_at)"
                     " VALUES ('de', 'Deutsch', 0, :t)"),
                {"t": stamp},
            )
            connection.execute(
                text(
                    "INSERT INTO concepts (id, lifecycle, created_by_id, created_at,"
                    " updated_at, version) VALUES (:id, 'active', :u, :t, :t, 1)"
                ),
                {"id": concept, "u": user, "t": stamp},
            )
            connection.execute(
                text(
                    "INSERT INTO term_entries (id, concept_id, language_code, term, synonyms,"
                    " nogo_alternatives, status, origin, created_by_id, created_at,"
                    " updated_at, version) VALUES (:id, :c, 'de', :term, :syn, :nogo,"
                    " 'draft', 'manual', :u, :t, :t, 1)"
                ),
                {
                    "id": entry,
                    "c": concept,
                    "u": user,
                    "t": stamp,
                    # A synonym repeating the term, differing only in case:
                    # the new model refuses duplicates within an entry.
                    "term": term,
                    "syn": synonyms,
                    "nogo": '["Körnung"]',
                },
            )
            # Rebuilding term_entries on SQLite must not cascade into the
            # tables that reference it.
            connection.execute(
                text(
                    "INSERT INTO review_comments (id, term_entry_id, author_id, body,"
                    " created_at) VALUES (:id, :e, :u, 'Bitte prüfen', :t)"
                ),
                {"id": uuid.uuid4().hex, "e": entry, "u": user, "t": stamp},
            )
        engine.dispose()
        return entry

    def test_lists_become_designations_and_back(self, tmp_path):
        database = tmp_path / "data.db"
        run_alembic("upgrade", self.BEFORE, database=database)
        entry = self._seed(database)

        run_alembic("upgrade", "head", database=database)
        engine = create_engine(f"sqlite+pysqlite:///{database}")
        with engine.connect() as connection:
            rows = connection.execute(
                text(
                    "SELECT position, text, usage_status FROM designations"
                    " WHERE term_entry_id = :e ORDER BY position"
                ),
                {"e": entry},
            ).all()
            comments = connection.execute(text("SELECT count(*) FROM review_comments")).scalar()
        engine.dispose()

        assert comments == 1, "review comments were lost in the table rebuild"
        assert [tuple(row) for row in rows] == [
            (0, "Mahlgrad", "preferred"),
            (1, "Mahlfeinheit", "admitted"),
            (2, "Körnung", "forbidden"),
        ]

        run_alembic("downgrade", self.BEFORE, database=database)
        engine = create_engine(f"sqlite+pysqlite:///{database}")
        with engine.connect() as connection:
            term, synonyms, nogo = connection.execute(
                text("SELECT term, synonyms, nogo_alternatives FROM term_entries")
            ).one()
        engine.dispose()

        assert (term, synonyms, nogo) == ("Mahlgrad", '["Mahlfeinheit"]', '["K\\u00f6rnung"]')

    def test_an_overlong_legacy_designation_stops_the_upgrade(self, tmp_path):
        """The old lists had no length limit; designations.text has 500.

        PostgreSQL would refuse the insert halfway, SQLite would take it
        silently. The migration checks first and says what to fix, rather
        than cutting terminology short.
        """
        database = tmp_path / "data.db"
        run_alembic("upgrade", self.BEFORE, database=database)
        entry = self._seed(database, synonyms='["' + "x" * 501 + '"]')

        result = run_alembic("upgrade", "head", database=database, check=False)

        assert result.returncode != 0
        assert "longer than 500 characters" in result.stderr
        assert str(uuid.UUID(entry)) in result.stderr
        engine = create_engine(f"sqlite+pysqlite:///{database}")
        with engine.connect() as connection:
            revision = connection.execute(text("SELECT version_num FROM alembic_version")).scalar()
            tables = inspect(connection).get_table_names()
        engine.dispose()
        assert revision == self.BEFORE
        assert "designations" not in tables

    def test_a_blank_legacy_term_stops_the_upgrade(self, tmp_path):
        """The old schema took a whitespace-only term; the new model needs a
        preferred designation in every entry."""
        database = tmp_path / "data.db"
        run_alembic("upgrade", self.BEFORE, database=database)
        entry = self._seed(database, term="   ")

        result = run_alembic("upgrade", "head", database=database, check=False)

        assert result.returncode != 0
        assert "blank preferred term" in result.stderr
        assert str(uuid.UUID(entry)) in result.stderr


def test_existing_entries_get_a_sort_key(tmp_path):
    database = tmp_path / "data.db"
    helper = TestDesignationMigration()
    run_alembic("upgrade", helper.BEFORE, database=database)
    helper._seed(database, term="Äußere Größe")

    run_alembic("upgrade", "head", database=database)

    engine = create_engine(f"sqlite+pysqlite:///{database}")
    with engine.connect() as connection:
        key = connection.execute(text("SELECT term_sort FROM term_entries")).scalar()
    engine.dispose()
    assert key == "aussere grosse"
