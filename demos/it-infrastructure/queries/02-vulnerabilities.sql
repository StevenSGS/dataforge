-- name: Vulnerabilidades por producto y anio
-- description: Numero de CVE y CVSS medio por producto y anio. Los resumenes no reconocidos se agrupan al final como "Sin clasificar", nunca mezclados con los identificados.
SELECT
    dp.product_name                     AS producto,
    dt.calendar_year                    AS anio,
    SUM(CASE WHEN dm.metric_name = 'vulnerability_count' THEN fh.metric_value ELSE 0 END)
                                        AS vulnerabilidades,
    ROUND(AVG(CASE WHEN dm.metric_name = 'average_cvss' THEN fh.metric_value END), 2)
                                        AS cvss_medio,
    SUM(CASE WHEN dm.metric_name = 'critical_vulnerability_count' THEN fh.metric_value ELSE 0 END)
                                        AS criticas
FROM fact_analytics_history fh
JOIN dim_product dp ON dp.product_key = fh.product_key
JOIN dim_metric dm  ON dm.metric_key = fh.metric_key
JOIN dim_time dt    ON dt.time_key = fh.time_key
WHERE dm.metric_name IN ('vulnerability_count', 'average_cvss', 'critical_vulnerability_count')
GROUP BY dp.product_name, dt.calendar_year
ORDER BY
    CASE WHEN dp.product_name = 'Sin clasificar' THEN 1 ELSE 0 END,
    criticas DESC,
    vulnerabilidades DESC;
