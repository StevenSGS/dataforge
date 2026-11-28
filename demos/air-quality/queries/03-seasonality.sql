-- name: Estacionalidad mensual
-- description: Media mensual de PM2.5 por ciudad, para ver el ciclo anual de particulas.
SELECT
    c.city_name                         AS ciudad,
    d.calendar_month                    AS mes,
    ROUND(AVG(f.value_ugm3), 2)         AS media_pm25
FROM fact_air_quality f
JOIN dim_city c      ON c.city_key = f.city_key
JOIN dim_pollutant p ON p.pollutant_key = f.pollutant_key
JOIN dim_date d      ON d.date_key = f.date_key
WHERE p.pollutant_code = 'PM25'
GROUP BY c.city_name, d.calendar_month
ORDER BY ciudad, mes;
