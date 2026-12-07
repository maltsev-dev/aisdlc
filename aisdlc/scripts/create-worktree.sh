#!/usr/bin/env bash
# Creates the git worktree of a task. The script never removes anything.
#
# The script calls the task CLI. The CLI holds the rule. The script holds the
# documented interface of the command.
set -euo pipefail

task="${1:-}"

if [ -z "$task" ]; then
  echo "create-worktree: the task id is missing" >&2
  echo "usage: create-worktree.sh <TASK-ID>" >&2
  exit 2
fi

script_dir="$(cd "$(dirname "$0")" && pwd)"

if command -v python3 >/dev/null 2>&1; then
  python_bin="python3"
elif command -v python >/dev/null 2>&1; then
  python_bin="python"
else
  echo "create-worktree: the command python3 or python is missing" >&2
  exit 2
fi

exec "$python_bin" "$script_dir/task.py" worktree "$task"
