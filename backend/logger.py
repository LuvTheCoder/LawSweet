"""
logger.py — Structured logging factory for NyayaFlow Legal Knowledge Layer.

Every module should call get_logger(__name__) to receive a named child logger
with a consistent format: ISO timestamp | level | module | message.

Usage:
    from backend.logger import get_logger
    log = get_logger(__name__)
    log.info("Ingesting statute", extra={"act": "BNS", "section": "103"})
"""

import logging
import sys
from typing import Optional

# Lazy import to avoid circular dependency (config imports nothing from logger)
_FMT = "%(asctime)s | %(levelname)-8s | %(name)-40s | %(message)s"
_DATE_FMT = "%Y-%m-%dT%H:%M:%S"

# Module-level cache so we don't add duplicate handlers on repeated calls
_configured_loggers: set[str] = set()


def _get_log_level() -> int:
    """
    Read log level from settings without triggering import errors during
    early bootstrap (before .env is resolved).
    """
    try:
        from backend.config import settings
        level_str = settings.log_level.upper()
    except Exception:
        level_str = "INFO"
    return getattr(logging, level_str, logging.INFO)


def get_logger(name: str, level: Optional[str] = None) -> logging.Logger:
    """
    Return a named logger configured with the project's standard format.

    Args:
        name:  Module name, typically __name__.
        level: Override log level for this specific logger (e.g. "DEBUG").
               Defaults to settings.log_level.

    Returns:
        A configured logging.Logger instance.
    """
    log_level = (
        getattr(logging, level.upper(), logging.INFO)
        if level
        else _get_log_level()
    )

    logger = logging.getLogger(name)

    if name in _configured_loggers:
        return logger

    logger.setLevel(log_level)

    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(log_level)
    handler.setFormatter(logging.Formatter(_FMT, datefmt=_DATE_FMT))

    logger.addHandler(handler)
    logger.propagate = False  # don't bubble up to root logger

    _configured_loggers.add(name)
    return logger


def configure_root_logger(level: Optional[str] = None) -> None:
    """
    Call once at application startup (main.py) to set the root logger level
    so that third-party libraries (httpx, qdrant_client, etc.) respect our
    log level instead of defaulting to WARNING.
    """
    log_level = (
        getattr(logging, level.upper(), logging.INFO)
        if level
        else _get_log_level()
    )
    logging.basicConfig(
        level=log_level,
        format=_FMT,
        datefmt=_DATE_FMT,
        stream=sys.stdout,
        force=True,
    )
    # Silence noisy third-party loggers
    for noisy in ("httpx", "httpcore", "urllib3", "sentence_transformers"):
        logging.getLogger(noisy).setLevel(logging.WARNING)
