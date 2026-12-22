"""Alembic environment.

The database URL comes from the application settings rather than
`alembic.ini`, so migrations always target the same database the app does —
SQLite or PostgreSQL, whichever is configured.
"""

from logging.config import fileConfig

from alembic import context

from app.core.config import get_settings
from app.db.base import Base
from app.db.session import engine

# Importing the models package registers every table on Base.metadata.
import app.models  # noqa: F401  isort:skip

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def _configure(**kwargs: object) -> None:
    context.configure(
        target_metadata=target_metadata,
        # SQLite cannot ALTER most things; batch mode rewrites the table
        # instead. Harmless on PostgreSQL, essential on SQLite.
        render_as_batch=True,
        compare_type=True,
        compare_server_default=True,
        **kwargs,
    )


def run_migrations_offline() -> None:
    """Emit SQL without connecting to a database."""
    _configure(
        url=get_settings().sqlalchemy_url,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations against the configured database."""
    with engine.connect() as connection:
        sqlite = connection.dialect.name == "sqlite"
        if sqlite:
            # Batch mode rebuilds a table by copying it and dropping the
            # original. With foreign keys on — the engine enables them for
            # the app — that drop fires ON DELETE CASCADE in every referencing
            # table: rebuilding term_entries would delete all review comments.
            # SQLite's documented procedure for schema changes turns them off
            # and checks afterwards. Must happen outside a transaction; the
            # PRAGMA is a no-op inside one.
            connection.exec_driver_sql("PRAGMA foreign_keys=OFF")
            connection.commit()

        _configure(connection=connection)

        with context.begin_transaction():
            context.run_migrations()

        if sqlite:
            violations = connection.exec_driver_sql("PRAGMA foreign_key_check").all()
            connection.exec_driver_sql("PRAGMA foreign_keys=ON")
            connection.commit()
            if violations:
                raise RuntimeError(f"Migration left broken foreign keys: {violations}")


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
