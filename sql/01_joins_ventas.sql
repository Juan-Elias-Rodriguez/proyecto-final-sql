-- 01_joins_ventas.sql
-- Objetivo: integrar ordenes, clientes y productos con INNER JOIN.
-- Compatible con SQLite y PostgreSQL (mismo texto, sin cambios).

-- @Q 1A Ventas 2026 por ciudad y categoría (INNER JOIN de tres tablas)
SELECT c.ciudad,
       p.categoria,
       COUNT(*)      AS ordenes,
       SUM(o.monto)  AS ventas
FROM ordenes_2026 o
INNER JOIN clientes  c ON c.id_cliente  = o.id_cliente
INNER JOIN productos p ON p.id_producto = o.id_producto
WHERE o.fecha_orden BETWEEN '2026-01-01' AND '2026-12-22'
GROUP BY c.ciudad, p.categoria
ORDER BY ventas DESC, c.ciudad, p.categoria;

-- @Q 1B Los 10 clientes con más ventas en 2026
SELECT c.id_cliente,
       c.nombre,
       c.ciudad,
       COUNT(*)      AS ordenes,
       SUM(o.monto)  AS ventas
FROM ordenes_2026 o
INNER JOIN clientes c ON c.id_cliente = o.id_cliente
GROUP BY c.id_cliente, c.nombre, c.ciudad
ORDER BY ventas DESC, c.id_cliente
LIMIT 10;
