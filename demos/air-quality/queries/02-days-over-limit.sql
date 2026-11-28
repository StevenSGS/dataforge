-- name: Dias sobre el umbral
-- description: Dias por ciudad y contaminante en que se supera la referencia de la OMS.
SELECT
    c.city_name                         AS ciudad,
    p.pollutant_code                    AS contaminante,
    p.reference_ugm3                    AS referencia,
    COUNT(*)                            AS dias_sobre_umbral,
    ROUND(AVG(f.value_ugm3), 2)         AS media_periodo
FROM fact_air_quality f
JOIN dim_city c      ON c.city_key = f.city_key
JOIN dim_pollutant p ON p.pollutant_key = f.pollutant_key
WHERE f.value_ugm3 > p.reference_ugm3
GROUP BY c.city_name, p.pollutant_code, p.reference_ugm3
ORDER BY dias_sobre_umbral DESC;
