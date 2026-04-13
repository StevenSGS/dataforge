USE master;
GO

IF DB_ID('DW_InfraCore') IS NULL
BEGIN
    CREATE DATABASE DW_InfraCore;
END;
GO

USE DW_InfraCore;
GO

-- ============================================================
-- Esquemas
-- ============================================================

IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = 'stg')
    EXEC('CREATE SCHEMA stg');
GO

IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = 'dim')
    EXEC('CREATE SCHEMA dim');
GO

IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = 'fact')
    EXEC('CREATE SCHEMA fact');
GO

-- ============================================================
-- Limpieza de tablas existentes
-- ============================================================

DROP TABLE IF EXISTS fact.FACT_ANALYTICS_CURRENT;
GO
DROP TABLE IF EXISTS fact.FACT_ANALYTICS_HISTORY;
GO
DROP TABLE IF EXISTS dim.DIM_METRIC;
GO
DROP TABLE IF EXISTS dim.DIM_SOURCE;
GO
DROP TABLE IF EXISTS dim.DIM_VENDOR;
GO
DROP TABLE IF EXISTS dim.DIM_REGION;
GO
DROP TABLE IF EXISTS dim.DIM_CLIENT;
GO
DROP TABLE IF EXISTS dim.DIM_PRODUCT;
GO
DROP TABLE IF EXISTS dim.DIM_TIME;
GO
DROP TABLE IF EXISTS stg.UNIFIED_OS_ANALYTICS;
GO

-- ============================================================
-- Staging
-- ============================================================

CREATE TABLE stg.UNIFIED_OS_ANALYTICS (
    StagingId         BIGINT IDENTITY(1,1) PRIMARY KEY,
    ObservationDate   DATE          NOT NULL,
    ProductName       NVARCHAR(100) NOT NULL,
    ProductFamily     NVARCHAR(100) NOT NULL,
    ClientName        NVARCHAR(150) NOT NULL,
    ClientSegment     NVARCHAR(150) NOT NULL,
    RegionName        NVARCHAR(100) NOT NULL,
    VendorName        NVARCHAR(100) NOT NULL,
    SourceName        NVARCHAR(100) NOT NULL,
    MetricName        NVARCHAR(100) NOT NULL,
    MetricUnit        NVARCHAR(30)  NOT NULL,
    MetricValue       DECIMAL(18,4) NOT NULL,
    ObservationType   NVARCHAR(50)  NOT NULL,
    QualityFlag       NVARCHAR(50)  NOT NULL,
    SourceFile        NVARCHAR(255) NULL,
    RawRecordCount    INT           NOT NULL,
    LoadedAt          DATETIME2     NOT NULL
        CONSTRAINT DF_STG_UNIFIED_OS_ANALYTICS_LoadedAt DEFAULT SYSUTCDATETIME()
);
GO

-- ============================================================
-- Dimensiones
-- ============================================================

CREATE TABLE dim.DIM_TIME (
    TimeKey          INT IDENTITY(1,1) PRIMARY KEY,
    ObservationDate  DATE         NOT NULL UNIQUE,
    CalendarYear     INT          NOT NULL,
    CalendarQuarter  TINYINT      NOT NULL,
    CalendarMonth    TINYINT      NOT NULL,
    CalendarDay      TINYINT      NOT NULL,
    MonthName        NVARCHAR(20) NOT NULL,
    CreatedAt        DATETIME2    NOT NULL
        CONSTRAINT DF_DIM_TIME_CreatedAt DEFAULT SYSUTCDATETIME()
);
GO

CREATE TABLE dim.DIM_PRODUCT (
    ProductKey     INT IDENTITY(1,1) PRIMARY KEY,
    ProductName    NVARCHAR(100) NOT NULL,
    ProductFamily  NVARCHAR(100) NOT NULL,
    CreatedAt      DATETIME2     NOT NULL
        CONSTRAINT DF_DIM_PRODUCT_CreatedAt DEFAULT SYSUTCDATETIME(),
    CONSTRAINT UQ_DIM_PRODUCT UNIQUE (ProductName, ProductFamily)
);
GO

