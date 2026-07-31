"""Cliente de solo lectura para archivos SQLite.

Capacidades:
- list_tables(): listar tablas y vistas del archivo SQLite.
- read_table(): leer una tabla con límite y offset.
- execute_read_query(): ejecutar consultas SELECT/WITH de solo lectura.

El archivo se abre en modo URI `mode=ro`, por lo que SQLite no crea ni modifica
el archivo. Además, las consultas libres pasan por un filtro de seguridad que
bloquea cláusulas de escritura antes de ejecutarlas.
"""

from __future__ import annotations

import re
import sqlite3
from pathlib import Path
from typing import Any, Sequence
from urllib.parse import quote

from .config import SqliteConfig
from .exceptions import (
    SqliteAuthError,
    SqliteDataError,
    SqliteNetworkError,
    SqliteSecurityError,
)
from .logging_utils import get_logger

_IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_WRITE_CLAUSES = (
    "ATTACH",
    "ALTER",
    "CREATE",
    "DELETE",
    "DETACH",
    "DROP",
    "INSERT",
    "PRAGMA",
    "REINDEX",
    "REPLACE",
    "UPDATE",
    "VACUUM",
)
_WRITE_RE = re.compile(r"\b(" + "|".join(_WRITE_CLAUSES) + r")\b", re.IGNORECASE)
_READ_START_RE = re.compile(r"^\s*(SELECT|WITH)\b", re.IGNORECASE)


def _validate_identifier(name: str, kind: str) -> None:
    """Valida identificadores SQLite que serán interpolados como nombres."""
    if not _IDENTIFIER_RE.match(name):
        raise SqliteDataError(
            f"Nombre de {kind} inválido: {name!r}. "
            "Solo se permiten letras, números y guion bajo, empezando por letra o guion bajo."
        )


def _serialize_value(value: Any) -> Any:
    """Convierte valores SQLite a tipos simples serializables."""
    if isinstance(value, bytes):
        return value.hex()
    return value


def _rows_to_dicts(cursor: sqlite3.Cursor, rows: Sequence[sqlite3.Row]) -> list[dict[str, Any]]:
    """Convierte filas SQLite a lista de dicts serializables."""
    columns = [description[0] for description in cursor.description or []]
    return [
        {columns[index]: _serialize_value(value) for index, value in enumerate(row)}
        for row in rows
    ]


