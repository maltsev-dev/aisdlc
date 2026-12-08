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
sys.path.insert(0, str(SCRIPTS))
import aisdlc  # noqa: E402
import fixture  # noqa: E402

TASK = fixture.TASK_ID

APPROVAL_COMMAND = "python aisdlc/scripts/advance-state.py {task} design approved --approved-by demo-user"
PLAIN_COMMAND = "python aisdlc/scripts/advance-state.py {task} design completed --actor agent"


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


def set_design_running(state):
    """Put the task at the phase 'design'. The phase runs."""
    state["current_phase"] = "design"
    state["phases"]["design"]["status"] = "in_progress"
    state["phases"]["design"]["approved_by"] = None


def set_version_two_running(state, task_dir):
    """Raise the state to the version 2. The phase 'design' runs and holds no request."""
    set_version_two(state, task_dir)
    set_design_running(state)


def set_wrong_hash(state, task_dir):
    """Raise the state to the version 2. The request of the design holds a wrong hash."""
    set_version_two_running(state, task_dir)
    state["phases"]["design"]["approval_request"] = {
        "requested_at": "2026-01-01T00:00:00Z",
        "artifact_hash": "0000000000000000",
        "permission_mode": "default",
        "script": "advance-state.py",
    }


def set_mode_without_user(state, task_dir):
    """Raise the state to the version 2. The request of the design names a mode without a user."""
    set_version_two_running(state, task_dir)
    state["phases"]["design"]["approval_request"] = {
        "requested_at": "2026-01-01T00:00:00Z",
        "artifact_hash": aisdlc.content_hash(task_dir / "03-design.md"),
        "permission_mode": "bypassPermissions",
        "script": "advance-state.py",
    }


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


def run_hook(temp, command, mode="default", tool="Bash"):
    """Run the hook with the command on stdin. Return the code and the output."""
    payload = {
        "tool_name": tool,
        "tool_input": {"command": command},
        "permission_mode": mode,
        "session_id": "test-session",
    }
    environment = dict(os.environ)
    environment["CLAUDE_PROJECT_DIR"] = str(temp)
    result = subprocess.run(
        [sys.executable, str(PROTECT)],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(temp),
        env=environment,
    )
    return result.returncode, result.stdout + result.stderr


def decision_of(output):
    """Return the decision of the hook. Return an empty dict when it holds none."""
    for line in output.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            data = json.loads(line)
        except json.JSONDecodeError:
            continue
        return data.get("hookSpecificOutput") or {}
    return {}


def check_ask():
    """Check TC-24. The hook asks the user before a command that writes an approval."""
    errors = []
    temp, _ = build_task()
    code, output = run_hook(temp, APPROVAL_COMMAND.format(task=TASK))
    shutil.rmtree(temp, ignore_errors=True)
    decision = decision_of(output)
    if decision.get("permissionDecision") != "ask":
        errors.append(
            f"TC-24: the hook returned the decision '{decision.get('permissionDecision')}'. "
            f"The test expects the decision 'ask'"
        )
    reason = decision.get("permissionDecisionReason", "")
    if "design" not in reason:
        errors.append(
            f"TC-24: the reason of the hook is '{reason}'. The test expects the name of the phase"
        )
    return errors


def check_no_decision():
    """Check TC-25. The hook returns no decision for a command that writes no approval."""
    errors = []
    temp, _ = build_task()
    code, output = run_hook(temp, PLAIN_COMMAND.format(task=TASK))
    shutil.rmtree(temp, ignore_errors=True)
    decision = decision_of(output)
    if decision:
        errors.append(
            f"TC-25: the hook returned the decision '{decision}'. The test expects no decision"
        )
    return errors


def check_deny():
    """Check TC-26. The hook denies the approval when the mode leaves no user."""
    errors = []
    temp, task_dir = build_task()
    code, output = run_hook(temp, APPROVAL_COMMAND.format(task=TASK), mode="bypassPermissions")
    state = read_state(task_dir)
    shutil.rmtree(temp, ignore_errors=True)
    decision = decision_of(output)
    if decision.get("permissionDecision") != "deny":
        errors.append(
            f"TC-26: the hook returned the decision '{decision.get('permissionDecision')}'. "
            f"The test expects the decision 'deny'"
        )
    request = ((state.get("phases") or {}).get("design") or {}).get("approval_request")
    if request:
        errors.append(
            "TC-26: the hook wrote the request in the mode 'bypassPermissions'. The test expects no request"
        )
    return errors


def check_request():
    """Check TC-27. The state holds the request of the approval."""
    errors = []
    temp, task_dir = build_task()
    code, output = run_hook(temp, APPROVAL_COMMAND.format(task=TASK))
    state = read_state(task_dir)
    shutil.rmtree(temp, ignore_errors=True)
    request = ((state.get("phases") or {}).get("design") or {}).get("approval_request")
    if not request:
        errors.append("TC-27: the state holds no request of the approval. The test expects the request")
        return errors
    for key in ["requested_at", "artifact_hash", "permission_mode", "script"]:
        if not request.get(key):
            errors.append(f"TC-27: the request holds no '{key}'. The test expects the key '{key}'")
    return errors


