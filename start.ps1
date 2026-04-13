# ============================================================
# DW InfraCore - Setup Automatico (Windows)
# ============================================================

$SA_PASSWORD = "DWInfraCore2026"
$CONTAINER = "dw_infracore_sql"
$IMAGE = "mcr.microsoft.com/mssql/server:2022-latest"
$SQLCMD = "/opt/mssql-tools18/bin/sqlcmd"
$PROJECT_DIR = $PSScriptRoot

$script:done = @()

# ============================================================
# Funciones de interfaz
# ============================================================

function Show {
    param([string]$Working = "")
    Clear-Host
    Write-Host ""
    Write-Host "    DW InfraCore" -ForegroundColor Cyan -NoNewline
    Write-Host " - Setup Automatico" -ForegroundColor DarkGray
    Write-Host "    ================================" -ForegroundColor DarkGray
    Write-Host ""
    foreach ($msg in $script:done) {
        Write-Host "    [OK] $msg" -ForegroundColor Green
    }
    if ($Working) {
        Write-Host "    ...  $Working" -ForegroundColor White
    }
    Write-Host ""
}

function Done { param([string]$Msg) $script:done += $Msg }

function Fail {
    param([string]$Msg)
    Write-Host ""
    Write-Host "    [!!] $Msg" -ForegroundColor Red
    Write-Host ""
    Read-Host "    Presione Enter para salir"
    exit 1
}

# ============================================================
# Paso 1 - Verificar Docker
# ============================================================

Show -Working "Verificando Docker..."
Start-Sleep -Milliseconds 500

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    Fail "Docker no esta instalado. Instale Docker Desktop."
}

$null = docker ps 2>&1
if ($LASTEXITCODE -ne 0) {
    Fail "Docker no esta en ejecucion. Inicie Docker Desktop."
}

$null = docker compose version 2>&1
if ($LASTEXITCODE -ne 0) {
    Fail "Docker Compose no esta disponible. Reinstale Docker Desktop."
}

Done "Docker Verificado"

# ============================================================
# Paso 2 - Verificar Python
# ============================================================

Show -Working "Verificando Python..."
Start-Sleep -Milliseconds 500

$pyCmd = $null
$pyArgs = @()

try {
    $null = & py -3 --version 2>&1
    if ($LASTEXITCODE -eq 0) { $pyCmd = "py"; $pyArgs = @("-3") }
}
catch {}

if (-not $pyCmd) {
    try {
        $null = & python --version 2>&1
        if ($LASTEXITCODE -eq 0) { $pyCmd = "python"; $pyArgs = @() }
    }
    catch {}
}

if (-not $pyCmd) {
    Fail "Python no esta instalado."
}

Done "Python Verificado"

# ============================================================
# Paso 3 - Generar Datasets y ETL de Pentaho
# ============================================================

Show -Working "Generando datasets y archivos ETL..."

New-Item -ItemType Directory -Force -Path ".\dataset\source" | Out-Null
New-Item -ItemType Directory -Force -Path ".\etl" | Out-Null

$pyScriptEtl = Join-Path $PROJECT_DIR "scripts\generate_etl.py"
if (Test-Path $pyScriptEtl) {
    $null = & $pyCmd @pyArgs $pyScriptEtl 2>&1
}

$pyScript = Join-Path $PROJECT_DIR "scripts\build_dw_datasets.py"
$pyOutput = & $pyCmd @pyArgs $pyScript 2>&1 | Out-String

if ($LASTEXITCODE -ne 0) {
    Fail "Error al generar datasets."
}

if ($pyOutput -match "Historico:\s*(\d+)\s*filas") {
    Done "Datasets Generados ($($Matches[1]) filas)"
}
else {
    Done "Datasets Generados"
}

# ============================================================
# Paso 4 - Verificar Imagen SQL Server
# ============================================================

Show -Working "Verificando imagen SQL Server..."
Start-Sleep -Milliseconds 500

$imageId = docker images -q $IMAGE 2>$null
if (-not $imageId) {
    Show -Working "Descargando imagen SQL Server (puede tardar varios minutos)..."
    $null = docker pull $IMAGE 2>&1
    if ($LASTEXITCODE -ne 0) {
        Fail "No se pudo descargar la imagen de SQL Server."
    }
}

