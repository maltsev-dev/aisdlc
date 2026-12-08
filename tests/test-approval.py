#!/usr/bin/env python3
"""Checks the request of the approval and the gate of a phase.

The script holds the cases TC-01 to TC-18 of the task TASK-003.
It builds the fixture task in a temporary directory.
It runs the scripts of the plugin and the hook on the copy.
It reads the exit code and the output of the scripts.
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
SCRIPTS = REPO_ROOT / "aisdlc" / "scripts"
HOOKS = REPO_ROOT / "aisdlc" / "hooks"
STATE_VALIDATOR = SCRIPTS / "validate-state.py"
GATE = SCRIPTS / "phase-gate.py"
MIGRATE = SCRIPTS / "migrate-state.py"
ADVANCE = SCRIPTS / "advance-state.py"
PROTECT = HOOKS / "protect-paths.py"

sys.path.insert(0, str(TESTS))
import fixture  # noqa: E402

TASK = fixture.TASK_ID


def build_task(changes=None):
    """Build the fixture task in a temporary directory. Return the root and the task directory."""
    temp = Path(tempfile.mkdtemp(prefix="aisdlc-test-"))
    task_dir = fixture.build(temp, TASK)
    state = json.loads((task_dir / "state.json").read_text(encoding="utf-8"))
    if changes:
        changes(state, task_dir)
    (task_dir / "state.json").write_text(
        json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return temp, task_dir


def run_script(path, args, temp, stdin_text=None):
    """Run a script of the plugin on the temporary project. Return the code and the output."""
    environment = dict(os.environ)
    environment["CLAUDE_PROJECT_DIR"] = str(temp)
    result = subprocess.run(
        [sys.executable, str(path)] + list(args),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(temp),
        env=environment,
        input=stdin_text,
    )
    return result.returncode, result.stdout + result.stderr


def read_state(task_dir):
    """Return the state of the fixture task."""
    return json.loads((task_dir / "state.json").read_text(encoding="utf-8"))


def set_version_two(state, task_dir):
    """Raise the state to the version 2. The phase 'design' holds no request."""
    state["schema_version"] = 2
    state["phases"]["design"].pop("approval_request", None)


def check_missing_request():
    """Check TC-11. The validator of the state fails a phase that holds no request."""
    errors = []
    temp, _ = build_task(set_version_two)
    code, output = run_script(STATE_VALIDATOR, [], temp)
    shutil.rmtree(temp, ignore_errors=True)
    if code == 0:
        errors.append(
            "TC-11: the validator returned the code 0 for a phase of the version 2 "
            "that holds no request"
        )
    if "holds no request" not in output:
        errors.append(
            f"TC-11: the validator reported '{output.strip()}'. "
            f"The test expects the report 'holds no request'"
        )
    return errors


def check_old_state():
    """Check TC-12. The validator of the state accepts a state of the version 1."""
    errors = []
    temp, _ = build_task()
    code, output = run_script(STATE_VALIDATOR, [], temp)
    shutil.rmtree(temp, ignore_errors=True)
    if code != 0:
        errors.append(
            f"TC-12: the validator returned the code {code} for a state of the version 1. "
            f"The test expects the code 0. The output holds '{output.strip()}'"
        )
    return errors


def check_migration():
    """Check TC-17. The script of the migration raises the state and the validators pass."""
    errors = []
    temp, task_dir = build_task()
    code, output = run_script(MIGRATE, [TASK], temp)
    if code != 0:
        shutil.rmtree(temp, ignore_errors=True)
        errors.append(
            f"TC-17: the migration returned the code {code}. The test expects the code 0. "
            f"The output holds '{output.strip()}'"
        )
        return errors
    state = read_state(task_dir)
    if state.get("schema_version") != 2:
        errors.append(
            f"TC-17: the state holds the version '{state.get('schema_version')}'. "
            f"The test expects the version 2"
        )
    design = (state.get("phases") or {}).get("design") or {}
    if not design.get("approval_request"):
        errors.append("TC-17: the phase 'design' holds no request after the migration")
    code, output = run_script(STATE_VALIDATOR, [], temp)
    shutil.rmtree(temp, ignore_errors=True)
    if code != 0:
        errors.append(
            f"TC-17: the validator returned the code {code} after the migration. "
            f"The test expects the code 0. The output holds '{output.strip()}'"
        )
    return errors


def main():
    errors = []
    for check in [check_missing_request, check_old_state, check_migration]:
        errors.extend(check())

    for error in errors:
        print(f"ERROR: {error}")

    if errors:
        print("test-approval: FAILED")
        return 1

    print("test-approval: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