class SqliteClient:
    """Cliente de solo lectura para archivos SQLite.

    Args:
        config: configuración del conector. Si se omite, se lee desde variables
            de entorno RUVIC_SQLITE_*.

    Ejemplo:
        >>> client = SqliteClient()
        >>> client.list_tables()
        [{'name': 'clientes', 'type': 'table'}]
    """

    def __init__(self, config: SqliteConfig | None = None) -> None:
        self.config = config or SqliteConfig.from_env()
        self._logger = get_logger()

    def _database_path(self) -> Path:
        path = Path(self.config.database_path).expanduser().resolve()
        if not path.exists():
            raise SqliteDataError(
                f"El archivo SQLite no existe: {path}. Verifica RUVIC_SQLITE_DATABASE_PATH."
            )
        if not path.is_file():
            raise SqliteDataError(
                f"La ruta configurada no es un archivo SQLite: {path}."
            )
        return path

    def _connect(self) -> sqlite3.Connection:
        path = self._database_path()
        uri = f"file:{quote(str(path), safe='/:')}?mode=ro"
        try:
            conn = sqlite3.connect(uri, uri=True, timeout=self.config.timeout)
            conn.row_factory = sqlite3.Row
            return conn
        except sqlite3.OperationalError as exc:
            message = str(exc).lower()
            if "unable to open database file" in message or "authorization" in message:
                raise SqliteAuthError(
                    "No se pudo abrir el archivo SQLite en modo lectura. "
                    "Verifica permisos del archivo y ruta configurada."
                ) from exc
            if "locked" in message:
                raise SqliteNetworkError(
                    f"El archivo SQLite está bloqueado o no respondió en {self.config.timeout}s. "
                    "Cierra procesos que lo estén usando o aumenta el timeout."
                ) from exc
            raise SqliteDataError(
                f"SQLite rechazó abrir el archivo. Verifica que sea una base SQLite válida: {exc}"
            ) from exc

    def _validate_read_query(self, query: str) -> str:
        statement = query.strip()
        if not statement:
            raise SqliteDataError("La consulta no puede estar vacía.")
        statement = statement.rstrip().rstrip(";").strip()
        if ";" in statement:
            raise SqliteSecurityError(
                "Consulta bloqueada: solo se permite un statement de lectura a la vez."
            )
        match = _WRITE_RE.search(statement)
        if match:
            raise SqliteSecurityError(
                f"Consulta bloqueada: contiene la cláusula no permitida {match.group(1).upper()!r}. "
                "Este conector solo ejecuta consultas SELECT/WITH de lectura."
            )
        if not _READ_START_RE.match(statement):
            raise SqliteSecurityError(
                "Consulta bloqueada: solo se permiten consultas que empiecen por SELECT o WITH."
            )
        return statement

    def ping(self) -> bool:
        """Verifica que el archivo SQLite se pueda abrir en modo solo lectura.

        Returns:
            True si el archivo es accesible y SQLite responde.

        Ejemplo:
            >>> client = SqliteClient()
            >>> client.ping()
            True
        """
        with self._connect() as conn:
            conn.execute("SELECT 1").fetchone()
        self._logger.info("Ping exitoso a archivo SQLite configurado")
        return True

    def list_tables(self, include_views: bool = False) -> list[dict[str, Any]]:
        """Lista tablas del archivo SQLite y opcionalmente vistas.

        Args:
            include_views: Si es True, incluye vistas además de tablas.

        Returns:
            Lista de dicts con `name` y `type`.

        Ejemplo:
            >>> client.list_tables()
            [{'name': 'clientes', 'type': 'table'}]
        """
        object_types = ("table", "view") if include_views else ("table",)
        placeholders = ",".join("?" for _ in object_types)
        query = f"""
            SELECT name, type
            FROM sqlite_master
            WHERE type IN ({placeholders})
              AND name NOT LIKE 'sqlite_%'
            ORDER BY type, name
        """
        try:
            with self._connect() as conn:
                cur = conn.execute(query, object_types)
                rows = _rows_to_dicts(cur, cur.fetchall())
        except sqlite3.Error as exc:
            raise SqliteDataError(f"No se pudieron listar tablas SQLite: {exc}") from exc
        self._logger.info("Se listaron %d objetos SQLite", len(rows))
        return rows

    def read_table(self, table: str, limit: int = 100, offset: int = 0) -> list[dict[str, Any]]:
        """Lee filas de una tabla SQLite con límite y offset.

        Args:
            table: Nombre de la tabla. Debe ser un identificador seguro.
            limit: Máximo de filas a retornar. Se limita a `config.max_rows`.
            offset: Número de filas a omitir desde el inicio.

        Returns:
            Lista de filas como diccionarios serializables.

        Ejemplo:
            >>> client.read_table("clientes", limit=10)
            [{'id': 1, 'nombre': 'ACME'}]
        """
        _validate_identifier(table, "tabla")
        limit = max(1, min(int(limit), self.config.max_rows))
        offset = max(0, int(offset))
        query = f'SELECT * FROM "{table}" LIMIT ? OFFSET ?'
        try:
            with self._connect() as conn:
                exists = conn.execute(
                    "SELECT 1 FROM sqlite_master WHERE type IN ('table','view') AND name = ?",
                    (table,),
                ).fetchone()
                if not exists:
                    raise SqliteDataError(f"La tabla o vista {table!r} no existe en el archivo SQLite.")
                cur = conn.execute(query, (limit, offset))
                rows = _rows_to_dicts(cur, cur.fetchall())
        except SqliteDataError:
            raise
        except sqlite3.OperationalError as exc:
            raise SqliteDataError(
                f"No se pudo leer la tabla {table!r}. Verifica permisos y estructura: {exc}"
            ) from exc
        except sqlite3.Error as exc:
            raise SqliteDataError(f"Error SQLite leyendo la tabla {table!r}: {exc}") from exc
        self._logger.info("Leídas %d filas de tabla SQLite %s", len(rows), table)
        return rows

    def execute_read_query(
        self,
        query: str,
        params: Sequence[Any] | None = None,
        max_rows: int | None = None,
    ) -> list[dict[str, Any]]:
        """Ejecuta una consulta SQLite de solo lectura.

        Solo se permiten statements que empiecen por SELECT o WITH. Se bloquean
        cláusulas de escritura como INSERT, UPDATE, DELETE, DROP, CREATE o PRAGMA.

        Args:
            query: Consulta SELECT/WITH de lectura.
            params: Parámetros posicionales opcionales para placeholders `?`.
            max_rows: Máximo de filas a retornar. Si se omite, usa `config.max_rows`.

        Returns:
            Lista de filas como diccionarios serializables.

        Ejemplo:
            >>> client.execute_read_query("SELECT id, nombre FROM clientes WHERE ciudad = ?", ["Bogotá"])
            [{'id': 1, 'nombre': 'ACME'}]
        """
        statement = self._validate_read_query(query)
        row_limit = max(1, min(int(max_rows or self.config.max_rows), self.config.max_rows))
        try:
            with self._connect() as conn:
                cur = conn.execute(statement, tuple(params or ()))
                fetched = cur.fetchmany(row_limit + 1)
                rows = _rows_to_dicts(cur, fetched[:row_limit])
        except sqlite3.OperationalError as exc:
            raise SqliteDataError(
                f"Consulta SQLite inválida o permisos insuficientes: {exc}. "
                "Revisa nombres de tablas, columnas y sintaxis SELECT/WITH."
            ) from exc
        except sqlite3.Error as exc:
            raise SqliteDataError(f"SQLite rechazó la consulta de lectura: {exc}") from exc
        self._logger.info("Consulta SQLite de lectura retornó %d filas", len(rows))
        return rows
