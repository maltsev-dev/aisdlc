#!/usr/bin/env bash
# Runs before a commit. The script runs the checks of the repository and the
# whitespace check of the diff. The script never writes a file.
set -uo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
root="$(cd "$here/.." && pwd)"

bash "$here/run-checks.sh"
status=$?

if ! git -C "$root" diff --check; then
  echo "pre-commit: the diff has whitespace errors" >&2
  status=1
fi

if [ "$status" -ne 0 ]; then
  echo "pre-commit: the checks failed" >&2
fi

exit "$status"
