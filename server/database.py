"""Database engine, session factory, and session dependency for CampusReserve."""

import logging
import os
import time
import traceback

# CHANGED: nothing was loading .env before this ran. That meant DATABASE_URL
# silently fell back to a hardcoded "postgres:postgres" login (not your real
# one), and authentication.py's `os.environ["JWT_SECRET_KEY"]` -- a hard
# lookup, not .get() -- would crash the whole app on startup with a KeyError,
# since only your test config set that variable.
from dotenv import load_dotenv

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from models.base import Base  # noqa: F401 — imported so metadata is populated

load_dotenv()


# Connection string from the environment; falls back to a local default for dev.
DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql+psycopg://postgres:postgres@localhost:5432/campusreserve",
)

# Supabase's transaction pooler (port 6543) hands each query to whichever server
# connection is free, so prepared statements (which live on one server connection)
# break with "prepared statement ... already exists". Turn them off there.
_TRANSACTION_POOLER = ":6543" in DATABASE_URL
_connect_args = {"prepare_threshold": None} if _TRANSACTION_POOLER else {}

# Pool size. With the transaction pooler, idle app connections don't use up
# Supabase's small client limit, so the app can keep more of them. On the
# session pooler (port 5432) Supabase allows only 15 clients, so stay within that.
if _TRANSACTION_POOLER:
    _pool = {"pool_size": 10, "max_overflow": 20}
else:
    _pool = {"pool_size": 5, "max_overflow": 10}

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,      # replace dead connections instead of failing a request
    pool_timeout=10,         # when every connection is busy, fail after 10 s instead of 30
    echo=False,
    connect_args=_connect_args,
    **_pool,
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
)


def get_db():
    """FastAPI dependency: yields a session and always closes it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# --- Finding connection hogs ---------------------------------------------------
# Logs any request that keeps a database connection longer than
# DB_HOLD_WARN_SECONDS (default 3), with the code that took it, so a
# "QueuePool limit ... reached" error can be traced to the endpoint causing it.
# Set DB_HOLD_WARN_SECONDS=0 on Render to turn this off.
_HOLD_WARN = float(os.environ.get("DB_HOLD_WARN_SECONDS", "3"))
_pool_log = logging.getLogger("db.pool")

if _HOLD_WARN > 0:
    @event.listens_for(engine, "checkout")
    def _checked_out(dbapi_conn, record, proxy):
        record.info["taken_at"] = time.monotonic()
        record.info["taken_by"] = "".join(traceback.format_stack(limit=16)[:-1])

    @event.listens_for(engine, "checkin")
    def _checked_in(dbapi_conn, record):
        taken_at = record.info.pop("taken_at", None)
        taken_by = record.info.pop("taken_by", "")
        if taken_at is not None:
            held = time.monotonic() - taken_at
            if held > _HOLD_WARN:
                _pool_log.warning("A database connection was held for %.1f s. It was taken here:\n%s",
                                  held, taken_by)
