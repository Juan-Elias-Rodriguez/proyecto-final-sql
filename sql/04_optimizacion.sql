-- 04_optimizacion.sql
-- Objetivo: medir el efecto de los índices sobre consultas con JOIN y filtro.
-- Las consultas son las mismas antes y después; solo cambia la presencia de los índices.

-- @Q O1 Órdenes de un cliente en un rango de fechas (búsqueda puntual)
SELECT c.nombre, o.id_orden, o.fecha_orden, o.monto
FROM clientes c
INNER JOIN ordenes_2026 o ON o.id_cliente = c.id_cliente
WHERE c.id_cliente = 1234
  AND o.fecha_orden BETWEEN '2026-06-01' AND '2026-09-30'
ORDER BY o.id_orden;

-- @Q O2 Ventas por categoría en una semana (filtro por fecha muy selectivo)
SELECT p.categoria, COUNT(*) AS ordenes, SUM(o.monto) AS ventas
FROM ordenes_2026 o
INNER JOIN productos p ON p.id_producto = o.id_producto
WHERE o.fecha_orden BETWEEN '2026-12-01' AND '2026-12-07'
GROUP BY p.categoria
ORDER BY p.categoria;

-- Índices propuestos (se crean en el notebook, después de medir la línea base)
-- CREATE INDEX idx_o26_cliente_fecha ON ordenes_2026 (id_cliente, fecha_orden);
-- CREATE INDEX idx_o26_fecha         ON ordenes_2026 (fecha_orden);
