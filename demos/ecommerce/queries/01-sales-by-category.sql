-- name: Ventas por categoria y trimestre
-- description: Ingreso neto y unidades por categoria de producto en cada trimestre.
SELECT
    p.category                          AS categoria,
    d.calendar_year                     AS anio,
    d.calendar_quarter                  AS trimestre,
    COUNT(f.order_id)                   AS pedidos,
    SUM(f.quantity)                     AS unidades,
    ROUND(SUM(f.net_amount), 2)         AS ingreso_neto
FROM fact_sales f
JOIN dim_product p ON p.product_key = f.product_key
JOIN dim_date d    ON d.date_key = f.date_key
WHERE f.status_key <> (SELECT status_key FROM dim_status WHERE status_name = 'cancelled')
GROUP BY p.category, d.calendar_year, d.calendar_quarter
ORDER BY d.calendar_year, d.calendar_quarter, ingreso_neto DESC;
