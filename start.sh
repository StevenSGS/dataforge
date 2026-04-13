#!/usr/bin/env bash
set +H

# ============================================================
# DW InfraCore - Setup Automatico (Linux / macOS)
# ============================================================

SA_PASSWORD="DWInfraCore2026"
CONTAINER="dw_infracore_sql"
IMAGE="mcr.microsoft.com/mssql/server:2022-latest"
SQLCMD="/opt/mssql-tools18/bin/sqlcmd"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

GREEN='\033[0;32m'
WHITE='\033[1;37m'
CYAN='\033[0;36m'
GRAY='\033[1;30m'
RED='\033[0;31m'
NC='\033[0m'

DONE=()

# ============================================================
# Funciones de interfaz
# ============================================================

show() {
    clear
    echo ""
    echo -e "    ${CYAN}DW InfraCore${NC}${GRAY} - Setup Automatico${NC}"
    echo -e "    ${GRAY}================================${NC}"
    echo ""
    for msg in "${DONE[@]}"; do
        echo -e "    ${GREEN}[OK] ${msg}${NC}"
    done
    if [ -n "$1" ]; then
        echo -e "    ${WHITE}...  ${1}${NC}"
    fi
    echo ""
}

done_step() {
    DONE+=("$1")
}

fail() {
    echo ""
    echo -e "    ${RED}[!!] $1${NC}"
    echo ""
    read -p "    Presione Enter para salir..."
    exit 1
}

# ============================================================
# Paso 1 - Verificar Docker
# ============================================================

show "Verificando Docker..."
sleep 0.5

if ! command -v docker &>/dev/null; then
    fail "Docker no esta instalado."
fi

if ! docker ps &>/dev/null; then
    fail "Docker no esta en ejecucion. Inicie Docker."
fi

if ! docker compose version &>/dev/null; then
    fail "Docker Compose no esta disponible. Reinstale Docker."
fi

done_step "Docker Verificado"

# ============================================================
# Paso 2 - Verificar Python
# ============================================================

show "Verificando Python..."
sleep 0.5

PYTHON_CMD=""
if command -v python3 &>/dev/null; then
    PYTHON_CMD="python3"
elif command -v python &>/dev/null; then
    PYTHON_CMD="python"
fi

if [ -z "$PYTHON_CMD" ]; then
    fail "Python no esta instalado."
fi

done_step "Python Verificado"

# ============================================================
# Paso 3 - Generar Datasets y ETL de Pentaho
# ============================================================

show "Generando datasets y archivos ETL..."

mkdir -p "$SCRIPT_DIR/dataset/source"
mkdir -p "$SCRIPT_DIR/etl"

if [ -f "$SCRIPT_DIR/scripts/generate_etl.py" ]; then
    $PYTHON_CMD "$SCRIPT_DIR/scripts/generate_etl.py" >/dev/null 2>&1
fi

PY_OUTPUT=$($PYTHON_CMD "$SCRIPT_DIR/scripts/build_dw_datasets.py" 2>&1)
PY_EXIT=$?

if [ $PY_EXIT -ne 0 ]; then
    fail "Error al generar datasets."
fi

FILAS=$(echo "$PY_OUTPUT" | grep -oP "Historico:\s*\K\d+" 2>/dev/null || echo "$PY_OUTPUT" | grep -o "[0-9]*" | head -1)
if [ -n "$FILAS" ]; then
    done_step "Datasets Generados ($FILAS filas)"
else
    done_step "Datasets Generados"
fi

# ============================================================
# Paso 4 - Verificar Imagen SQL Server
# ============================================================

show "Verificando imagen SQL Server..."
sleep 0.5

if [ -z "$(docker images -q $IMAGE 2>/dev/null)" ]; then
    show "Descargando imagen SQL Server (puede tardar varios minutos)..."
    docker pull $IMAGE >/dev/null 2>&1
    if [ $? -ne 0 ]; then
        fail "No se pudo descargar la imagen de SQL Server."
    fi
