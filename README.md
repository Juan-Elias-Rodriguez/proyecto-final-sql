# Proyecto final SQL: JOINs, UNIONs y optimización

Análisis de ventas 2025–2026 de un comercio ficticio (20.000 clientes, 200 productos, 500.000 órdenes).
Los datos son **sintéticos y deterministas**: se generan con `build_db.py`, así que cualquiera obtiene exactamente los mismos números.

## Contenido
| Ruta | Qué es |
|---|---|
| `build_db.py` | Genera los CSV de `data/` y la base SQLite `data/proyecto.db` |
| `sql/01_joins_ventas.sql` | INNER JOIN de 3 tablas (ventas por ciudad/categoría, top 10 clientes) |
| `sql/02_anti_joins.sql` | LEFT JOIN + IS NULL: clientes sin compras, productos sin ventas, fuga y retención |
| `sql/03_unions.sql` | UNION / UNION ALL: ventas mensuales consolidadas y clientes activos |
| `sql/04_optimizacion.sql` | Consultas O1/O2 medidas antes y después de crear índices |
| `notebook/analisis_ventas.ipynb` | Ejecuta los scripts, valida resultados (pandas, PostgreSQL), mide índices, genera gráficos |
| `validar_postgres.py` | Repite todo en PostgreSQL (opcional) y compara checksums |
| `reporte/Informe_Proyecto_Final_SQL.pdf` | Informe |
| `figures/` | Gráficos y tablas de tiempos |

## Cómo reproducir
```bash
pip install -r requirements.txt
python build_db.py
jupyter nbconvert --to notebook --execute notebook/analisis_ventas.ipynb --output analisis_ventas.ipynb
# opcional (requiere un PostgreSQL local): python validar_postgres.py
```
Los scripts SQL usan solo sintaxis común: corren igual en SQLite y PostgreSQL (verificado con checksums idénticos en las 9 consultas).

## Orden de ejecución, entradas y salidas
1. `build_db.py` — entrada: ninguna (semilla determinista). Salida: `data/*.csv` y `data/proyecto.db` (20.000 clientes, 200 productos, 200.000 + 300.000 órdenes; total 2026 = 222.875.670).
2. `notebook/analisis_ventas.ipynb` — entrada: `data/proyecto.db` y `sql/*.sql`. Salida: gráficos en `figures/`, tabla `figures/tabla_indices_sqlite.csv`, y validaciones (`assert`) contra pandas.
3. `validar_postgres.py` (opcional) — entrada: los CSV y un PostgreSQL local. Salida: `validacion_postgres.json` con checksums, planes y tiempos.

Entorno de las mediciones: contenedor Linux de 2 núcleos, Python 3.13, SQLite 3.x del intérprete, PostgreSQL 16.15 local. Cada tiempo es la mediana de 30 corridas y se repite en 5 rondas alternando sin/con índices.

## Consultas y resultados verificados
| Id | Qué responde | Resultado |
|---|---|---|
| 1A | Ventas 2026 por ciudad y categoría (INNER JOIN de 3 tablas) | 18 filas |
| 1B | Top 10 clientes | 10 filas (empate: 17 órdenes y 23.200 cada uno) |
| 2A | Clientes sin compras en 2026 (`LEFT JOIN ... IS NULL`) | 3.799 |
| 2B | Productos sin ventas en 2026 | 10 (ids 191–200) |
| 2C | Fuga: compraron en 2025 y no en 2026 | 1.700 |
| 2D | Retención: compraron en ambos años | 15.300 |
| 3A | Ventas mensuales 2025+2026 (`UNION ALL`) | 24 meses |
| 3B | Clientes activos (`UNION`, sin repetidos) | 17.901 |
| 3C | Mismo conteo con `UNION ALL` | 500.000 (una fila por orden: no sirve para contar clientes) |

Ejemplo (2A, clientes que nunca compraron en 2026). El `NULL` del lado derecho es lo que marca la ausencia:
```sql
SELECT COUNT(*) AS clientes_sin_compras_2026
FROM clientes c
LEFT JOIN ordenes_2026 o ON o.id_cliente = c.id_cliente
WHERE o.id_orden IS NULL;   -- 3799
```
Los 9 checksums de resultado son idénticos en SQLite y PostgreSQL (ver `validacion_postgres.json` y la última tabla del notebook).

## Índices y planes de ejecución
Índices creados: `idx_o26_cliente_fecha (id_cliente, fecha_orden)` y `idx_o26_fecha (fecha_orden)`.

| Motor | Consulta | Antes (ms) | Después (ms) | Rondas antes | Rondas después |
|---|---|---|---|---|---|
| SQLite | O1 | 18.71 | 0.01 | 31.63 / 34.22 / 18.71 / 18.69 / 17.09 | 0.02 / 0.01 / 0.01 / 0.01 / 0.03 |
| SQLite | O2 | 16.98 | 8.63 | 28.84 / 31.04 / 16.09 / 16.69 / 16.98 | 12.76 / 8.63 / 7.79 / 7.38 / 14.95 |
| PostgreSQL 16 | O1 | 18.7 | 0.04 | 18.70 / 23.85 / 15.11 / 15.75 / 19.88 | 0.04 / 0.04 / 0.02 / 0.02 / 0.04 |
| PostgreSQL 16 | O2 | 21.2 | 5.11 | 24.89 / 23.17 / 17.53 / 14.98 / 21.20 | 6.11 / 5.11 / 3.38 / 3.02 / 5.70 |