def check_hash():
    """Check TC-28. The request holds the hash of the artifact."""
    errors = []
    temp, task_dir = build_task()
    code, output = run_hook(temp, APPROVAL_COMMAND.format(task=TASK))
    state = read_state(task_dir)
    expected = aisdlc.content_hash(task_dir / "03-design.md")
    shutil.rmtree(temp, ignore_errors=True)
    request = ((state.get("phases") or {}).get("design") or {}).get("approval_request") or {}
    if request.get("artifact_hash") != expected:
        errors.append(
            f"TC-28: the request holds the hash '{request.get('artifact_hash')}'. "
            f"The test expects the hash '{expected}' of the artifact"
        )
    return errors


def check_refuse_without_request():
    """Check TC-31. The script refuses the approval when the state holds no request."""
    errors = []
    temp, _ = build_task(set_version_two_running)
    code, output = run_script(
        ADVANCE, [TASK, "design", "approved", "--approved-by", "demo-user"], temp
    )
    shutil.rmtree(temp, ignore_errors=True)
    if code != 1:
        errors.append(
            f"TC-31: the script returned the code {code}. The test expects the code 1. "
            f"The output holds '{output.strip()}'"
        )
    if "holds no request" not in output:
        errors.append(
            f"TC-31: the script reported '{output.strip()}'. "
            f"The test expects the report 'holds no request'"
        )
    return errors


def check_refuse_wrong_hash():
    """Check TC-32. The script refuses the approval when the hash of the request differs."""
    errors = []
    temp, _ = build_task(set_wrong_hash)
    code, output = run_script(
        ADVANCE, [TASK, "design", "approved", "--approved-by", "demo-user"], temp
    )
    shutil.rmtree(temp, ignore_errors=True)
    if code != 1:
        errors.append(
            f"TC-32: the script returned the code {code}. The test expects the code 1. "
            f"The output holds '{output.strip()}'"
        )
    if "differs from the hash" not in output:
        errors.append(
            f"TC-32: the script reported '{output.strip()}'. "
            f"The test expects the report 'differs from the hash'"
        )
    return errors


def check_refuse_mode():
    """Check TC-33. The script refuses the approval when the mode of the request leaves no user."""
    errors = []
    temp, _ = build_task(set_mode_without_user)
    code, output = run_script(
        ADVANCE, [TASK, "design", "approved", "--approved-by", "demo-user"], temp
    )
    shutil.rmtree(temp, ignore_errors=True)
    if code != 1:
        errors.append(
            f"TC-33: the script returned the code {code}. The test expects the code 1. "
            f"The output holds '{output.strip()}'"
        )
    if "leaves no user" not in output:
        errors.append(
            f"TC-33: the script reported '{output.strip()}'. "
            f"The test expects the report 'leaves no user'"
        )
    return errors


def check_accept_request():
    """Check TC-34. The script accepts the approval when the request matches the artifact."""
    errors = []
    temp, task_dir = build_task(set_version_two_running)
    run_hook(temp, APPROVAL_COMMAND.format(task=TASK))
    code, output = run_script(
        ADVANCE, [TASK, "design", "approved", "--approved-by", "demo-user"], temp
    )
    state = read_state(task_dir)
    shutil.rmtree(temp, ignore_errors=True)
    if code != 0:
        errors.append(
            f"TC-34: the script returned the code {code}. The test expects the code 0. "
            f"The output holds '{output.strip()}'"
        )
    phase = (state.get("phases") or {}).get("design") or {}
    if not phase.get("content_hash"):
        errors.append(
            "TC-34: the state holds no content_hash of the artifact. The test expects the hash"
        )
    return errors


def check_checks():
    """Check TC-36. The new suite runs in the pre-commit script and in the pipeline."""
    errors = []
    pre_commit = (REPO_ROOT / "tests" / "pre-commit.sh").read_text(encoding="utf-8")
    if "test-approval" not in pre_commit:
        errors.append(
            "TC-36: the script of the pre-commit does not run the new suite. "
            "The test expects the name of the suite"
        )
    pipeline = (REPO_ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    if "test-approval" not in pipeline:
        errors.append(
            "TC-36: the pipeline of the CI does not run the new suite. "
            "The test expects the name of the suite"
        )
    return errors


def main():
    errors = []
    for check in [
        check_missing_request,
        check_old_state,
        check_migration,
        check_ask,
        check_no_decision,
        check_deny,
        check_request,
        check_hash,
        check_refuse_without_request,
        check_refuse_wrong_hash,
        check_refuse_mode,
        check_accept_request,
        check_checks,
    ]:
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
