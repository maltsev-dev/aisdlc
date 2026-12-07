#!/usr/bin/env python3
"""Blocks the start of a phase when the gate fails.

The script reads the tool input as JSON on stdin. It exits with the code 2 when
the phase may not start. The hook reports the blockers on stderr.

The script marks the phase as running when the gate passes. The phase waits for
its trigger with the status 'queued'. The trigger fires the phase, so the status
becomes 'in_progress'.

The script reads the task id from the arguments of the skill. It falls back to
the task of the session when the arguments hold no task id.
"""

import json
import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import aisdlc  # noqa: E402
import session as session_store  # noqa: E402

SKILL_PHASE = {
    "aisdlc:route": "route",
    "aisdlc:enrich": "enrich",
    "aisdlc:research": "research",
    "aisdlc:design": "design",
    "aisdlc:qa-plan": "qa-plan",
    "aisdlc:plan": "plan",
    "aisdlc:implement": "implement",
    "aisdlc:verify": "verify",
}


def resolve_task_id(args):
    """Return the task id of the phase. Return an empty string when no task exists.

    The order is the arguments of the skill and the binding of the session.
    """
    for arg in args:
        if arg and (aisdlc.TASKS_DIR / arg).is_dir():
            return arg
    return session_store.resolve_task()


def start_phase(task_id, phase):
    """Mark the phase as running when the phase waits for its trigger.

    The function returns True when the status of the phase changed.
    """
    task_dir = aisdlc.TASKS_DIR / task_id
    state = aisdlc.load_state(task_dir)
    if state is None:
        return False
    status = (state.get("phases") or {}).get(phase, {}).get("status", "")
    if status != "queued":
        return False

    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPTS / "advance-state.py"),
            task_id,
            phase,
            "in_progress",
            "--actor",
            "user",
            "--notes",
            "The trigger of the phase fired.",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return result.returncode == 0


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0

    tool_input = data.get("tool_input", {}) or {}
    skill = tool_input.get("skill") or tool_input.get("command") or ""
    phase = SKILL_PHASE.get(skill)
    if not phase:
        return 0

    args = str(tool_input.get("args") or tool_input.get("arguments") or "").split()
    task_id = resolve_task_id(args)
    if not task_id:
        return 0

    result = subprocess.run(
        [sys.executable, str(SCRIPTS / "phase-gate.py"), "check", task_id, phase],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if result.returncode == 0:
        start_phase(task_id, phase)
        return 0

    print(f"phase-gate: the task '{task_id}' may not enter the phase '{phase}'", file=sys.stderr)
    for line in (result.stderr or "").splitlines():
        if line.startswith("BLOCKED:"):
            print(line, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
