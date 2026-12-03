"""Race-safe unique public ID generation using DB-backed counters.

Why a plain ``SELECT ... FOR UPDATE`` is not enough
---------------------------------------------------
A locking read only serialises transactions over a row that **already
exists**. When the counter row is still missing, two sessions can both
observe "no row", both insert, and the second one either trips the unique
constraint or (on databases that swallow the conflict) hands out a sequence
number the first session already used. That is the race the concurrency test
was intermittently catching.

Why a read-then-upsert is not enough either
-------------------------------------------
Separating "create the row" from "increment the row" into two statements
re-opens the window: the row may be created by one transaction and
incremented by another, and the increment may be lost.

The implementation below therefore uses a **single atomic upsert**
(``INSERT ... ON DUPLICATE KEY UPDATE`` / ``ON CONFLICT ... DO UPDATE``):

* If the counter row does not exist, the statement inserts it with value 1.
* If it does exist, the statement increments it by exactly one.

InnoDB takes an exclusive row lock for the upsert and holds it until the
caller's transaction commits, so concurrent writers are fully serialised and
no sequence number can be skipped or handed out twice. The new value is then
read back inside the same transaction; because the transaction holds the row
lock, the value it observes is exactly the value it wrote.
"""
from datetime import date

from sqlalchemy.dialects.mysql import insert as mysql_insert
from sqlalchemy.dialects.postgresql import insert as postgresql_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from app.db.models.users import IdCounter

# counter_name -> (prefix template, padding)
FORMATS: dict[str, tuple[str, int]] = {
    "patient": ("VMH-P-{year}-{n:06d}", 6),
    # New staff accounts use the requested compact role-prefixed format.
    # Legacy demo IDs remain unchanged and continue to work.
    "doctor": ("DOC-{n:04d}", 4),
    "nurse": ("NUR-{n:04d}", 4),
    "pharmacist": ("PHM-{n:04d}", 4),
    "admin": ("VMH-A-{n:06d}", 6),
    "user": ("USR-{n:08d}", 8),
    "appointment": ("APT-{ymd}-{n:04d}", 4),
    "prescription": ("RX-{ymd}-{n:04d}", 4),
    "report": ("LAB-{ymd}-{n:04d}", 4),
}

_TABLE = IdCounter.__tablename__
_locking_dialects = {"mysql", "postgresql", "mariadb"}


def _upsert_counter(db: Session, name: str) -> int:
    """Atomically create-or-increment the counter row for ``name``.

    The statement is the whole race-protection mechanism:

    * MySQL / MariaDB: ``INSERT ... ON DUPLICATE KEY UPDATE value = value + 1``
    * SQLite:            ``INSERT ... ON CONFLICT(name) DO UPDATE SET value = value + 1``
    * PostgreSQL:        ``INSERT ... ON CONFLICT(name) DO UPDATE SET value = value + 1``

    InnoDB takes an exclusive row lock for the upsert and holds it until the
    caller commits, so concurrent writers are fully serialised and no sequence
    number can be skipped or handed out twice.

    The new value is then read back in the *same* transaction with a locking
    read. Because this transaction holds the exclusive lock on the row, that
    read returns exactly the value this transaction wrote (MySQL's
    ``READ COMMITTED``/``REPEATABLE READ`` snapshots cannot hide our own
    writes), and it cannot block on a sibling transaction.

    Note: MySQL's ``LAST_INSERT_ID(expr)`` trick is deliberately NOT used here.
    After an INSERT, MySQL overwrites ``LAST_INSERT_ID()`` with the generated
    auto-increment primary key, so it would report the row's surrogate id
    instead of the counter value.
    """
    table = IdCounter.__table__
    dialect = db.get_bind().dialect.name

    if dialect in ("mysql", "mariadb"):
        db.execute(
            mysql_insert(table)
            .values(name=name, value=1)
            .on_duplicate_key_update(value=table.c.value + 1)
        )
    elif dialect == "sqlite":
        db.execute(
            sqlite_insert(table)
            .values(name=name, value=1)
            .on_conflict_do_update(
                index_elements=["name"],
                set_={"value": table.c.value + 1},
            )
        )
    else:
        # PostgreSQL and any other standards-compliant dialect.
        db.execute(
            postgresql_insert(table)
            .values(name=name, value=1)
            .on_conflict_do_update(
                index_elements=["name"],
                set_={"value": table.c.value + 1},
            )
        )

    # Locking read of the row we just wrote. We already own the exclusive
    # lock from the upsert, so this cannot deadlock against a sibling writer.
    # NOTE: select the value column explicitly -- a bare table.select() would
    # return every column in declaration order (id, name, value), so row[0]
    # would be the surrogate auto-increment primary key, not the counter.
    row = db.execute(
        table.select()
        .with_only_columns(table.c.value)
        .where(table.c.name == name)
        .with_for_update()
    ).first()
    if row is None:
        raise RuntimeError(f"ID counter '{name}' could not be created")
    return int(row[0])


def next_seq(db: Session, name: str) -> int:
    """Atomically increment and return the counter for ``name``.

    The caller is responsible for committing the transaction; the row lock
    taken by the upsert is held until that commit, which is what serialises
    concurrent callers.
    """
    value = _upsert_counter(db, name)

    # Sessions are created with expire_on_commit=False, so an already-loaded
    # IdCounter instance would keep a stale value. Force a reload.
    for obj in list(db.identity_map.values()):
        if isinstance(obj, IdCounter) and obj.name == name:
            try:
                db.expire(obj, ["value"])
            except Exception:  # noqa: BLE001 - pending/detached states are not critical
                pass

    return value


def new_id(db: Session, kind: str) -> str:
    fmt, _ = FORMATS[kind]
    if kind in ("patient", "appointment", "prescription", "report"):
        today = date.today()
        if kind == "patient":
            return fmt.format(year=today.year, n=next_seq(db, f"{kind}_{today.year}"))
        ymd = today.strftime("%Y%m%d")
        return fmt.format(ymd=ymd, n=next_seq(db, f"{kind}_{ymd}"))
    return fmt.format(n=next_seq(db, kind))
