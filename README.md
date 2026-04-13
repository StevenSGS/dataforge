<div align="center">
  <h1>Data Warehouse InfraCore 📊</h1>
  <p><strong>Un ecosistema analítico automatizado "One-Click" para Inteligencia de Negocios y Reportería de Infraestructura IT.</strong></p>
</div>

<br />

## 🌟 Visión General

**DW InfraCore** es una solución robusta de Data Warehouse diseñada para orquestar la extracción, transformación y carga (ETL) de métricas masivas de servidores, sistemas operativos y telemetría de hardware. Está concebida bajo arquitectura **Docker** y **SQL Server**, integrando **Python** para pre-procesamiento de archivos y **Pentaho Data Integration (Spoon)** para la construcción y modelado del cubo analítico en un *Esquema de Estrella* (Star Schema).

Su principal enfoque es la **automatización** y **portabilidad**: Basta con ejecutar un único script bash o PowerShell (`start.ps1` o `start.sh`) para que todo el clúster se despliegue a instancias locales preparadas y limpie, modele y conecte capas crudas hacia conjuntos de datos listos para consumir por Data Analysts en herramientas como Power BI.

---

## 🏗️ Arquitectura del Sistema

El pipeline de ingesta sigue un flujo clásico de *Modern Data Stack* (MDS) implementado tradicionalmente:

1. **Pre-procesamiento (Python)**: Scripts orquestados consolidan reportes crudos provenientes de diversos sensores (`.csv`) en un `dataset` inicial estructurado, asegurando variables de tiempo consistentes y limpias.
2. **Capa Transaccional (SQL Server en Docker)**: Un clúster transaccional levanta una base de datos segura y limpia expuesta en el puerto local `35433`.
3. **Capa Staging (STG)**: Etapa de persistencia inicial. Aquí yacen los registros desnormalizados para aislamiento.
4. **Capa Dimensional (Esquema de Estrella)**: Uso de **Pentaho (Kettle)** para modelar transformaciones paralelas y enriquecer los datos hacia 7 **Dimensiones Estáticas** (Tiempo, Producto, Cliente, Región, Vendor, Source, Metric).
5. **Capa de Hechos (FACTS) & Cubo OLAP**: Dos capas diferenciadas de hechos que responden a lógicas transaccionales distintas:
   - **Histórico (`FACT_ANALYTICS_HISTORY`)**: Contiene toda la telemetría acumulada para tendencias (2024 y anteriores).
   - **Actual / Snapshot (`FACT_ANALYTICS_CURRENT`)**: Exclusiva y optimizada con particiones de ventanas para almacenar únicamente la **última instantánea** reportada de cada infraestructura, proveyendo al Cubo OLAP de capacidades operacionales en "Tiempo Real".

---

## 🔑 Características Destacadas

- **One-Click Deploy**: Interfaz de línea de comandos rica y amigable a través de consola (`Bash` / `PowerShell`). Con un script se verifica la disponibilidad del hipervisor de Dockers, se provisionan las bases y se ejecuta el Pentaho Headless (en background).
- **Procesos ETL Desacoplados**: Lógica implementada fielmente en PDI a base de transformaciones secuenciales (`.ktr`) controladas por un Job Maestro (`Job.kjb`) altamente modular y paralelizable.
- **Seguridad**: Creación y asignación de usuarios limitados vía SQL Scripts garantizando la separación de roles entre DB Owners y cuentas de servicio ETL (Usuario `dw_infracore_usr`).
- **Idempotencia**: El proceso es completamente repetible. Los mecanismos ETL trunco-incrementales y contadores `IDENTITY` aplanan las tablas antes de cualquier nueva carga asegurando un refresco perfecto para Power BI en cada ejecución.

---

## 🚀 Despliegue Rápido (Quickstart)

El proyecto está creado para que *Cualquier persona, en cualquier sistema operativo* pueda probar la robustez del ETL sin configurar contraseñas ni lidiar con librerías externas complejas.

