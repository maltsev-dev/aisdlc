#!/usr/bin/env python3
"""Prints the footer of a reply.

The footer holds two lines. The first line names the phase of the task and the
status of that phase. The second line names the command that runs next.

The script reads the state of the task. The agent copies the output. The agent
never writes the footer by hand.

Usage:
    python ${CLAUDE_PLUGIN_ROOT}/scripts/reply.py <TASK-ID>
"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aisdlc  # noqa: E402
import task as task_flow  # noqa: E402

TASK_ID_PATTERN = re.compile(r"^TASK-\d+$")

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def footer(state, task_dir):
    """Return the two lines of the footer."""
    current = state.get("current_phase", "")
    status = task_flow.phase_status(state, current)
    command = task_flow.next_command(state, task_dir)
    lines = [f"Phase: {current} — {status}"]
    lines.append(f"Next: {command}" if command else "Next: none")
    return lines


def main():
    if len(sys.argv) < 2:
        print("reply: the task id is missing", file=sys.stderr)
        return 2

    task_id = sys.argv[1]
    if not TASK_ID_PATTERN.match(str(task_id)):
        print(
            f"reply: the task id '{task_id}' is invalid. "
            f"The rule: the id of a task holds the form 'TASK-001'",
            file=sys.stderr,
        )
        return 2

    task_dir = aisdlc.TASKS_DIR / task_id
    state = aisdlc.load_state(task_dir)
    if state is None:
        print(f"reply: the task '{task_id}' has no valid state.json", file=sys.stderr)
        return 2

    for line in footer(state, task_dir):
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
