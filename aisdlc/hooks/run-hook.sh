#!/bin/sh
# Runs a hook of the plugin. The harness calls this script.
#
# The script finds the interpreter of Python and runs the entry point of the
# hook. The name of the entry point is the first argument. The script reads the
# tool input on stdin and passes it on. The exit code of the entry point is the
# exit code of the script.
#
# The script stays POSIX. The harness runs it with sh on macOS and Linux and
# with Git Bash on Windows.
set -eu

here="$(cd "$(dirname "$0")" && pwd)"
PY="$(command -v python3 || command -v python || true)"

if [ -z "$PY" ]; then
  echo "aisdlc: the plugin needs python3 or python" >&2
  exit 1
fi

if [ "$#" -lt 1 ] || [ -z "${1:-}" ]; then
  echo "aisdlc: the script needs the name of the hook" >&2
  exit 2
fi

if [ ! -f "$here/$1.py" ]; then
  echo "aisdlc: the hook '$1' does not exist" >&2
  exit 2
fi

exec "$PY" "$here/$1.py"
