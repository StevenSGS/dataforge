-- name: Adopcion por pais
-- description: Paises con mas menciones de cada sistema operativo en la encuesta a desarrolladores.
SELECT
    dr.region_name                      AS pais,
    dp.product_name                     AS producto,
    SUM(fh.metric_value)                AS menciones
FROM fact_analytics_history fh
JOIN dim_region dr  ON dr.region_key = fh.region_key
JOIN dim_product dp ON dp.product_key = fh.product_key
JOIN dim_metric dm  ON dm.metric_key = fh.metric_key
WHERE dm.metric_name = 'professional_user_count'
GROUP BY dr.region_name, dp.product_name
HAVING SUM(fh.metric_value) > 20
ORDER BY menciones DESC;
