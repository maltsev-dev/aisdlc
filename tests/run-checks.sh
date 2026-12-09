#!/usr/bin/env bash
# Runs the checks of the repository. The script runs the validators and the
# test suites. The script never writes a file of the repository.
#
# The script is the single list of the checks. The CI and the hook
# tests/pre-commit.sh call it.
set -uo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
root="$(cd "$here/.." && pwd)"
scripts="$root/aisdlc/scripts"

PY="$(command -v python3 || command -v python)"
status=0

run_check() {
  local name="$1"
  shift
  local output
  output="$("$@" 2>&1)"
  local code=$?
  if [ "$code" -ne 0 ]; then
    status=1
    printf 'FAIL %s\n' "$name"
    printf '%s\n' "$output"
  else
    printf 'OK   %s\n' "$name"
  fi
}

for validator in validate-state validate-artifacts validate-traceability validate-phase-graph; do
  run_check "$validator" "$PY" "$scripts/$validator.py"
done

for check in split-principles validate-plugin test-router test-phase-gate test-task-cli test-reply test-traceability test-approval test-approval-bypass test-runner test-cleanup; do
  run_check "$check" "$PY" "$here/$check.py"
done

if [ "$status" -ne 0 ]; then
  echo "run-checks: the checks failed" >&2
fi

exit "$status"
