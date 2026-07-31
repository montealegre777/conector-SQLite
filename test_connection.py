"""Prueba de conexión estándar del conector SQLite.

Firma estándar Ruvic: def test_connection() -> tuple[bool, str]
- Lee configuración EXCLUSIVAMENTE de variables RUVIC_SQLITE_*.
- Nunca lanza excepciones; retorna (ok, mensaje).
- Ejecutable como script para pruebas locales.
"""

from __future__ import annotations


def test_connection() -> tuple[bool, str]:
    """Prueba abrir el archivo SQLite en modo solo lectura y ejecutar SELECT 1."""
    try:
        from ruvic_sqlite_connector import (
            SqliteAuthError,
            SqliteClient,
            SqliteConfigError,
            SqliteDataError,
            SqliteNetworkError,
            SqliteSecurityError,
        )
    except ImportError:
        return (
            False,
            "La librería ruvic-sqlite-connector no está instalada. "
            "Instala con: pip install git+https://github.com/tu-org/"
            "conector-sqlite.git#subdirectory=lib",
        )

    try:
        client = SqliteClient()
        client.ping()
    except ValueError as exc:
        return False, str(exc)
    except SqliteConfigError as exc:
        return False, f"Configuración inválida: {exc}"
    except SqliteAuthError as exc:
        return False, f"Permisos insuficientes: {exc}"
    except SqliteNetworkError as exc:
        return False, f"Error de IO/bloqueo: {exc}"
    except SqliteSecurityError as exc:
        return False, f"Bloqueo de seguridad: {exc}"
    except SqliteDataError as exc:
        return False, f"Error de datos: {exc}"
    except Exception as exc:
        return False, f"Error inesperado probando SQLite: {exc}"

    return (
        True,
        f"Conexión exitosa al archivo SQLite configurado. Límite máximo: {client.config.max_rows} filas.",
    )


if __name__ == "__main__":
    ok, message = test_connection()
    print(f"{'OK' if ok else 'FALLO'}: {message}")
    raise SystemExit(0 if ok else 1)