CREATE TABLE dim.DIM_CLIENT (
    ClientKey      INT IDENTITY(1,1) PRIMARY KEY,
    ClientName     NVARCHAR(150) NOT NULL,
    ClientSegment  NVARCHAR(150) NOT NULL,
    CreatedAt      DATETIME2     NOT NULL
        CONSTRAINT DF_DIM_CLIENT_CreatedAt DEFAULT SYSUTCDATETIME(),
    CONSTRAINT UQ_DIM_CLIENT UNIQUE (ClientName, ClientSegment)
);
GO

CREATE TABLE dim.DIM_REGION (
    RegionKey   INT IDENTITY(1,1) PRIMARY KEY,
    RegionName  NVARCHAR(100) NOT NULL UNIQUE,
    CreatedAt   DATETIME2     NOT NULL
        CONSTRAINT DF_DIM_REGION_CreatedAt DEFAULT SYSUTCDATETIME()
);
GO

CREATE TABLE dim.DIM_VENDOR (
    VendorKey   INT IDENTITY(1,1) PRIMARY KEY,
    VendorName  NVARCHAR(100) NOT NULL UNIQUE,
    CreatedAt   DATETIME2     NOT NULL
        CONSTRAINT DF_DIM_VENDOR_CreatedAt DEFAULT SYSUTCDATETIME()
);
GO

CREATE TABLE dim.DIM_SOURCE (
    SourceKey   INT IDENTITY(1,1) PRIMARY KEY,
    SourceName  NVARCHAR(100) NOT NULL UNIQUE,
    CreatedAt   DATETIME2     NOT NULL
        CONSTRAINT DF_DIM_SOURCE_CreatedAt DEFAULT SYSUTCDATETIME()
);
GO

CREATE TABLE dim.DIM_METRIC (
    MetricKey        INT IDENTITY(1,1) PRIMARY KEY,
    MetricName       NVARCHAR(100) NOT NULL,
    MetricUnit       NVARCHAR(30)  NOT NULL,
    ObservationType  NVARCHAR(50)  NOT NULL,
    CreatedAt        DATETIME2     NOT NULL
        CONSTRAINT DF_DIM_METRIC_CreatedAt DEFAULT SYSUTCDATETIME(),
    CONSTRAINT UQ_DIM_METRIC UNIQUE (MetricName, MetricUnit, ObservationType)
);
GO

-- ============================================================
-- Hechos
-- ============================================================

CREATE TABLE fact.FACT_ANALYTICS_HISTORY (
    HistoryFactKey  BIGINT IDENTITY(1,1) PRIMARY KEY,
    TimeKey         INT           NOT NULL,
    ProductKey      INT           NOT NULL,
    ClientKey       INT           NOT NULL,
    RegionKey       INT           NOT NULL,
    VendorKey       INT           NOT NULL,
    SourceKey       INT           NOT NULL,
    MetricKey       INT           NOT NULL,
    MetricValue     DECIMAL(18,4) NOT NULL,
    QualityFlag     NVARCHAR(50)  NOT NULL,
    SourceFile      NVARCHAR(255) NULL,
    RawRecordCount  INT           NOT NULL,
    LoadTimestamp   DATETIME2     NOT NULL
        CONSTRAINT DF_FACT_ANALYTICS_HISTORY_LoadTimestamp DEFAULT SYSUTCDATETIME(),

    CONSTRAINT UQ_FACT_ANALYTICS_HISTORY
        UNIQUE (TimeKey, ProductKey, ClientKey, RegionKey, VendorKey, SourceKey, MetricKey),

    CONSTRAINT FK_FACT_HISTORY_TIME    FOREIGN KEY (TimeKey)    REFERENCES dim.DIM_TIME(TimeKey),
    CONSTRAINT FK_FACT_HISTORY_PRODUCT FOREIGN KEY (ProductKey) REFERENCES dim.DIM_PRODUCT(ProductKey),
    CONSTRAINT FK_FACT_HISTORY_CLIENT  FOREIGN KEY (ClientKey)  REFERENCES dim.DIM_CLIENT(ClientKey),
    CONSTRAINT FK_FACT_HISTORY_REGION  FOREIGN KEY (RegionKey)  REFERENCES dim.DIM_REGION(RegionKey),
    CONSTRAINT FK_FACT_HISTORY_VENDOR  FOREIGN KEY (VendorKey)  REFERENCES dim.DIM_VENDOR(VendorKey),
    CONSTRAINT FK_FACT_HISTORY_SOURCE  FOREIGN KEY (SourceKey)  REFERENCES dim.DIM_SOURCE(SourceKey),
    CONSTRAINT FK_FACT_HISTORY_METRIC  FOREIGN KEY (MetricKey)  REFERENCES dim.DIM_METRIC(MetricKey)
);
GO

