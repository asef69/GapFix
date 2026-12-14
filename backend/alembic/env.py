"""Alembic environment. The database URL comes from app settings (DATABASE_URL in .env,
default: the SQLite file backend/gapfix.db), never from alembic.ini.

Both developers add their own migration files under alembic/versions/ for their own
tables only. If two heads appear after a merge, run:  uv run alembic merge heads -m "merge"
"""

from logging.config import fileConfig

from sqlalchemy import create_engine, event, pool

from alembic import context
from app.core.config import get_settings
from app.core.db import Base
from app.core.model_registry import import_all_models

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

import_all_models()
target_metadata = Base.metadata


def _url() -> str:
    return get_settings().database_url


def run_migrations_offline() -> None:
    context.configure(
        url=_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        render_as_batch=_url().startswith("sqlite"),
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = create_engine(_url(), poolclass=pool.NullPool)
    if connectable.dialect.name == "sqlite":
        event.listen(connectable, "connect", lambda conn, _: conn.execute("PRAGMA foreign_keys=ON"))
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            render_as_batch=connection.dialect.name == "sqlite",
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