Done "Imagen SQL Server Lista"

# ============================================================
# Paso 5 - Iniciar Contenedor
# ============================================================

Show -Working "Iniciando contenedor..."

Push-Location $PROJECT_DIR
$null = docker compose up -d 2>&1
$rc = $LASTEXITCODE
Pop-Location

if ($rc -ne 0) {
    Fail "No se pudo iniciar el contenedor."
}

Done "Contenedor Activo"

# ============================================================
# Paso 6 - Esperar SQL Server
# ============================================================

Show -Working "Esperando a que SQL Server este listo..."

$ready = $false
for ($i = 0; $i -lt 30; $i++) {
    $null = docker exec $CONTAINER $SQLCMD -S localhost -U sa -P $SA_PASSWORD -C -Q "SELECT 1" -b 2>&1
    if ($LASTEXITCODE -eq 0) { $ready = $true; break }
    Start-Sleep -Seconds 2
}

if (-not $ready) {
    Fail "SQL Server no respondio a tiempo. Revise el contenedor."
}

Done "SQL Server Listo"

# ============================================================
# Paso 7 - Crear Base de Datos
# ============================================================

$dbCheck = docker exec $CONTAINER $SQLCMD -S localhost -U sa -P $SA_PASSWORD -C -Q "SET NOCOUNT ON; SELECT name FROM sys.databases WHERE name='DW_InfraCore'" -h -1 -W 2>&1 | Out-String

if ($dbCheck -match "DW_InfraCore") {
    Done "Base de Datos Ya Existente"
}
else {
    Show -Working "Creando base de datos..."
    $null = docker exec $CONTAINER $SQLCMD -S localhost -U sa -P $SA_PASSWORD -C -i /scripts/dw_infracore_v2.sql 2>&1
    if ($LASTEXITCODE -ne 0) {
        Fail "Error al ejecutar el script SQL."
    }
    Done "Base de Datos Creada"
}

# ============================================================
# Resultado Final
# ============================================================

Show

Write-Host "    Conexion para Pentaho:" -ForegroundColor Cyan
Write-Host "    --------------------------------" -ForegroundColor DarkGray
Write-Host "      Servidor:  " -NoNewline -ForegroundColor DarkGray; Write-Host "localhost" -ForegroundColor White
Write-Host "      Puerto:    " -NoNewline -ForegroundColor DarkGray; Write-Host "35433" -ForegroundColor White
Write-Host "      Base:      " -NoNewline -ForegroundColor DarkGray; Write-Host "DW_InfraCore" -ForegroundColor White
Write-Host "      Usuario:   " -NoNewline -ForegroundColor DarkGray; Write-Host "dw_infracore_usr" -ForegroundColor White
Write-Host "      Password:  " -NoNewline -ForegroundColor DarkGray; Write-Host "DWInfraCore2026" -ForegroundColor White
Write-Host "    --------------------------------" -ForegroundColor DarkGray
Write-Host ""

# ============================================================
# Paso 8 - Ejecutar ETL Pentaho
# ============================================================

$KITCHEN_BAT = ".\data-integration\Kitchen.bat"
if (Test-Path $KITCHEN_BAT) {
    Write-Host "    [..] Ejecutando Flujo ETL con Pentaho... " -NoNewline -ForegroundColor White
    
    $JobPath = (Resolve-Path ".\etl\Job.kjb").Path
    $KitchenPath = (Resolve-Path $KITCHEN_BAT).Path
    
    $process = Start-Process -FilePath $KitchenPath -ArgumentList "/file:`"$JobPath`"", "/level:Basic" -Wait -PassThru -WindowStyle Hidden
    
    if ($process.ExitCode -eq 0) {
        Write-Host "`r    [OK] Flujo ETL Completado con Exito      " -ForegroundColor Green
    } else {
        Write-Host "`r    [XX] Flujo ETL Fallido en Pentaho        " -ForegroundColor Red
        Write-Host "         Abre 'data-integration\Spoon.bat' para ver los logs visualmente." -ForegroundColor DarkGray
    }
} else {
    Write-Host "    [i] Pentaho (data-integration) no encontrado. Omitiendo ETL..." -ForegroundColor Yellow
}

Write-Host ""
Read-Host "    Presione Enter para salir"

