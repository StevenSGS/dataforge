#!/bin/sh
# Squash the repository history into a single commit.
#
# The original history carries 449 MB of vendored Pentaho and 175 MB of CSV
# blobs that no longer exist in the tree. Removing the files does not shrink
# .git: the objects stay reachable from the old commits. Rewriting is the only
# way down, and it is destructive, so it lives in its own script that has to be
# run on purpose.
#
#   scripts/compact_history.sh            dry run, reports what would happen
#   scripts/compact_history.sh --apply    rewrite .git and force-push
#
# The remote must be reachable for the final push, and everyone with a clone has
# to clone again afterwards.

set -eu

APPLY=0
[ "${1:-}" = "--apply" ] && APPLY=1

REPO=$(cd -- "$(dirname -- "$0")/.." && pwd)
cd "$REPO"

BEFORE=$(du -sh .git | cut -f1)
BRANCH=$(git branch --show-current)

printf 'repositorio  %s\n' "$REPO"
printf 'rama         %s\n' "$BRANCH"
printf '.git ahora   %s\n' "$BEFORE"
printf 'commits      %s\n' "$(git rev-list --count HEAD)"

if [ "$APPLY" -eq 0 ]; then
  printf '\nSin cambios. Con --apply se reescribe la historia y se fuerza el push.\n'
  exit 0
fi

BACKUP="$REPO/.git-backup-$(date +%Y%m%d%H%M%S)"
printf '\nrespaldo     %s\n' "$BACKUP"
mv .git "$BACKUP"

git init -q -b "$BRANCH"
git add -A
git -c user.name="$(git -C "$BACKUP" log -1 --format=%an)" \
    -c user.email="$(git -C "$BACKUP" log -1 --format=%ae)" \
    commit -q -m "dataforge: plataforma local de analisis de datos configurable"

if git -C "$BACKUP" remote get-url origin >/dev/null 2>&1; then
  git remote add origin "$(git -C "$BACKUP" remote get-url origin)"
  git push --force-with-lease origin "$BRANCH"
fi

printf '.git ahora   %s\n' "$(du -sh .git | cut -f1)"
printf 'El respaldo queda en %s; borrarlo cuando el push este confirmado.\n' "$BACKUP"
