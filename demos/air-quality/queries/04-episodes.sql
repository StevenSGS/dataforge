-- name: Episodios frente a rutina
-- description: Diferencia entre dias marcados como episodio y dias de rutina, por contaminante.
SELECT
    p.pollutant_code                    AS contaminante,
    f.reading_flag                      AS tipo,
    COUNT(*)                            AS lecturas,
    ROUND(AVG(f.value_ugm3), 2)         AS media
FROM fact_air_quality f
JOIN dim_pollutant p ON p.pollutant_key = f.pollutant_key
GROUP BY p.pollutant_code, f.reading_flag
ORDER BY contaminante, tipo;
