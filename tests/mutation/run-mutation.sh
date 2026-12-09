#!/usr/bin/env bash
# Runs the mutation testing of the plugin.
#
# The script measures the lines that every check of the repository executes.
# Then it runs the mutants of the core of the plugin. The script fails when
# the score of the mutation sits under the limit.
#
# The variable JOBS sets the number of workers. The default is 4.
# The first argument sets the folder of the work. The default is a new
# temporary folder.
set -uo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
root="$(cd "$here/../.." && pwd)"
PY="$(command -v python3 || command -v python)"

work="${1:-$(mktemp -d)}"
mkdir -p "$work"
echo "mutation: the work sits in $work"

"$PY" "$here/measure_coverage.py" "$root" "$work" "$work/coverage.json" || exit 1
"$PY" "$here/run.py" \
  --root "$work/run" \
  --jobs "${JOBS:-4}" \
  --coverage "$work/coverage.json" \
  --core \
  --journal "$work/journal.jsonl" \
  --out "$work/report.json"
code=$?

if [ "$code" -eq 0 ]; then
  "$PY" "$here/summary.py" "$work/report.json"
fi

exit "$code"
