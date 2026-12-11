# Migraciones

Las migraciones viven en `core/migrations/` y se generan con `python manage.py makemigrations core`.
Se aplican con `python manage.py migrate` (el script `build.sh` lo hace en cada despliegue).

| Migración | Contenido |
|-----------|-----------|
| `0001_initial` | Crea `Agricultor`, `Cultivo`, `Inventario`, `MovimientoInventario` y `ReporteSostenibilidad`, con sus claves foráneas, índices y restricciones. |

## Restricciones a nivel de base de datos

Las reglas críticas se aplican también en PostgreSQL, no solo en los serializadores:

- `inventario_cantidad_no_negativa`: el stock nunca puede ser menor que 0.
- `movimiento_cantidad_positiva`: cada movimiento mueve una cantidad mayor que 0.
- `reporte_valores_no_negativos`: agua, fertilizantes y huella de carbono no pueden ser negativos.
- Índices en `(agricultor, tipo)` de cultivos y en `(cultivo, fecha_reporte)` de reportes, pensados para los filtros y agregaciones del resumen.

## Cómo revisar el SQL de una migración

    python manage.py sqlmigrate core 0001

El resultado de este comando está guardado en `docs/evidencias/sqlmigrate-0001.txt`.

## Cómo agregar un cambio de modelo

1. Editar `core/models.py`.
2. `python manage.py makemigrations core` (genera `0002_...`).
3. Revisar el archivo generado y, si corresponde, su SQL con `sqlmigrate`.
4. `python manage.py migrate` y ejecutar `pytest`.
