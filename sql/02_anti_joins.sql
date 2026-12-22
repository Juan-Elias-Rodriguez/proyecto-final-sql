-- 02_anti_joins.sql
-- Objetivo: encontrar lo que NO tiene coincidencias (LEFT JOIN + IS NULL).
-- INNER JOIN solo devuelve coincidencias; para detectar ausencias hace falta LEFT JOIN.

-- @Q 2A Clientes que nunca compraron en 2026
SELECT COUNT(*) AS clientes_sin_ordenes_2026
FROM clientes c
LEFT JOIN (SELECT DISTINCT id_cliente FROM ordenes_2026) o ON o.id_cliente = c.id_cliente
WHERE o.id_cliente IS NULL;

-- @Q 2B Productos sin ventas en 2026
SELECT p.id_producto, p.nombre, p.categoria
FROM productos p
LEFT JOIN (SELECT DISTINCT id_producto FROM ordenes_2026) o ON o.id_producto = p.id_producto
WHERE o.id_producto IS NULL
ORDER BY p.id_producto;

-- @Q 2C Clientes que compraron en 2025 y no volvieron a comprar en 2026 (fuga)
SELECT COUNT(*) AS clientes_en_fuga
FROM (SELECT DISTINCT id_cliente FROM ordenes_2025) a
LEFT JOIN (SELECT DISTINCT id_cliente FROM ordenes_2026) b ON b.id_cliente = a.id_cliente
WHERE b.id_cliente IS NULL;

-- @Q 2D Clientes que compraron en ambos años (retención)
SELECT COUNT(*) AS clientes_en_ambos_anios
FROM (SELECT DISTINCT id_cliente FROM ordenes_2025) a
INNER JOIN (SELECT DISTINCT id_cliente FROM ordenes_2026) b ON b.id_cliente = a.id_cliente;
