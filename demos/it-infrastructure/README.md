# it-infrastructure

Esquema en estrella sobre adopción de sistemas operativos, vulnerabilidades
públicas y telemetría de recursos. Diez tablas: una de staging, siete
dimensiones y dos tablas de hechos.

| Fuente | Qué aporta |
|---|---|
| StatCounter | Cuota de mercado mensual por sistema operativo, histórico y reciente |
| NIST NVD | Recuento de CVE, CVSS medio y críticas por producto y mes |
| Stack Overflow Developer Survey 2025 | Uso profesional y personal por país y segmento |
| Telemetría interna ficticia | CPU, memoria, almacenamiento y carga por día |

Los dos hechos separan la tendencia larga (`fact_analytics_history`) del último
estado conocido de cada combinación (`fact_analytics_current`), que es lo que
consume un panel operativo.

Los CSV de origen se obtienen aparte, y quedan donde el cargador los busca solo:

```sh
python3 scripts/fetch_sources.py --demo it-infrastructure
```

El destino por defecto es `~/.local/state/dataforge/sources/it-infrastructure/`.
Para apuntar a un fork, `DATAFORGE_SOURCE_BASE=https://media.githubusercontent.com/media/<usuario>/<repo>/main/source/`
o `--base-url` con la misma forma.

Con las cinco fuentes completas el resultado son 42.698 filas de histórico y
30.784 de instantánea actual, repartidas en siete dimensiones: 23 productos, 177
regiones, 163 clientes y 11 métricas.

Un clon sin Git LFS trae punteros de 130 bytes en lugar de datos. El cargador los
detecta y se detiene: con la encuesta como puntero el histórico baja a 11.975
filas, porque esa fuente aporta cero, y el resultado se parece al correcto sin
serlo.

`Reporte.pbix` en esta carpeta es el panel de Power BI que consume el esquema.
Apunta a las tablas `fact_analytics_history` y `fact_analytics_current`, así que
sirve con cualquiera de los cuatro motores una vez creado el esquema.
