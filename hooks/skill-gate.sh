#!/usr/bin/env bash
# Blocks the start of a phase when the gate fails.
# The hook reads the tool input as JSON on stdin. It exits with the code 2 when
# the phase may not start.
#
# The harness calls the entry point of this hook with python. The wrapper below
# serves the manual use of the same check from a shell.
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="$(command -v python3 || command -v python)"

exec "$PY" "$here/skill-gate.py"
