"""
Core module: configuration, logging, and domain schemas.
"""
from backend.core.config import settings
from backend.core.logger import configure_root_logger, get_logger

__all__ = ["settings", "get_logger", "configure_root_logger"]
