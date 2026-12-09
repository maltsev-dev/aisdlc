#!/usr/bin/env bash
# The gate of the workflow. The script has three modes.
#
#   phase-gate.sh check <TASK-ID> <phase>   the transition check. Exit 1 blocks it.
#   phase-gate.sh protect                   the guard of the protected paths. Exit 2 blocks the edit.
#   phase-gate.sh report                    the status of every task. Always exits 0.
#
# The mode protect reads the tool input as JSON on stdin. The path of the file
# sits in .tool_input.file_path.
#
# The harness calls the entry points of the hooks in this folder with python.
# The wrappers below serve the manual use of the same checks from a shell.
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
plugin_root="${CLAUDE_PLUGIN_ROOT:-$(dirname "$here")}"
scripts="$plugin_root/scripts"
PY=""
for candidate in python3 python; do
  if command -v "$candidate" >/dev/null 2>&1 && "$candidate" -c "import sys" >/dev/null 2>&1; then
    PY="$candidate"
    break
  fi
done

if [ -z "$PY" ]; then
  echo "phase-gate: the script needs python3 or python" >&2
  exit 1
fi

command="${1:-report}"
shift || true

case "$command" in
  check)
    exec "$PY" "$scripts/phase-gate.py" check "$@"
    ;;
  protect)
    exec "$PY" "$here/protect-paths.py"
    ;;
  report)
    exec "$PY" "$scripts/phase-gate.py" report
    ;;
  *)
    echo "phase-gate: the command '$command' is unknown" >&2
    exit 2
    ;;
esac
