"""Centralized logging configuration with request correlation and helpers"""
from __future__ import annotations
import logging
import os
import sys
import time
import uuid
from contextvars import ContextVar
from typing import Callable, Any, Optional

# Context variable for per-request correlation id
_request_id_ctx: ContextVar[str | None] = ContextVar("request_id", default=None)


class RequestIdFilter(logging.Filter):
    """Injects request_id from contextvars into LogRecord."""
    def filter(self, record: logging.LogRecord) -> bool:  # noqa: D401
        rid = _request_id_ctx.get()
        record.request_id = rid or "-"
        return True


def set_request_id(request_id: Optional[str] = None) -> str:
    """Set the request id for the current context and return it."""
    rid = request_id or str(uuid.uuid4())
    _request_id_ctx.set(rid)
    return rid


def clear_request_id():
    """Clear the current request id."""
    _request_id_ctx.set(None)


def get_request_id() -> Optional[str]:
    """Get the current request id."""
    return _request_id_ctx.get()


def setup_logging(level: str = "INFO", *, log_to_stdout: bool = True, log_to_file: Optional[str] = None,
                  include_http_debug: bool = False) -> None:
    """Configure root logging with a consistent format and optional handlers.

    Args:
        level: Log level name (e.g., "DEBUG", "INFO").
        log_to_stdout: Whether to log to stdout.
        log_to_file: Optional path to a file to log to.
        include_http_debug: Enable verbose HTTP client logging (requests/urllib3).
    """
    # Avoid duplicate handlers if called multiple times
    root = logging.getLogger()
    if getattr(root, "_app_logging_configured", False):
        # Still update level so env override takes effect
        root.setLevel(level.upper())
        return

    root.setLevel(level.upper())

    fmt = os.getenv(
        "LOG_FORMAT",
        "%(asctime)s | %(levelname)-8s | %(name)s | %(request_id)s | %(threadName)s | "
        "%(funcName)s:%(lineno)d | %(message)s"
    )
    datefmt = "%Y-%m-%d %H:%M:%S"

    formatter = logging.Formatter(fmt=fmt, datefmt=datefmt)
    req_filter = RequestIdFilter()

    if log_to_stdout:
        sh = logging.StreamHandler(sys.stdout)
        sh.setFormatter(formatter)
        sh.addFilter(req_filter)
        root.addHandler(sh)

    if log_to_file:
        try:
            os.makedirs(os.path.dirname(log_to_file), exist_ok=True)
        except Exception:
            pass
        fh = logging.FileHandler(log_to_file)
        fh.setFormatter(formatter)
        fh.addFilter(req_filter)
        root.addHandler(fh)

    # Make common libraries quieter or louder as requested
    # Uvicorn/fastapi will attach their own loggers; we keep them consistent
    logging.getLogger("uvicorn").setLevel(level.upper())
    logging.getLogger("uvicorn.error").setLevel(level.upper())
    logging.getLogger("uvicorn.access").setLevel(level.upper())

    # HTTP client debug
    if include_http_debug or os.getenv("LOG_HTTP_DEBUG", "0") == "1":
        for name in ("urllib3", "requests", "httpx"):
            logging.getLogger(name).setLevel(logging.DEBUG)
        # Show connectionpool details
        logging.getLogger("urllib3.connectionpool").setLevel(logging.DEBUG)

    # Mark configured
    root._app_logging_configured = True  # type: ignore[attr-defined]


def log_call(name: Optional[str] = None) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Decorator to log function entry, args, exit, and duration.

    Be careful with large payloads; values are truncated to keep logs readable.
    """
    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        log = logging.getLogger(func.__module__)
        fname = name or func.__name__

        def _truncate(val: Any, limit: int = 300) -> str:
            try:
                s = repr(val)
            except Exception:
                s = f"<unrepr:{type(val).__name__}>"
            return (s[:limit] + "…") if len(s) > limit else s

        def wrapper(*args: Any, **kwargs: Any):
            start = time.perf_counter()
            try:
                log.debug(f"➡️  Enter {fname} args={_truncate(args)} kwargs={_truncate(kwargs)}")
                result = func(*args, **kwargs)
                dur = (time.perf_counter() - start) * 1000
                log.debug(f"⬅️  Exit  {fname} ok in {dur:.2f}ms result={_truncate(result)}")
                return result
            except Exception:
                dur = (time.perf_counter() - start) * 1000
                log.exception(f"💥 {fname} failed after {dur:.2f}ms")
                raise
        # Preserve metadata
        wrapper.__name__ = func.__name__
        wrapper.__qualname__ = func.__qualname__
        wrapper.__doc__ = func.__doc__
        return wrapper
    return decorator

