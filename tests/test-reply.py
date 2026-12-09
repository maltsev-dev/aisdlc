#!/usr/bin/env python3
"""Checks the handover and the footer of the reply.

The script copies the project to a temporary directory.
It builds the fixture task there.
It closes a phase and reads the footer of the task.
It fires the trigger of a phase and reads the footer again.
It never touches the repository.
It uses the standard library only.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

TESTS = Path(__file__).resolve().parent
REPO_ROOT = TESTS.parent
PLUGIN_ROOT = REPO_ROOT / "aisdlc"
SCRIPTS = PLUGIN_ROOT / "scripts"
HOOKS = PLUGIN_ROOT / "hooks"

import runner  # noqa: E402

CASES = 6

TEMP = Path(tempfile.mkdtemp(prefix="aisdlc-test-"))
SKIP_NAMES = {".git", ".worktrees", "__pycache__"}
SKIP_PATHS = {".claude/aisdlc", ".claude/aisdlc-dev-mode", "docs/tasks", "aisdlc/docs/tasks"}


def ignore_entry(path, names):
    """Return the names that the copy leaves out."""
    ignored = set()
    for name in names:
        relative = os.path.relpath(os.path.join(path, name), REPO_ROOT).replace("\\", "/")
        if name in SKIP_NAMES or relative in SKIP_PATHS:
            ignored.add(name)
    return ignored


shutil.copytree(REPO_ROOT, TEMP, dirs_exist_ok=True, ignore=ignore_entry)
os.environ["CLAUDE_PROJECT_DIR"] = str(TEMP)

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, str(TESTS))
sys.path.insert(0, str(SCRIPTS))
import aisdlc  # noqa: E402
import fixture  # noqa: E402

TASK = fixture.TASK_ID


def run_script(name, arguments):
    """Run a script of the plugin. Return the exit code, the stdout, and the stderr."""
    result = subprocess.run(
        [sys.executable, str(SCRIPTS / name)] + arguments,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(TEMP),
        env=dict(os.environ),
    )
    return result.returncode, result.stdout, result.stderr


def run_trigger(skill, arguments):
    """Fire the trigger of a phase through the hook. Return the exit code."""
    payload = json.dumps({"tool_input": {"skill": skill, "args": arguments}})
    result = subprocess.run(
        [sys.executable, str(HOOKS / "skill-gate.py")],
        input=payload,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(TEMP),
        env=dict(os.environ),
    )
    return result.returncode


def state_of():
    """Return the state of the fixture task."""
    return aisdlc.load_state(aisdlc.TASKS_DIR / TASK)


def footer():
    """Return the two lines of the footer of the fixture task."""
    code, out, err = run_script("reply.py", [TASK])
    if code != 0:
        return []
    return [line for line in out.splitlines() if line.strip()]


def check_handover():
    """Check TC-01. The handover arms the next phase as queued."""
    errors = []
    code, out, err = run_script(
        "advance-state.py",
        [TASK, "implement", "completed", "--actor", "test", "--notes", "the steps pass", "--arm-next"],
    )
    if code != 0:
        return [f"TC-01: the script advance-state failed ({err.strip()})"]

    state = state_of()
    if state["phases"]["verify"]["status"] != "queued":
        errors.append(
            f"TC-01: the phase 'verify' holds the status '{state['phases']['verify']['status']}'. "
            "The test expects 'queued'"
        )
    if state["current_phase"] != "verify":
        errors.append(f"TC-01: the current phase is '{state['current_phase']}'. The test expects 'verify'")
    if state["phases"]["implement"]["status"] != "completed":
        errors.append(
            f"TC-01: the phase 'implement' holds the status '{state['phases']['implement']['status']}'. "
            "The test expects 'completed'"
        )
    return errors


def check_footer_of_armed_phase():
    """Check TC-02. The footer of an armed phase names its trigger."""
    errors = []
    lines = footer()
    expected = ["Phase: verify — queued", "Next: /aisdlc:verify TASK-001"]
    if lines != expected:
        errors.append(f"TC-02: the footer holds {lines}. The test expects {expected}")
    return errors


def check_trigger():
    """Check TC-03. The trigger of a phase marks the phase as running."""
    errors = []
    code = run_trigger("aisdlc:verify", TASK)
    if code != 0:
        return [f"TC-03: the hook returned the exit code {code}. The test expects the code 0"]

    state = state_of()
    if state["phases"]["verify"]["status"] != "in_progress":
        errors.append(
            f"TC-03: the phase 'verify' holds the status '{state['phases']['verify']['status']}'. "
            "The test expects 'in_progress'"
        )
    return errors


def check_footer_of_running_phase():
    """Check TC-04. The footer of a running phase names the phase after it."""
    errors = []
    lines = footer()
    expected = ["Phase: verify — in_progress", "Next: none"]
    if lines != expected:
        errors.append(f"TC-04: the footer holds {lines}. The test expects {expected}")

    state = state_of()
    state["current_phase"] = "design"
    state["phases"]["design"]["status"] = "in_progress"
    (aisdlc.TASKS_DIR / TASK / "state.json").write_text(
        json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    lines = footer()
    expected = ["Phase: design — in_progress", "Next: /aisdlc:qa-plan TASK-001"]
    if lines != expected:
        errors.append(f"TC-04: the footer holds {lines}. The test expects {expected}")
    return errors


def check_footer_of_new_task():
    """Check TC-05. The footer of a new task names the phase 'route' and the request."""
    errors = []
    title = "A new task of the footer"
    code, out, err = run_script("task.py", ["new", title])
    if code != 0:
        return [f"TC-05: the script task.py failed ({err.strip()})"]

    task_id = ""
    for line in out.splitlines():
        if line.startswith("task: ") and line.endswith(" created"):
            task_id = line.split()[1]
    if not task_id:
        return [f"TC-05: the script task.py printed no task id. The output: {out.strip()}"]

    code, out, err = run_script("reply.py", [task_id])
    if code != 0:
        return [f"TC-05: the script reply.py failed ({err.strip()})"]

    lines = [line for line in out.splitlines() if line.strip()]
    expected = ["Phase: route — queued", f"Next: /aisdlc:route {task_id} {title}"]
    if lines != expected:
        errors.append(f"TC-05: the footer holds {lines}. The test expects {expected}")
    return errors


def check_footer_after_research():
    """Check TC-06. The footer names the next phase of the routing after the research."""
    errors = []
    path = aisdlc.TASKS_DIR / TASK / "state.json"
    state = json.loads(path.read_text(encoding="utf-8"))
    state["routing"]["phases"] = [
        "enrich",
        "research",
        "qa-plan",
        "plan",
        "implement",
        "verify",
    ]
    state["routing"]["skipped_phases"] = ["design"]
    for name in aisdlc.PHASES:
        state["phases"][name]["status"] = "pending"
        state["phases"][name]["approved_by"] = None
    for name in ["route", "enrich"]:
        state["phases"][name]["status"] = "approved"
    state["current_phase"] = "enrich"
    path.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    code, out, err = run_script(
        "advance-state.py",
        [TASK, "research", "completed", "--actor", "test", "--arm-next"],
    )
    if code != 0:
        return [f"TC-06: the script advance-state failed ({err.strip()})"]

    lines = footer()
    expected = ["Phase: qa-plan — queued", "Next: /aisdlc:qa-plan TASK-001"]
    if lines != expected:
        errors.append(f"TC-06: the footer holds {lines}. The test expects {expected}")
    return errors


def main():
    fixture.build(TEMP, TASK)

    code = runner.run(
        "test-reply",
        [
            check_handover,
            check_footer_of_armed_phase,
            check_trigger,
            check_footer_of_running_phase,
            check_footer_of_new_task,
            check_footer_after_research,
        ],
        CASES,
    )
    shutil.rmtree(TEMP, ignore_errors=True)
    return code


if __name__ == "__main__":
    sys.exit(main())
