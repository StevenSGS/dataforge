-- name: Tendencia anual por contaminante
-- description: Media anual de cada contaminante, con el maximo diario observado.
SELECT
    p.pollutant_code                    AS contaminante,
    p.unit_name                         AS unidad,
    d.calendar_year                     AS anio,
    ROUND(AVG(f.value_ugm3), 2)         AS media,
    ROUND(MAX(f.value_ugm3), 2)         AS maximo
FROM fact_air_quality f
JOIN dim_pollutant p ON p.pollutant_key = f.pollutant_key
JOIN dim_date d      ON d.date_key = f.date_key
GROUP BY p.pollutant_code, p.unit_name, d.calendar_year
ORDER BY contaminante, anio;
