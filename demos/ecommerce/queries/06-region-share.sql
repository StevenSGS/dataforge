-- name: Concentracion por region
-- description: Peso de cada region sobre el ingreso total y su ticket medio.
SELECT
    r.region_name                       AS region,
    COUNT(DISTINCT c.customer_key)      AS clientes,
    COUNT(f.order_id)                   AS pedidos,
    ROUND(SUM(f.net_amount), 2)         AS ingreso_neto,
    ROUND(100.0 * SUM(f.net_amount) / (SELECT SUM(net_amount) FROM fact_sales), 2)
                                        AS cuota_pct,
    ROUND(AVG(f.net_amount), 2)         AS ticket_medio
FROM fact_sales f
JOIN dim_region r   ON r.region_key = f.region_key
JOIN dim_customer c ON c.customer_key = f.customer_key
GROUP BY r.region_name
ORDER BY ingreso_neto DESC;
