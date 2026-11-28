-- name: Calidad de datos por fuente
-- description: Una fila por fuente, sin repetirla. Separa las marcas que documentan el origen (informativas) de las que senalan un problema real en el dato.
SELECT
    fs.source_name                      AS fuente,
    COUNT(*)                            AS observaciones,
    COUNT(DISTINCT fh.quality_flag)     AS marcas_distintas,
    SUM(CASE WHEN fh.quality_flag IN (
            'unmapped_summary', 'multiple_os_mentions',
            'contains_clipped_percentages', 'clipped_to_zero',
            'clipped_to_hundred', 'missing_value'
        ) THEN 1 ELSE 0 END)            AS observaciones_con_incidencia,
    SUM(CASE WHEN fh.quality_flag IN (
            'unmapped_summary', 'multiple_os_mentions',
            'contains_clipped_percentages', 'clipped_to_zero',
            'clipped_to_hundred', 'missing_value'
        ) THEN 0 ELSE 1 END)            AS observaciones_limpias,
    ROUND(
        100.0 * SUM(CASE WHEN fh.quality_flag IN (
            'unmapped_summary', 'multiple_os_mentions',
            'contains_clipped_percentages', 'clipped_to_zero',
            'clipped_to_hundred', 'missing_value'
        ) THEN 0 ELSE 1 END) / COUNT(*),
        2
    )                                   AS limpias_pct
FROM fact_analytics_history fh
JOIN dim_source fs ON fs.source_key = fh.source_key
GROUP BY fs.source_name
ORDER BY observaciones DESC;
