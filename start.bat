@echo off
REM Dataforge launcher for Windows.
REM
REM Double-click this file, or run it from a terminal. It finds Python 3.11 or
REM newer and hands the flow to the same CLI the other platforms use, so the
REM three launchers cannot drift apart.
REM
REM   start.bat                  menu when there is a console, defaults otherwise
REM   start.bat --no-menu        never show the menu
REM   start.bat --check          report engine, images and demos

setlocal EnableDelayedExpansion
cd /d "%~dp0"

set "PY="
for %%C in (python py) do (
  if not defined PY (
    where %%C >nul 2>&1
    if !ERRORLEVEL! EQU 0 (
      %%C -c "import sys; sys.exit(0 if sys.version_info >= (3,11) else 1)" >nul 2>&1
      if !ERRORLEVEL! EQU 0 set "PY=%%C"
    )
  )
)

if not defined PY (
  echo.
  echo Se necesita Python 3.11 o superior.
  echo Descargalo desde https://www.python.org/downloads/
  echo.
  pause
  exit /b 1
)

REM Un doble clic abre una consola sin entrada interactiva util: se pasa
REM --no-menu para que el proceso no se quede esperando.
set "NO_MENU=--no-menu"
echo %* | find "--no-menu" >nul 2>&1
if !ERRORLEVEL! EQU 0 set "NO_MENU="
echo %* | find "--check" >nul 2>&1
if !ERRORLEVEL! EQU 0 set "NO_MENU=--no-menu"

%PY% -m dataforge.cli %NO_MENU% %*
set "RC=!ERRORLEVEL!"

if !RC! NEQ 0 (
  echo.
  echo El flujo termino con codigo !RC!.
  pause
)
exit /b !RC!