El orden de magnitud y el cambio de plan son lo robusto; el decimal exacto varía entre rondas.

### Planes EXPLAIN (PostgreSQL 16)
**O1 sin índices**
```
Gather Merge  (cost=6089.55..6090.01 rows=4 width=25)
  Workers Planned: 1
  ->  Sort  (cost=5089.54..5089.55 rows=4 width=25)
        Sort Key: o.id_orden
        ->  Nested Loop  (cost=0.29..5089.50 rows=4 width=25)
              ->  Parallel Seq Scan on ordenes_2026 o  (cost=0.00..5056.24 rows=4 width=16)
                    Filter: ((fecha_orden >= '2026-06-01'::date) AND (fecha_orden <= '2026-09-30'::date) AND (id_cliente = 1234))
              ->  Index Scan using clientes_pkey on clientes c  (cost=0.29..8.30 rows=1 width=17)
                    Index Cond: (id_cliente = 1234)
```
**O1 con índices**
```
Sort  (cost=36.05..36.07 rows=6 width=25)
  Sort Key: o.id_orden
  ->  Nested Loop  (cost=4.79..35.98 rows=6 width=25)
        ->  Index Scan using clientes_pkey on clientes c  (cost=0.29..8.30 rows=1 width=17)
              Index Cond: (id_cliente = 1234)
        ->  Bitmap Heap Scan on ordenes_2026 o  (cost=4.50..27.61 rows=6 width=16)
              Recheck Cond: ((id_cliente = 1234) AND (fecha_orden >= '2026-06-01'::date) AND (fecha_orden <= '2026-09-30'::date))
              ->  Bitmap Index Scan on idx_o26_cliente_fecha  (cost=0.00..4.50 rows=6 width=0)
                    Index Cond: ((id_cliente = 1234) AND (fecha_orden >= '2026-06-01'::date) AND (fecha_orden <= '2026-09-30'::date))
```
**O2 sin índices**
```
Finalize GroupAggregate  (cost=5657.20..5657.73 rows=4 width=26)
  Group Key: p.categoria
  ->  Gather Merge  (cost=5657.20..5657.66 rows=4 width=26)
        Workers Planned: 1
        ->  Sort  (cost=4657.19..4657.20 rows=4 width=26)
              Sort Key: p.categoria
              ->  Partial HashAggregate  (cost=4657.11..4657.15 rows=4 width=26)
                    Group Key: p.categoria
                    ->  Hash Join  (cost=6.50..4630.92 rows=3493 width=14)
                          Hash Cond: (o.id_producto = p.id_producto)
                          ->  Parallel Seq Scan on ordenes_2026 o  (cost=0.00..4615.06 rows=3493 width=8)
                                Filter: ((fecha_orden >= '2026-12-01'::date) AND (fecha_orden <= '2026-12-07'::date))
                          ->  Hash  (cost=4.00..4.00 rows=200 width=14)
                                ->  Seq Scan on productos p  (cost=0.00..4.00 rows=200 width=14)
```
**O2 con índices**
```
Sort  (cost=2210.07..2210.08 rows=4 width=26)
  Sort Key: p.categoria
  ->  HashAggregate  (cost=2209.99..2210.03 rows=4 width=26)
        Group Key: p.categoria
        ->  Hash Join  (cost=91.98..2165.31 rows=5957 width=14)
              Hash Cond: (o.id_producto = p.id_producto)
              ->  Bitmap Heap Scan on ordenes_2026 o  (cost=85.48..2142.84 rows=5957 width=8)
                    Recheck Cond: ((fecha_orden >= '2026-12-01'::date) AND (fecha_orden <= '2026-12-07'::date))
                    ->  Bitmap Index Scan on idx_o26_fecha  (cost=0.00..83.99 rows=5957 width=0)
                          Index Cond: ((fecha_orden >= '2026-12-01'::date) AND (fecha_orden <= '2026-12-07'::date))
              ->  Hash  (cost=4.00..4.00 rows=200 width=14)
                    ->  Seq Scan on productos p  (cost=0.00..4.00 rows=200 width=14)
```

Planes de SQLite (`EXPLAIN QUERY PLAN`): O1 pasa de `SCAN o` a `SEARCH o USING INDEX idx_o26_cliente_fecha`; O2 pasa de `SCAN o` a `SEARCH o USING INDEX idx_o26_fecha`. Reescribir O2 con una subconsulta que filtra antes del JOIN dio el mismo plan y tiempos superpuestos: no mejora nada demostrable.

## Uso de asistentes de IA (Claude)
Claude se usó para estructurar el proyecto, escribir scripts y redactar textos. Cada resultado se validó por otra vía (pandas y un segundo motor). Correcciones hechas tras la revisión: (1) la primera versión de los datos hacía que la consulta de fuga diera 0; se rediseñó la generación; (2) una medición única de O2 mostró una mejora falsa por ruido; se pasó a rondas alternadas; (3) cifras escritas a mano en el notebook quedaron desactualizadas y se corrigieron.

## Límites
- Datos sintéticos y muy regulares (de ahí el empate en el top 10); los patrones están construidos a propósito para poder verificar resultados.
- Los tiempos dependen de la máquina y tienen ruido; con 300.000 filas el efecto de los índices es claro pero no equivale a producción.
- SQLite y PostgreSQL se midieron por separado y no son comparables entre sí en tiempos absolutos.
