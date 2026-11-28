-- name: Fin de semana frente a laborable
-- description: Media por tipo de dia, para medir el peso del trafico en cada contaminante.
SELECT
    p.pollutant_code                    AS contaminante,
    CASE WHEN d.weekday_number >= 6 THEN 'fin de semana' ELSE 'laborable' END AS tipo_dia,
    COUNT(*)                            AS lecturas,
    ROUND(AVG(f.value_ugm3), 2)         AS media
FROM fact_air_quality f
JOIN dim_pollutant p ON p.pollutant_key = f.pollutant_key
JOIN dim_date d      ON d.date_key = f.date_key
GROUP BY p.pollutant_code, tipo_dia
ORDER BY contaminante, tipo_dia;
