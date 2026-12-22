-- 03_unions.sql
-- Objetivo: consolidar fuentes con el mismo esquema (2025 y 2026) usando UNION / UNION ALL.
-- UNION compara filas completas y elimina duplicados (más costoso); UNION ALL solo apila.

-- @Q 3A Ventas mensuales consolidadas 2025 + 2026 (UNION ALL: acá los duplicados SÍ importan)
SELECT SUBSTR(CAST(t.fecha_orden AS VARCHAR(10)), 1, 7) AS mes,
       COUNT(*)       AS ordenes,
       SUM(t.monto)   AS ventas
FROM (
    SELECT fecha_orden, monto FROM ordenes_2025
    UNION ALL
    SELECT fecha_orden, monto FROM ordenes_2026
) t
GROUP BY SUBSTR(CAST(t.fecha_orden AS VARCHAR(10)), 1, 7)
ORDER BY mes;

-- @Q 3B Clientes activos en alguno de los dos años (UNION: sin repetidos)
SELECT COUNT(*) AS clientes_activos_union
FROM (
    SELECT id_cliente FROM ordenes_2025
    UNION
    SELECT id_cliente FROM ordenes_2026
) t;

-- @Q 3C Mismo conteo con UNION ALL (cuenta cada orden: muestra por qué UNION ALL no sirve acá)
SELECT COUNT(*) AS filas_union_all
FROM (
    SELECT id_cliente FROM ordenes_2025
    UNION ALL
    SELECT id_cliente FROM ordenes_2026
) t;
