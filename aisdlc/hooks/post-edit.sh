#!/usr/bin/env bash
# Runs after an edit. The hook runs the quick checks. It never blocks.
#
# The script reads the tool input as JSON on stdin. The path of the file sits
# in .tool_input.file_path.
#
# The harness calls the entry point of this hook with python. The wrapper below
# serves the manual use of the same check from a shell.
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY=""
for candidate in python3 python; do
  if command -v "$candidate" >/dev/null 2>&1 && "$candidate" -c "import sys" >/dev/null 2>&1; then
    PY="$candidate"
    break
  fi
done

if [ -z "$PY" ]; then
  echo "post-edit: the script needs python3 or python" >&2
  exit 1
fi

exec "$PY" "$here/post-edit.py"
