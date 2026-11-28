-- name: Crecimiento mensual
-- description: Ingreso neto por mes con la variacion frente al mes anterior.
SELECT
    d.calendar_year                     AS anio,
    d.calendar_month                    AS mes,
    ROUND(SUM(f.net_amount), 2)         AS ingreso_neto,
    ROUND(
        SUM(f.net_amount)
        - LAG(SUM(f.net_amount)) OVER (ORDER BY d.calendar_year, d.calendar_month),
        2
    )                                   AS variacion_mes_anterior
FROM fact_sales f
JOIN dim_date d ON d.date_key = f.date_key
GROUP BY d.calendar_year, d.calendar_month
ORDER BY d.calendar_year, d.calendar_month;
