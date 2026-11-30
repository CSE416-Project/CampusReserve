"""The "waiting room": what happens when every database connection is busy.

Requests that need the database wait in line for a free connection (SQLAlchemy's
pool does this, for up to pool_timeout seconds). If the line is still too long
after that -- or Supabase's own pooler is full -- the request used to fail with
a 500 error. Now it gets a 503 "busy" answer instead, and the frontend
(api.js) shows a "You're in line" notice and quietly tries again until it
gets through.

Retrying a GET is always safe. Retrying a POST/PATCH/DELETE is only safe if
nothing was saved before the request ran out of connections; otherwise the
retry could, say, create the same booking twice. So we note when a request
commits anything, and if it had, we answer "busy_saved" instead, which the
frontend does NOT retry -- it tells the user their change went through and to
refresh.

Wire it up in main.py: `busy.install(app)`.
"""

from __future__ import annotations

import contextvars
import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy import event
from sqlalchemy.exc import DBAPIError, TimeoutError as PoolTimeoutError
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

RETRY_AFTER_SECONDS = 2

# Things Supabase's pooler (Supavisor) says when it has no connection to give.
_POOLER_FULL = (
    "ECHECKOUTTIMEOUT",                 # transaction pooler: waited 60 s for a server connection
    "MaxClientsInSessionMode",          # session pooler: 15-client limit reached
    "max client connections reached",
    "too many clients already",         # Postgres itself is full
    "remaining connection slots are reserved",
)

# One small dict per request. A dict (not a bool) so that endpoints running in
# FastAPI's thread pool -- which get a *copy* of this context -- still update the
# same object the error handler reads.
_request_state: contextvars.ContextVar[dict | None] = contextvars.ContextVar("busy_request_state", default=None)


@event.listens_for(Session, "after_commit")
def _note_commit(session) -> None:
    state = _request_state.get()
    if state is not None:
        state["committed"] = True


class TrackRequestMiddleware:
    """Pure ASGI middleware: gives each request a fresh state dict."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        token = _request_state.set({"committed": False})
        try:
            await self.app(scope, receive, send)
        finally:
            _request_state.reset(token)


def _busy_response(request: Request) -> JSONResponse:
    state = _request_state.get() or {}
    saved = request.method not in ("GET", "HEAD", "OPTIONS") and state.get("committed")
    if saved:
        logger.warning("Out of database connections after saving: %s %s", request.method, request.url.path)
        return JSONResponse(status_code=503, content={"detail": {
            "code": "busy_saved",
            "message": "Your change was saved, but the site is too busy to finish loading. "
                       "Refresh the page in a moment to see it.",
        }})
    logger.warning("Out of database connections; asked the browser to retry: %s %s",
                   request.method, request.url.path)
    return JSONResponse(status_code=503, headers={"Retry-After": str(RETRY_AFTER_SECONDS)}, content={"detail": {
        "code": "busy",
        "message": "CampusReserve is very busy right now. Please try again in a moment.",
        "retry_after": RETRY_AFTER_SECONDS,
    }})


async def _on_pool_timeout(request: Request, exc: PoolTimeoutError):
    return _busy_response(request)


async def _on_db_error(request: Request, exc: DBAPIError):
    if any(marker in str(exc) for marker in _POOLER_FULL):
        return _busy_response(request)
    raise exc  # any other database error stays a normal 500


def install(app: FastAPI) -> None:
    app.add_exception_handler(PoolTimeoutError, _on_pool_timeout)
    app.add_exception_handler(DBAPIError, _on_db_error)
    app.add_middleware(TrackRequestMiddleware)
