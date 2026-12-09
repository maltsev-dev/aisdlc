#!/usr/bin/env bash
# The status line of the Claude Code terminal.
# The script reads the session JSON on stdin. It prints three rows.
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"

if [ -z "${CLAUDE_PROJECT_DIR:-}" ]; then
  CLAUDE_PROJECT_DIR="$(git rev-parse --show-toplevel 2>/dev/null || echo ".")"
  export CLAUDE_PROJECT_DIR
fi

PY=""
for candidate in python3 python; do
  if command -v "$candidate" >/dev/null 2>&1 && "$candidate" -c "import sys" >/dev/null 2>&1; then
    PY="$candidate"
    break
  fi
done

if [ -z "$PY" ]; then
  echo "statusline: the script needs python3 or python" >&2
  exit 1
fi

exec "$PY" "$here/statusline.py"
