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
PY="$(command -v python3 || command -v python)"

exec "$PY" "$here/post-edit.py"