fi

done_step "Imagen SQL Server Lista"

# ============================================================
# Paso 5 - Iniciar Contenedor
# ============================================================

show "Iniciando contenedor..."

docker compose -f "$SCRIPT_DIR/docker-compose.yml" up -d >/dev/null 2>&1
if [ $? -ne 0 ]; then
    fail "No se pudo iniciar el contenedor."
fi

done_step "Contenedor Activo"

# ============================================================
# Paso 6 - Esperar SQL Server
# ============================================================

show "Esperando a que SQL Server este listo..."

READY=false
for i in $(seq 1 30); do
    docker exec $CONTAINER $SQLCMD -S localhost -U sa -P "$SA_PASSWORD" -C -Q "SELECT 1" -b >/dev/null 2>&1
    if [ $? -eq 0 ]; then
        READY=true
        break
    fi
    sleep 2
done

if [ "$READY" = false ]; then
    fail "SQL Server no respondio a tiempo. Revise el contenedor."
fi

done_step "SQL Server Listo"

# ============================================================
# Paso 7 - Crear Base de Datos
# ============================================================

DB_CHECK=$(docker exec $CONTAINER $SQLCMD -S localhost -U sa -P "$SA_PASSWORD" -C -Q "SET NOCOUNT ON; SELECT name FROM sys.databases WHERE name='DW_InfraCore'" -h -1 -W 2>&1)

if echo "$DB_CHECK" | grep -q "DW_InfraCore"; then
    done_step "Base de Datos Ya Existente"
else
    show "Creando base de datos..."
    docker exec $CONTAINER $SQLCMD -S localhost -U sa -P "$SA_PASSWORD" -C -i /scripts/dw_infracore_v2.sql >/dev/null 2>&1
    if [ $? -ne 0 ]; then
        fail "Error al ejecutar el script SQL."
    fi
    done_step "Base de Datos Creada"
fi

# ============================================================
# Resultado Final
# ============================================================

show

echo -e "    ${CYAN}Conexion para Pentaho:${NC}"
echo -e "    ${GRAY}--------------------------------${NC}"
echo -e "    ${GRAY}  Servidor:  ${NC}${WHITE}localhost${NC}"
echo -e "    ${GRAY}  Puerto:    ${NC}${WHITE}35433${NC}"
echo -e "    ${GRAY}  Base:      ${NC}${WHITE}DW_InfraCore${NC}"
echo -e "    ${GRAY}  Usuario:   ${NC}${WHITE}dw_infracore_usr${NC}"
echo -e "    ${GRAY}  Password:  ${NC}${WHITE}DWInfraCore2026${NC}"
echo -e "    ${GRAY}--------------------------------${NC}"
echo ""

# ============================================================
# Paso 8 - Ejecutar ETL Pentaho
# ============================================================

KITCHEN_SH="./data-integration/kitchen.sh"
if [ -f "$KITCHEN_SH" ]; then
    echo -ne "    ${WHITE}[..] Ejecutando Flujo ETL con Pentaho... ${NC}"
    
    chmod +x ./data-integration/*.sh
    
    ./data-integration/kitchen.sh -file="$PWD/etl/Job.kjb" -level=Basic > pentaho_etl.log 2>&1
    
    if [ $? -eq 0 ]; then
        echo -e "\r    ${GREEN}[OK] Flujo ETL Completado con Exito      ${NC}"
    else
        echo -e "\r    ${RED}[XX] Flujo ETL Fallido en Pentaho        ${NC}"
        echo -e "    ${GRAY}     Revisa el archivo 'pentaho_etl.log' para ver los errores.${NC}"
    fi
else
    echo -e "    ${YELLOW}[i] Pentaho (data-integration) no encontrado. Omitiendo ETL...${NC}"
fi

echo ""
read -p "    Presione Enter para salir..."
