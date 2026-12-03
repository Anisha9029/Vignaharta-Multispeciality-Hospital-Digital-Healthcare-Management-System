"""Database migration helper.

Thin wrapper around Alembic that also copes with databases created **before**
Alembic was introduced (those were built with ``Base.metadata.create_all()``
and have no ``alembic_version`` table).

Usage::

    python -m app.db.migrate            # upgrade to head
    python -m app.db.migrate --stamp    # only mark the DB as migrated
    python -m app.db.migrate --status   # show the current revision
    python -m app.db.migrate --downgrade base

For a legacy database whose tables already all exist, ``upgrade`` is
automatically turned into a ``stamp`` so the "table already exists" error
cannot happen.
"""
from __future__ import annotations

import sys
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect

from app.core.config import settings
from app.db.base import Base
from app.db import models  # noqa: F401  (registers every model on Base.metadata)

BACKEND_DIR = Path(__file__).resolve().parents[2]
ALEMBIC_INI = BACKEND_DIR / "alembic.ini"


def alembic_config() -> Config:
    """Build the Alembic config, pointing at the local alembic/ folder."""
    config = Config(str(ALEMBIC_INI))
    config.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    config.set_main_option("sqlalchemy.url", settings.database_url.replace("%", "%%"))
    return config


def schema_is_complete() -> bool:
    """True when every table *and column* declared by the models exists.

    An empty database returns False (so a real migration run happens). The
    column check closes a previous gap where a legacy database was stamped as
    current even though nurse-schedule break columns were absent.
    """
    engine = create_engine(settings.database_url, poolclass=None)
    try:
        with engine.connect() as connection:
            inspector = inspect(connection)
            existing = set(inspector.get_table_names())
            if not existing or not set(Base.metadata.tables).issubset(existing):
                return False
            for table in Base.metadata.tables.values():
                actual = {c["name"] for c in inspector.get_columns(table.name)}
                required = {c.name for c in table.columns}
                if not required.issubset(actual):
                    return False
            return True
    finally:
        engine.dispose()


def main(argv: list[str] | None = None) -> int:
    args = list(argv if argv is not None else sys.argv[1:])
    config = alembic_config()

    if "--status" in args:
        command.current(config, verbose=True)
        return 0

    if "--downgrade" in args:
        target = args[args.index("--downgrade") + 1] if len(args) > args.index("--downgrade") + 1 else "-1"
        command.downgrade(config, target)
        return 0

    if "--stamp" in args:
        command.stamp(config, "head")
        return 0

    # Default: upgrade to head.
    if schema_is_complete():
        # Legacy database: the schema is already in place, so record the
        # revision instead of trying to create the tables again.
        print("Schema already present - stamping the database as migrated.")
        command.stamp(config, "head")
        return 0

    command.upgrade(config, "head")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
