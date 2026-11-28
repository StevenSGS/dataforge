# air-quality

Series temporales diarias de calidad del aire. Seis ciudades, cinco
contaminantes y 730 días, con semilla fija.

| Tabla | Filas | Papel |
|---|---|---|
| `stg_air_readings` | 21.900 | Lectura cruda por fecha, ciudad y contaminante |
| `fact_air_quality` | 21.900 | Mismo dato con claves de dimensión |
| `dim_city` | 6 | Ciudad, país, región y coordenadas |
| `dim_pollutant` | 5 | PM2.5, PM10, NO₂, O₃ y SO₂ con su referencia |
| `dim_date` | 730 | Un día por fila |

Cada lectura suma un ciclo estacional, un efecto de fin de semana y un episodio
de contaminación ocasional, así que las consultas de estacionalidad y de días
sobre el umbral devuelven diferencias reales en lugar de ruido uniforme.

Representa el caso temporal: la dimensión de fecha pesa más que el resto y las
consultas preguntan por tendencia, no por agregado.
