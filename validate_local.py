"""Validación local del conector SQLite.

Ejercita todas las capacidades contra un archivo SQLite real indicado en
RUVIC_SQLITE_DATABASE_PATH. No usa mocks y no modifica datos.
"""

from __future__ import annotations

from ruvic_sqlite_connector import SqliteClient, SqliteSecurityError, setup_logging

setup_logging("INFO")
client = SqliteClient()

print("== Ping ==")
print(client.ping())

print("== 1. Tablas ==")
tables = client.list_tables(include_views=True)
for table in tables:
    print(f"  {table['name']} ({table['type']})")

if tables:
    first_table = tables[0]["name"]
    print(f"== 2. Lectura de tabla: {first_table} ==")
    rows = client.read_table(first_table, limit=5)
    for row in rows:
        print(f"  {row}")
else:
    print("No hay tablas visibles para probar read_table().")

print("== 3. Consulta de lectura ==")
count_rows = client.execute_read_query(
    "SELECT name, type FROM sqlite_master WHERE type IN ('table', 'view') ORDER BY name LIMIT 10"
)
for row in count_rows:
    print(f"  {row}")

print("== 4. Bloqueo de seguridad ==")
try:
    client.execute_read_query("DELETE FROM cualquier_tabla")
except SqliteSecurityError as exc:
    print(f"  OK bloqueo confirmado: {exc}")
else:
    raise RuntimeError("FALLO: el conector no bloqueó una consulta DELETE")
