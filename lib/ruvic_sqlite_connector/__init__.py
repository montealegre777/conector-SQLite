"""Conector Ruvic de solo lectura para archivos SQLite."""

from .client import SqliteClient
from .config import ENV_PREFIX, SqliteConfig
from .exceptions import (
    SqliteAuthError,
    SqliteConfigError,
    SqliteConnectorError,
    SqliteDataError,
    SqliteNetworkError,
    SqliteSecurityError,
)
from .logging_utils import setup_logging

__all__ = [
    "ENV_PREFIX",
    "SqliteAuthError",
    "SqliteClient",
    "SqliteConfig",
    "SqliteConfigError",
    "SqliteConnectorError",
    "SqliteDataError",
    "SqliteNetworkError",
    "SqliteSecurityError",
    "setup_logging",
]

__version__ = "1.0.0"
