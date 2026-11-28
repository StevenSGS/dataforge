# ecommerce

Ventas ficticias de dos años en esquema estrella. 50.000 pedidos, 4.000
clientes y 20 productos, generados con `random.Random(20260401)`.

| Tabla | Filas | Papel |
|---|---|---|
| `stg_orders` | 50.000 | Pedido crudo, una fila por línea de venta |
| `fact_sales` | 50.000 | Hechos con claves de dimensión, cantidad e importe |
| `dim_customer` | 4.000 | Cliente, segmento y región |
| `dim_product` | 20 | Producto, categoría y precio de tarifa |
| `dim_date` | 730 | Un día por fila, con año, trimestre y día de la semana |
| `dim_region` | 8 | País y región comercial |
| `dim_channel` | 4 | Web, móvil, marketplace y tienda |
| `dim_status` | 5 | Entregado, enviado, pendiente, cancelado, devuelto |

El generador reparte los pedidos con una tendencia creciente, más volumen los
fines de semana y un descuento mayor en cuentas empresariales, de modo que las
consultas de crecimiento y de ticket medio tienen algo que medir.

Las seis consultas cubren agregación por categoría y trimestre, canal, mes,
cliente, estado y región.
