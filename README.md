# Conector SQLite para Ruvic

Conector Ruvic de solo lectura para consultar archivos SQLite (`.sqlite`, `.sqlite3`, `.db`). Permite listar tablas, leer una tabla con límite y ejecutar consultas `SELECT`/`WITH` seguras.

## Capacidades

1. `list_tables(include_views=False)`: lista tablas del archivo SQLite y opcionalmente vistas.
2. `read_table(table, limit=100, offset=0)`: lee filas de una tabla con límite.
3. `execute_read_query(query, params=None, max_rows=None)`: ejecuta consultas de lectura `SELECT`/`WITH`.

## Lo que NO soporta

- No crea tablas.
- No inserta registros.
- No actualiza registros.
- No elimina registros.
- No ejecuta `PRAGMA`, `VACUUM`, `ATTACH`, `DROP`, `ALTER`, `INSERT`, `UPDATE` ni `DELETE`.

El archivo se abre usando `mode=ro`, y el cliente bloquea cláusulas de escritura antes de ejecutar consultas libres.

## Instalación

Python soportado: **3.10+**. No requiere dependencias externas; usa `sqlite3` de la librería estándar de Python.

Desde Git:

```bash
pip install git+https://github.com/tu-org/conector-sqlite.git#subdirectory=lib
```

Instalación local:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ./lib
```

## Variables de entorno

| Variable | Obligatoria | Descripción | Default |
|---|---:|---|---|
| `RUVIC_SQLITE_DATABASE_PATH` | Sí | Ruta del archivo SQLite accesible por el runtime | — |
| `RUVIC_SQLITE_TIMEOUT` | No | Timeout en segundos si el archivo está bloqueado | `10` |
| `RUVIC_SQLITE_MAX_ROWS` | No | Máximo de filas retornadas por consulta | `1000` |

Ejemplo:

```bash
export RUVIC_SQLITE_DATABASE_PATH=/data/clientes.sqlite
export RUVIC_SQLITE_TIMEOUT=10
export RUVIC_SQLITE_MAX_ROWS=1000
```

## Prerrequisitos y permisos

- El archivo SQLite debe existir en una ruta accesible desde el runtime de Ruvic.
- El usuario/proceso que ejecuta Ruvic necesita permiso de lectura sobre el archivo.
- El usuario/proceso también necesita permiso de lectura/ejecución sobre el directorio que contiene el archivo.
- No se requieren permisos de escritura.

## Crear una base de prueba local

```bash
python - <<'PY'
import sqlite3
conn = sqlite3.connect('demo.sqlite')
conn.execute('CREATE TABLE clientes (id INTEGER PRIMARY KEY, nombre TEXT, ciudad TEXT)')
conn.executemany('INSERT INTO clientes (nombre, ciudad) VALUES (?, ?)', [
    ('ACME', 'Bogotá'),
    ('Globex', 'Medellín'),
])
conn.commit()
conn.close()
PY

export RUVIC_SQLITE_DATABASE_PATH="$PWD/demo.sqlite"
```

## Prueba de conexión

```bash
python test_connection.py
```

Debe devolver:

```text
OK: Conexión exitosa al archivo SQLite configurado...
```

Sin variables de entorno debe fallar limpiamente, sin traceback:

```text
FALLO: Faltan variables de entorno del conector sqlite: RUVIC_SQLITE_DATABASE_PATH...
```

## Validación local completa

```bash
python validate_local.py
```

El script prueba:

1. `ping()`.
2. `list_tables()`.
3. `read_table()` sobre la primera tabla encontrada.
4. `execute_read_query()`.
5. Bloqueo de seguridad contra `DELETE`.

## Uso en Python

```python
from ruvic_sqlite_connector import SqliteClient, setup_logging

setup_logging("INFO")
client = SqliteClient()

print(client.list_tables())
print(client.read_table("clientes", limit=10))
print(client.execute_read_query("SELECT id, nombre FROM clientes LIMIT 5"))
```

## Errores comunes

| Error | Causa probable | Solución |
|---|---|---|
| Faltan variables de entorno | `RUVIC_SQLITE_DATABASE_PATH` no está configurada | Configura el conector en Settings → Conectores |
| El archivo SQLite no existe | Ruta incorrecta o archivo no montado en el runtime | Verifica la ruta y el montaje del archivo |
| Permisos insuficientes | El runtime no puede leer el archivo o directorio | Ajusta permisos de lectura |
| Consulta bloqueada | Se intentó ejecutar escritura o un statement no `SELECT/WITH` | Usa solo consultas de lectura |
| Tabla no existe | Nombre de tabla incorrecto | Ejecuta `list_tables()` para ver tablas disponibles |

## Limitaciones

- Diseñado para archivos SQLite locales o montados en el runtime, no para servidores remotos.
- No modifica datos por diseño.
- Los nombres de tabla en `read_table()` deben ser identificadores simples: letras, números y guion bajo.
- `execute_read_query()` no agrega `LIMIT` automáticamente a la consulta; limita las filas retornadas con `fetchmany`, pero se recomienda incluir `LIMIT` en el SQL.
