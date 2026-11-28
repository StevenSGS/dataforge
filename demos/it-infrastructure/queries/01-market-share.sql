-- name: Cuota de mercado por familia
-- description: Ultima cuota observada de cada sistema operativo, agrupada por familia de producto.
SELECT
    dp.product_family                   AS familia,
    dp.product_name                     AS producto,
    dv.vendor_name                      AS proveedor,
    dt.time_key                         AS fecha,
    ROUND(fc.metric_value, 2)           AS cuota_pct
FROM fact_analytics_current fc
JOIN dim_product dp ON dp.product_key = fc.product_key
JOIN dim_vendor dv  ON dv.vendor_key = fc.vendor_key
JOIN dim_metric dm  ON dm.metric_key = fc.metric_key
JOIN dim_time dt    ON dt.time_key = fc.time_key
WHERE dm.metric_name = 'market_share_pct'
ORDER BY familia, cuota_pct DESC;
