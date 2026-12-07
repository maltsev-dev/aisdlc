#!/usr/bin/env bash
# Runs before a commit. The hook runs the validators and the diff check.
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
plugin_root="${CLAUDE_PLUGIN_ROOT:-$(dirname "$here")}"
scripts="$plugin_root/scripts"

root="$(git rev-parse --show-toplevel 2>/dev/null || echo ".")"
PY="$(command -v python3 || command -v python)"
status=0

for validator in validate-state validate-artifacts validate-traceability validate-phase-graph; do
  if ! "$PY" "$scripts/$validator.py"; then
    status=1
  fi
done

if ! "$PY" "$scripts/split-principles.py"; then
  status=1
fi

if ! "$PY" "$scripts/test-router.py"; then
  status=1
fi

if ! "$PY" "$scripts/test-phase-gate.py"; then
  status=1
fi

if ! "$PY" "$scripts/test-task-cli.py"; then
  status=1
fi

if ! git -C "$root" diff --check; then
  echo "pre-commit: the diff has whitespace errors" >&2
  status=1
fi

if [ "$status" -ne 0 ]; then
  echo "pre-commit: the checks failed" >&2
fi

exit "$status"
