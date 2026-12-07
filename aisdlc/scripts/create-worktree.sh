#!/usr/bin/env bash
# Creates a git worktree for a task. The script never removes anything.
set -euo pipefail

task="${1:-}"

if [ -z "$task" ]; then
  echo "create-worktree: the task id is missing" >&2
  echo "usage: create-worktree.sh <TASK-ID>" >&2
  exit 2
fi

root="$(git rev-parse --show-toplevel)"
branch="task/$task"

if git rev-parse --verify "$branch" >/dev/null 2>&1; then
  echo "create-worktree: the branch $branch exists" >&2
  exit 1
fi

git worktree add ".worktrees/$task" -b "$branch"
echo "create-worktree: created .worktrees/$task on $branch"
