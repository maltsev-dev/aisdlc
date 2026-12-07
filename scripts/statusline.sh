#!/usr/bin/env bash
# The status line of the Claude Code terminal.
# The script reads the session JSON on stdin. It prints three rows.
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"

if [ -z "${CLAUDE_PROJECT_DIR:-}" ]; then
  CLAUDE_PROJECT_DIR="$(git rev-parse --show-toplevel 2>/dev/null || echo ".")"
  export CLAUDE_PROJECT_DIR
fi

PY="$(command -v python3 || command -v python)"

exec "$PY" "$here/statusline.py"
