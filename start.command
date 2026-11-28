#!/bin/sh
# Dataforge launcher for macOS.
#
# Finder opens a .command file in Terminal, so this is the file a macOS user
# double-clicks. It is a thin wrapper on purpose: behaviour lives in start.sh so
# the two launchers cannot drift apart.
#
#   ./start.command              menu when there is a terminal, defaults otherwise
#   ./start.command --no-menu    never show the menu
#   ./start.command --check      report engine, images and demos

set -eu

# Finder starts the script from the home directory, so the working directory has
# to be set before anything relative is resolved.
DIR=$(cd -- "$(dirname -- "$0")" && pwd)
cd "$DIR"

exec /bin/sh "$DIR/start.sh" "$@"
