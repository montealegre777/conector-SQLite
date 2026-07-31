"""Excepciones propias del conector SQLite.

La jerarquía separa configuración, autenticación/permisos, red/IO,
datos y bloqueos de seguridad. Aunque SQLite no usa autenticación de red,
mantenemos el patrón estándar Ruvic para que todos los conectores sean
consistentes.
"""


class SqliteConnectorError(Exception):
    """Error base del conector SQLite."""


class SqliteConfigError(SqliteConnectorError):
    """Falta configuración requerida o algún valor de configuración es inválido."""


class SqliteAuthError(SqliteConnectorError):
    """Permisos insuficientes para abrir el archivo SQLite en modo lectura."""


class SqliteNetworkError(SqliteConnectorError):
    """Error de IO al acceder al archivo SQLite o timeout de bloqueo local."""


class SqliteDataError(SqliteConnectorError):
    """La tabla, consulta o parámetro solicitado es inválido para SQLite."""


class SqliteSecurityError(SqliteConnectorError):
    """Operación bloqueada por diseño porque intenta escribir o modificar datos."""
