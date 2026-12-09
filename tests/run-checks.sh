#!/usr/bin/env bash
# Runs the checks of the repository. The script runs the validators and the
# test suites. The script never writes a file of the repository.
#
# The flag --validators runs the validators only.
#
# The script fixes the root of the project. The validators read the tasks of
# the project of the user. A run from another folder checks the same project.
# The suites build their own project in a temporary folder, so the variable of
# the harness must not point at the repository.
set -uo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
root="$(cd "$here/.." && pwd)"
scripts="$root/aisdlc/scripts"

PY="$(command -v python3 || command -v python)"

cd "$root" || exit 1
export CLAUDE_PROJECT_DIR="$root"

printf 'root: %s\n' "$root"

report() {
  local name="$1"
  local code="$2"
  local output="$3"
  if [ "$code" -ne 0 ]; then
    status=1
    printf 'FAIL %s\n' "$name"
    printf '%s\n' "$output"
  else
    printf 'OK   %s\n' "$name"
  fi
}

status=0

run_check() {
  local name="$1"
  shift
  local output
  output="$("$@" 2>&1)"
  report "$name" "$?" "$output"
}

run_suite() {
  local name="$1"
  shift
  local output
  output="$(unset CLAUDE_PROJECT_DIR; "$@" 2>&1)"
  report "$name" "$?" "$output"
}

for validator in validate-state validate-artifacts validate-traceability validate-phase-graph; do
  run_check "$validator" "$PY" "$scripts/$validator.py"
done

if [ "${1:-}" = "--validators" ]; then
  exit "$status"
fi

for check in split-principles validate-plugin test-router test-phase-gate test-task-cli test-reply test-traceability test-approval test-approval-bypass test-runner test-cleanup test-validators test-components test-sessions; do
  run_suite "$check" "$PY" "$here/$check.py"
done

if [ "$status" -ne 0 ]; then
  echo "run-checks: the checks failed" >&2
fi

exit "$status"
