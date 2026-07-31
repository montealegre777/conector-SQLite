"""Configuración del conector leída desde variables de entorno.

Prefijo: RUVIC_SQLITE_
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from .exceptions import SqliteConfigError

ENV_PREFIX = "RUVIC_SQLITE_"


@dataclass(frozen=True)
class SqliteConfig:
    """Parámetros de configuración para abrir un archivo SQLite en solo lectura."""

    database_path: str
    timeout: int = 10
    max_rows: int = 1000

    @classmethod
    def from_env(cls) -> "SqliteConfig":
        """Construye la configuración desde variables RUVIC_SQLITE_*.

        Args:
            Ninguno. Toda la configuración proviene del entorno.

        Returns:
            Instancia inmutable de configuración SQLite.

        Raises:
            ValueError: si falta una variable requerida.
            SqliteConfigError: si un valor opcional tiene formato inválido.

        Ejemplo:
            >>> config = SqliteConfig.from_env()
            >>> config.database_path
            '/data/clientes.sqlite'
        """
        database_path = os.environ.get(f"{ENV_PREFIX}DATABASE_PATH", "").strip()

        missing = [
            name
            for name, value in (
                (f"{ENV_PREFIX}DATABASE_PATH", database_path),
            )
            if not value
        ]
        if missing:
            raise ValueError(
                "Faltan variables de entorno del conector sqlite: "
                + ", ".join(missing)
                + ". Configura el conector en Settings → Conectores."
            )

        try:
            timeout = int(os.environ.get(f"{ENV_PREFIX}TIMEOUT", "10").strip() or "10")
            max_rows = int(os.environ.get(f"{ENV_PREFIX}MAX_ROWS", "1000").strip() or "1000")
        except ValueError as exc:
            raise SqliteConfigError(
                "Configuración inválida: RUVIC_SQLITE_TIMEOUT y RUVIC_SQLITE_MAX_ROWS "
                "deben ser números enteros. Revisa Settings → Conectores."
            ) from exc

        if timeout <= 0 or timeout > 120:
            raise SqliteConfigError(
                "Configuración inválida: RUVIC_SQLITE_TIMEOUT debe estar entre 1 y 120 segundos."
            )
        if max_rows <= 0 or max_rows > 100_000:
            raise SqliteConfigError(
                "Configuración inválida: RUVIC_SQLITE_MAX_ROWS debe estar entre 1 y 100000."
            )

        # No exigimos que el archivo exista aquí para que Config.from_env() solo valide
        # configuración. La validación de archivo/permisos se hace en client.py.
        return cls(
            database_path=str(Path(database_path).expanduser()),
            timeout=timeout,
            max_rows=max_rows,
        )
