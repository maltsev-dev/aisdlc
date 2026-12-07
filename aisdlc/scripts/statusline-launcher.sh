#!/bin/sh
# Runs the status line of the AISDLC plugin.
#
# The script finds the plugin on the machine and runs its status line. The
# path of the plugin holds the version, so the script looks for it at every
# start. The script reads the session JSON on stdin and passes it on.
#
# The script lives in the project at .claude/aisdlc/statusline.sh. It derives
# the root of the project from its own path. The harness sets no variable for
# the status line, so the script sets it here.
#
# The script stays POSIX. The harness runs it with sh on macOS and Linux and
# with Git Bash on Windows.
set -eu

here="$(cd "$(dirname "$0")" && pwd)"
project="$(cd "$here/../.." && pwd)"
if [ -z "${CLAUDE_PROJECT_DIR:-}" ]; then
  CLAUDE_PROJECT_DIR="$project"
  export CLAUDE_PROJECT_DIR
fi

found=""
for candidate in \
  "$HOME"/.claude/plugins/cache/*/*/*/scripts/statusline.py \
  "$HOME"/.claude/plugins/cache/*/*/scripts/statusline.py \
  "$HOME"/.claude/plugins/marketplaces/*/*/scripts/statusline.py
do
  if [ -f "$candidate" ]; then
    found="$candidate"
  fi
done

entry="${CLAUDE_PLUGIN_ROOT:-}/scripts/statusline.py"
if [ ! -f "$entry" ]; then
  entry="$found"
fi

if [ -z "$entry" ] || [ ! -f "$entry" ]; then
  exit 0
fi

PY="$(command -v python3 || command -v python || true)"
if [ -z "$PY" ]; then
  exit 0
fi

exec "$PY" "$entry"
