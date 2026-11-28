-- name: Clientes con mayor ingreso
-- description: Clientes ordenados por ingreso neto acumulado, con su numero de pedidos.
SELECT
    c.customer_name                     AS cliente,
    c.segment                           AS segmento,
    r.country_name                      AS pais,
    COUNT(f.order_id)                   AS pedidos,
    ROUND(SUM(f.net_amount), 2)         AS ingreso_neto
FROM fact_sales f
JOIN dim_customer c ON c.customer_key = f.customer_key
JOIN dim_region r   ON r.region_key = c.region_key
GROUP BY c.customer_name, c.segment, r.country_name
ORDER BY ingreso_neto DESC, cliente;
