"""Allow ``python -m backend.main`` style invocation."""

from .main import app
from .src.config import get_settings

__all__ = ["app", "get_settings"]
