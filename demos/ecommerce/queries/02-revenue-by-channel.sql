-- name: Ingreso por canal y segmento
-- description: Ticket medio y margen de descuento por canal de venta y segmento de cliente.
SELECT
    ch.channel_name                     AS canal,
    c.segment                           AS segmento,
    COUNT(f.order_id)                   AS pedidos,
    ROUND(AVG(f.net_amount), 2)         AS ticket_medio,
    ROUND(AVG(f.discount) * 100, 2)     AS descuento_medio_pct
FROM fact_sales f
JOIN dim_channel ch ON ch.channel_key = f.channel_key
JOIN dim_customer c ON c.customer_key = f.customer_key
GROUP BY ch.channel_name, c.segment
ORDER BY canal, ticket_medio DESC;
