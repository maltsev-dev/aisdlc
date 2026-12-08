#!/usr/bin/env bash
# Runs before a commit. The script runs the validators and the tests of the
# repository. It never writes a file.
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
root="$(cd "$here/.." && pwd)"
scripts="$root/aisdlc/scripts"
checks="$here"

PY="$(command -v python3 || command -v python)"
status=0

for validator in validate-state validate-artifacts validate-traceability validate-phase-graph; do
  if ! "$PY" "$scripts/$validator.py"; then
    status=1
  fi
done

for check in split-principles validate-plugin test-router test-phase-gate test-task-cli test-reply test-traceability test-approval test-approval-bypass test-runner test-cleanup; do
  if ! "$PY" "$checks/$check.py"; then
    status=1
  fi
done

if ! git -C "$root" diff --check; then
  echo "pre-commit: the diff has whitespace errors" >&2
  status=1
fi

if [ "$status" -ne 0 ]; then
  echo "pre-commit: the checks failed" >&2
fi

exit "$status"