CREATE TABLE fact.FACT_ANALYTICS_CURRENT (
    CurrentFactKey  BIGINT IDENTITY(1,1) PRIMARY KEY,
    TimeKey         INT           NOT NULL,
    ProductKey      INT           NOT NULL,
    ClientKey       INT           NOT NULL,
    RegionKey       INT           NOT NULL,
    VendorKey       INT           NOT NULL,
    SourceKey       INT           NOT NULL,
    MetricKey       INT           NOT NULL,
    MetricValue     DECIMAL(18,4) NOT NULL,
    QualityFlag     NVARCHAR(50)  NOT NULL,
    SourceFile      NVARCHAR(255) NULL,
    RawRecordCount  INT           NOT NULL,
    UpdatedAt       DATETIME2     NOT NULL
        CONSTRAINT DF_FACT_ANALYTICS_CURRENT_UpdatedAt DEFAULT SYSUTCDATETIME(),

    CONSTRAINT UQ_FACT_ANALYTICS_CURRENT
        UNIQUE (ProductKey, ClientKey, RegionKey, VendorKey, SourceKey, MetricKey),

    CONSTRAINT FK_FACT_CURRENT_TIME    FOREIGN KEY (TimeKey)    REFERENCES dim.DIM_TIME(TimeKey),
    CONSTRAINT FK_FACT_CURRENT_PRODUCT FOREIGN KEY (ProductKey) REFERENCES dim.DIM_PRODUCT(ProductKey),
    CONSTRAINT FK_FACT_CURRENT_CLIENT  FOREIGN KEY (ClientKey)  REFERENCES dim.DIM_CLIENT(ClientKey),
    CONSTRAINT FK_FACT_CURRENT_REGION  FOREIGN KEY (RegionKey)  REFERENCES dim.DIM_REGION(RegionKey),
    CONSTRAINT FK_FACT_CURRENT_VENDOR  FOREIGN KEY (VendorKey)  REFERENCES dim.DIM_VENDOR(VendorKey),
    CONSTRAINT FK_FACT_CURRENT_SOURCE  FOREIGN KEY (SourceKey)  REFERENCES dim.DIM_SOURCE(SourceKey),
    CONSTRAINT FK_FACT_CURRENT_METRIC  FOREIGN KEY (MetricKey)  REFERENCES dim.DIM_METRIC(MetricKey)
);
GO

-- ============================================================
-- Usuario para conexion ETL (Pentaho)
-- ============================================================

USE master;
GO

IF NOT EXISTS (SELECT 1 FROM sys.server_principals WHERE name = 'dw_infracore_usr')
BEGIN
    CREATE LOGIN dw_infracore_usr WITH PASSWORD = 'DWInfraCore2026';
END;
GO

USE DW_InfraCore;
GO

IF NOT EXISTS (SELECT 1 FROM sys.database_principals WHERE name = 'dw_infracore_usr')
BEGIN
    CREATE USER dw_infracore_usr FOR LOGIN dw_infracore_usr;
END;
GO

ALTER ROLE db_owner ADD MEMBER dw_infracore_usr;
GO
