-- name: Telemetria de recursos
-- description: Evolucion mensual de la utilizacion media de CPU, memoria y almacenamiento.
SELECT
    dt.calendar_year                    AS anio,
    dt.calendar_month                   AS mes,
    ROUND(AVG(CASE WHEN dm.metric_name = 'cpu_utilization_pct' THEN fh.metric_value END), 2)
                                        AS cpu_pct,
    ROUND(AVG(CASE WHEN dm.metric_name = 'memory_usage_pct' THEN fh.metric_value END), 2)
                                        AS memoria_pct,
    ROUND(AVG(CASE WHEN dm.metric_name = 'storage_usage_pct' THEN fh.metric_value END), 2)
                                        AS almacenamiento_pct
FROM fact_analytics_history fh
JOIN dim_metric dm ON dm.metric_key = fh.metric_key
JOIN dim_time dt   ON dt.time_key = fh.time_key
WHERE dm.metric_name LIKE '%_pct'
GROUP BY dt.calendar_year, dt.calendar_month
ORDER BY anio, mes;