### Pre-requisitos:
*   [Git LFS](https://git.lfs.com -> git lfs install) (Para obtener los datasets originales que son muy pesados).
*   [Docker Desktop](https://www.docker.com/products/docker-desktop/) (o engine compatible).
*   [Python 3.10+](https://www.python.org/downloads/) (Para la regeneración del dataset falso/crudo).
*   [Pentaho Data Integration (PDI)](https://sourceforge.net/projects/pentaho/) - Debe estar extraído en la raíz del proyecto dentro de una carpeta llamada `/data-integration`.

### Ejecución en Windows:
Abre PowerShell en la raíz del proyecto y ejecuta:
```powershell
.\start.ps1
```

### Ejecución en MacOS / Linux:
Abre la terminal en la raíz del proyecto y ejecuta:
```bash
./start.sh
```

> La herramienta instalará dependencias si son necesarias, compilará tu versión del dataset, provisionará un contenedor SQL Server y ejecutará el ETL de Pentaho en modo *Headless* inyectando todas las llaves en las tablas de Hechos.

---

## 📊 Integración con Tableros (PowerBI, Tableau)

Al finalizar el script, tus datos estarán listos en un cubo dimensional.
Conecta cualquier plataforma BI apuntando a las siguientes credenciales:

- **Hostname / IP**: `localhost`
- **Puerto**: `35433`
- **Database**: `DW_InfraCore`
- **User**: `dw_infracore_usr`
- **Contraseña**: Mostrar la proporcionada por los scripts.

Basta con importar las tablas de los esquemas `dim` y `fact` permitiendo que el motor relacional detecte de forma autómatica la topología de estrella gracias a los `FOREIGN KEYS` programados.

---

## 📖 Arquitectura de Metadatos y Diccionario de Datos

**DW InfraCore** utiliza un modelo que separa metodológicamente las fases de extracción y persistencia, garantizando la trazabilidad cruzada (Data Lineage).

### 1. Source-to-Target Mapping (Mapeo de Origen a Destino)

#### Fase 1: Raw -> Staging (STG)
* **Fuente**: Archivos planos consolidados `dataset/unified_os_analytics_history.csv`.
* **Destino**: `stg.UNIFIED_OS_ANALYTICS`
* **Transformación Aplicada**: Inyección bulk cruda para aislamiento y estandarización de tipos de datos.

#### Fase 2: Staging -> Dimensiones (DIM)
| Staging Column(s) | Target Dimension Table | Regla de Transformación |
| :--- | :--- | :--- |
| `ObservationDate` | `dim.DIM_TIME` | Mapeo Distinto + Extrapolación de Fecha (Año, Trimestre, Mes, Día). |
| `ProductName`, `ProductFamily` | `dim.DIM_PRODUCT` | Extracción de atributos únicos (`INSERT / UPDATE`). |
| `ClientName`, `ClientSegment` | `dim.DIM_CLIENT` | Extracción de atributos únicos (`INSERT / UPDATE`). |
| `RegionName` | `dim.DIM_REGION` | Valor único (`INSERT / UPDATE`). |
| `VendorName` | `dim.DIM_VENDOR` | Valor único (`INSERT / UPDATE`). |
| `SourceName` | `dim.DIM_SOURCE` | Valor único (`INSERT / UPDATE`). |
| `MetricName`, `MetricUnit`, `ObservationType`| `dim.DIM_METRIC` | Extracción compuesta única. |

#### Fase 3: Staging -> Hechos (FACT)
Las tablas de hechos se alimentan del STG evaluándolo con consultas `INNER JOIN` masivas contra todas las dimensiones para resolver y asignar memorísticamente las llaves primarias artificiales (*Surrogate Keys*).

### 2. Diccionario de Datos del Esquema de Estrella

**Dimensiones Estructurales:**
* **`dim.DIM_TIME` (Conformada)**: Almacena el detalle cronológico para resolución temporal en visualización (Business Intelligence). Atributos: `CalendarYear`, `CalendarQuarter`, `MonthName`.
* **`dim.DIM_PRODUCT`**: Familia de hardware o Sistema Operativo (`ProductName`, `ProductFamily`).
* **`dim.DIM_CLIENT`**: Entidad macro consumidora y nicho objetivo (`ClientName`, `ClientSegment`).
* **`dim.DIM_METRIC`**: Compendio del catálogo técnico del sensor. `MetricName` (ej. CPU Load), `MetricUnit` (ej. Porcentaje) y `ObservationType`.
* **`dim.DIM_REGION` / `dim.DIM_VENDOR` / `dim.DIM_SOURCE`**: Tablas maestras transversales (Descriptores geográficos, proveedores o fuentes de ingesta).

**Tablas de Hechos (Fact Tables):**
Integran llaves Foráneas centralizadas que conectan las dimensiones, además de almacenar **Métricas Medibles (Measures)** observacionales (`MetricValue`, `RawRecordCount`, `QualityFlag`). 
*   **`fact.FACT_ANALYTICS_HISTORY`**: Repositorio temporal denso reteniendo todo el historial completo para modelado de tendencias.
*   **`fact.FACT_ANALYTICS_CURRENT`**: Partición instantánea de alto rendimiento que sirve exclusivamente como fotografía analítica en "Tiempo Real" (Latest Record Storage) mitigando cardinalidad excesiva en dashboards vitales.

---