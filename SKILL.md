---
name: sqlite
description: "Usa la librería ruvic_sqlite_connector para consultar archivos SQLite en modo solo lectura: listar tablas, leer tablas con límite y ejecutar consultas SELECT/WITH seguras. Úsala cuando el usuario pida explorar o consultar un archivo SQLite, .sqlite, .sqlite3 o .db. No permite escritura ni eliminación."
triggers:
- sqlite
- archivo sqlite
- base sqlite
- .db
- .sqlite
- consultar tabla
- sql lectura
---

# Conector SQLite (ruvic_sqlite_connector)

## Regla crítica de credenciales

El código generado NUNCA hardcodea rutas ni configuración sensible. Siempre se leen de variables de entorno, disponibles cuando el conector `sqlite` está configurado:

| Variable | Contenido |
|---|---|
| `RUVIC_SQLITE_DATABASE_PATH` | Ruta del archivo SQLite que se abrirá en modo solo lectura |
| `RUVIC_SQLITE_TIMEOUT` | Timeout opcional en segundos para bloqueo local del archivo |
| `RUVIC_SQLITE_MAX_ROWS` | Máximo opcional de filas retornadas por consulta |

Si estas variables NO existen, el conector no está configurado: no generes código que lo use; indica al usuario que lo configure en Settings → Conectores.

El código generado NUNCA usa nombres de variable con segmento de alias `_DEFAULT_`, `_TEST_`, `_PRODUCCION_`, etc. Usa únicamente `RUVIC_SQLITE_*`.

## Conexión

```python
from ruvic_sqlite_connector import SqliteClient

client = SqliteClient()  # lee RUVIC_SQLITE_* del entorno automáticamente
```

## Capacidad 1 — Listar tablas

```python
tables = client.list_tables()
for table in tables:
    print(f"{table['name']} ({table['type']})")
```

Si el usuario también necesita ver vistas:

```python
objects = client.list_tables(include_views=True)
print(objects)
```

## Capacidad 2 — Leer una tabla con límite

```python
rows = client.read_table("clientes", limit=50)
for row in rows:
    print(row)  # cada fila es un dict {columna: valor}
```

Usa límites razonables. El conector nunca retornará más filas que `RUVIC_SQLITE_MAX_ROWS`.

## Capacidad 3 — Ejecutar consulta de lectura

```python
rows = client.execute_read_query(
    "SELECT id, nombre, ciudad FROM clientes WHERE ciudad = ? LIMIT 20",
    params=["Bogotá"],
)
for row in rows:
    print(row)
```

`execute_read_query` solo permite consultas que empiecen por `SELECT` o `WITH`. Bloquea por diseño cláusulas como `INSERT`, `UPDATE`, `DELETE`, `DROP`, `CREATE`, `ALTER`, `VACUUM` y `PRAGMA`.

## Manejo de errores

```python
from ruvic_sqlite_connector import (
    SqliteAuthError,
    SqliteConfigError,
    SqliteDataError,
    SqliteNetworkError,
    SqliteSecurityError,
)

try:
    rows = client.execute_read_query("SELECT * FROM clientes LIMIT 10")
except SqliteConfigError as exc:
    print(f"Configuración inválida: {exc}")
except SqliteAuthError:
    print("No hay permisos de lectura sobre el archivo SQLite")
except SqliteNetworkError:
    print("El archivo SQLite está bloqueado o no respondió a tiempo")
except SqliteSecurityError as exc:
    print(f"Consulta bloqueada por seguridad: {exc}")
except SqliteDataError as exc:
    print(f"Error de datos o consulta: {exc}")
```

## Buenas prácticas al generar código

1. Lee configuración SOLO de `RUVIC_SQLITE_*`; el constructor `SqliteClient()` ya lo hace.
2. Nunca intentes crear, actualizar, eliminar, adjuntar, vaciar o modificar datos SQLite con este conector.
3. Usa `read_table()` para lecturas simples de una tabla y `execute_read_query()` para filtros o joins de solo lectura.
4. Usa `LIMIT` razonable en consultas SQL para evitar respuestas demasiado grandes.
5. No uses nombres de tabla proporcionados por el usuario sin validarlos; `read_table()` ya valida identificadores.
6. Maneja `SqliteSecurityError` cuando el usuario pida una consulta de escritura: explica que el conector es de solo lectura.
