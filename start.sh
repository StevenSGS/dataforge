#!/bin/sh
# Dataforge launcher for Linux and BSD.
#
# One entry point for every platform: start.sh on Linux and BSD, start.command on
# macOS (Finder opens it in Terminal), start.bat on Windows. All three end up in
# the same Python CLI, so the flow lives in one place instead of three.
#
# A file manager launches this with no terminal attached, so it cannot stop to
# ask. With no TTY it runs the default flow and prints what it did.
#
#   ./start.sh                     menu when there is a terminal, defaults otherwise
#   ./start.sh --demo ecommerce    skip the menu for the named demo
#   ./start.sh --no-menu           never show the menu
#   ./start.sh --check             report engine, images and demos
#   ./start.sh --help              this text

set -eu

SCRIPT_DIR=$(cd -- "$(dirname -- "$0")" && pwd)
cd "$SCRIPT_DIR"

if [ -t 1 ] && [ -n "${TERM:-}" ] && command -v tput >/dev/null 2>&1 &&
   [ "$(tput colors 2>/dev/null || echo 0)" -ge 8 ]; then
  BOLD=$(tput bold 2>/dev/null || printf '')
  DIM=$(tput dim 2>/dev/null || printf '')
  GREEN=$(tput setaf 2 2>/dev/null || printf '')
  RED=$(tput setaf 1 2>/dev/null || printf '')
  CYAN=$(tput setaf 6 2>/dev/null || printf '')
  RESET=$(tput sgr0 2>/dev/null || printf '')
else
  BOLD='' DIM='' GREEN='' RED='' CYAN='' RESET=''
fi

say() {
  printf '%s\n' "$*" >&2
}

info() {
  printf '%s%s%s\n' "$CYAN" "$*" "$RESET" >&2
}

ok() {
  printf '%s%s%s\n' "$GREEN" "$*" "$RESET" >&2
}

fail() {
  printf '%s%s%s\n' "$RED" "$*" "$RESET" >&2
  exit 1
}

python_bin() {
  for candidate in python3 python; do
    if command -v "$candidate" >/dev/null 2>&1; then
      if "$candidate" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)'; then
        printf '%s\n' "$candidate"
        return 0
      fi
    fi
  done
  return 1
}

show_header() {
  printf '\n%sDataforge%s %splataforma local de analisis de datos%s\n\n' \
    "$BOLD" "$RESET" "$DIM" "$RESET" >&2
  printf '  demo    %s\n' 'ecommerce | air-quality | it-infrastructure' >&2
  printf '  motor   %s\n' 'sqlite | postgres | mysql | mssql' >&2
  printf '  salida  %s\n\n' 'csv | html | notebook | dashboard' >&2
}

PY=$(python_bin) || fail "Se necesita Python 3.11 o superior."

case "${1:-}" in
  --help|-h)
    sed -n '2,16p' "$0" | sed 's/^# \{0,1\}//'
    exit 0
    ;;
  --check)
    exec "$PY" -m dataforge.cli --no-menu check
    ;;
esac

show_header

# Con TTY y sin flags, el menu del CLI decide. Sin TTY se pasa --no-menu para que
# el proceso no se quede esperando una respuesta que nadie va a escribir.
if [ -t 0 ]; then
  set -- ${1+"$@"}
else
  set -- ${1+"$@"} --no-menu
fi

exec "$PY" -m dataforge.cli "$@"
