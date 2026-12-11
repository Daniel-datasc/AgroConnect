#!/usr/bin/env bash
# Evidencia de la base de datos PostgreSQL de AgroConnect: estructura, restricciones y datos.
# Uso: DATABASE_URL='postgres://usuario:clave@host/base?sslmode=require' ./scripts/evidencia_bd.sh | tee evidencia-bd.txt
# Requiere el cliente psql (en Fedora: sudo dnf install postgresql).
set -uo pipefail

if [ -z "${DATABASE_URL:-}" ]; then
  echo "Define DATABASE_URL antes de ejecutar este script." >&2
  exit 1
fi

TABLAS="core_agricultor core_cultivo core_inventario core_movimientoinventario core_reportesostenibilidad"

sql() {
  printf '\n=== %s ===\n' "$1"
  psql "$DATABASE_URL" -X -P pager=off -c "$2"
}

sql "1. Motor y base de datos" \
  "SELECT current_database() AS base, current_user AS usuario, split_part(version(), ' on ', 1) AS motor;"

sql "2. Tablas del proyecto" "\\dt core_*"

for tabla in $TABLAS; do
  sql "3. Estructura de $tabla" "\\d $tabla"
done

sql "4. Claves foráneas y restricciones CHECK" \
  "SELECT conrelid::regclass AS tabla, conname AS restriccion, pg_get_constraintdef(oid) AS definicion
   FROM pg_constraint
   WHERE contype IN ('c', 'f') AND conrelid::regclass::text LIKE 'core_%'
   ORDER BY 1, 2;"

sql "5. Índices" \
  "SELECT tablename AS tabla, indexname AS indice FROM pg_indexes WHERE tablename LIKE 'core_%' ORDER BY 1, 2;"

sql "6. Migraciones aplicadas (creación de las tablas)" \
  "SELECT app, name, applied FROM django_migrations WHERE app = 'core' ORDER BY id;"

sql "7. Poblamiento: filas por tabla" \
  "SELECT 'agricultores' AS tabla, count(*) AS filas FROM core_agricultor
   UNION ALL SELECT 'cultivos', count(*) FROM core_cultivo
   UNION ALL SELECT 'inventarios', count(*) FROM core_inventario
   UNION ALL SELECT 'movimientos', count(*) FROM core_movimientoinventario
   UNION ALL SELECT 'reportes', count(*) FROM core_reportesostenibilidad;"

sql "8. Agricultores" "SELECT id, nombre, email, user_id FROM core_agricultor ORDER BY id;"

sql "9. Cultivos con su agricultor" \
  "SELECT c.id, c.nombre, c.tipo, c.superficie, a.nombre AS agricultor
   FROM core_cultivo c JOIN core_agricultor a ON a.id = c.agricultor_id ORDER BY c.id;"

sql "10. Inventario y movimientos" \
  "SELECT i.id, i.producto, i.cantidad AS stock, i.unidad, m.tipo, m.cantidad AS mov, m.stock_resultante
   FROM core_inventario i LEFT JOIN core_movimientoinventario m ON m.inventario_id = i.id ORDER BY i.id, m.id;"

sql "11. Reportes de sostenibilidad" \
  "SELECT r.id, c.nombre AS cultivo, r.uso_agua, r.uso_fertilizantes, r.huella_carbono, r.fecha_reporte
   FROM core_reportesostenibilidad r JOIN core_cultivo c ON c.id = r.cultivo_id ORDER BY r.id;"

sql "12. Contraseñas almacenadas como hash (solo se muestra el prefijo)" \
  "SELECT id, username, is_staff, left(password, 22) || '...' AS hash FROM auth_user ORDER BY id;"

sql "13. La restricción CHECK rechaza un stock negativo (se espera un ERROR)" \
  "UPDATE core_inventario SET cantidad = -1 WHERE id = (SELECT min(id) FROM core_inventario);"
exit 0
