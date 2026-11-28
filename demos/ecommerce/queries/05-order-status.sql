-- name: Estado de pedidos
-- description: Reparto de pedidos e ingreso por estado, para ver la tasa de cancelacion y devolucion.
SELECT
    s.status_name                       AS estado,
    COUNT(f.order_id)                   AS pedidos,
    ROUND(100.0 * COUNT(f.order_id) / (SELECT COUNT(*) FROM fact_sales), 2) AS porcentaje,
    ROUND(SUM(f.net_amount), 2)         AS ingreso_neto
FROM fact_sales f
JOIN dim_status s ON s.status_key = f.status_key
GROUP BY s.status_name
ORDER BY pedidos DESC;
