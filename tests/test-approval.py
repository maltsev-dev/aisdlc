#!/usr/bin/env python3
"""Checks the request of the approval and the gate of a phase.

The script holds the cases TC-24 to TC-41 of the task TASK-003.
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
ARTIFACT_VALIDATOR = SCRIPTS / "validate-artifacts.py"
GATE = SCRIPTS / "phase-gate.py"
MIGRATE = SCRIPTS / "migrate-state.py"
ADVANCE = SCRIPTS / "advance-state.py"
PROTECT = HOOKS / "protect-paths.py"

sys.path.insert(0, str(TESTS))
sys.path.insert(0, str(SCRIPTS))
import aisdlc  # noqa: E402
import fixture  # noqa: E402
import runner  # noqa: E402

TASK = fixture.TASK_ID

CASES = 29

APPROVAL_COMMAND = "python aisdlc/scripts/advance-state.py {task} design approved --approved-by demo-user"
PLAIN_COMMAND = "python aisdlc/scripts/advance-state.py {task} research completed --actor agent"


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
    fixture.migrated_requests(state, task_dir, skip=["design"])
    state["phases"]["design"].pop("approval_request", None)


def set_design_running(state):
    """Put the task at the phase 'design'. The phase runs."""
    state["current_phase"] = "design"
    state["phases"]["design"]["status"] = "in_progress"
    state["phases"]["design"]["approved_by"] = None


def set_design_request(state, task_dir):
    """Put the task at the phase 'design'. The phase holds a request with the right hash."""
    set_version_two_running(state, task_dir)
    state["phases"]["design"]["approval_request"] = {
        "requested_at": "2026-01-01T00:00:00Z",
        "artifact_hash": aisdlc.content_hash(Path(task_dir) / "03-design.md"),
        "permission_mode": "default",
        "script": "advance-state.py",
    }


def set_research_running(state):
    """Put the task at the phase 'research'. The phase runs."""
    state["current_phase"] = "research"
    state["phases"]["research"]["status"] = "in_progress"
    state["phases"]["research"]["approved_by"] = None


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
    """Check TC-29. The validator of the state fails a phase that holds no request."""
    errors = []
    temp, _ = build_task(set_version_two)
    code, output = run_script(STATE_VALIDATOR, [], temp)
    shutil.rmtree(temp, ignore_errors=True)
    if code == 0:
        errors.append(
            "TC-29: the validator returned the code 0 for a phase of the version 2 "
            "that holds no request"
        )
    if "holds no request" not in output:
        errors.append(
            f"TC-29: the validator reported '{output.strip()}'. "
            f"The test expects the report 'holds no request'"
        )
    return errors


def check_old_state():
    """Check TC-30. The validator of the state accepts a state of the version 1."""
    errors = []
    temp, _ = build_task()
    code, output = run_script(STATE_VALIDATOR, [], temp)
    shutil.rmtree(temp, ignore_errors=True)
    if code != 0:
        errors.append(
            f"TC-30: the validator returned the code {code} for a state of the version 1. "
            f"The test expects the code 0. The output holds '{output.strip()}'"
        )
    return errors


def check_migration():
    """Check TC-35. The script of the migration raises the state and the validators pass."""
    errors = []
    temp, task_dir = build_task()
    code, output = run_script(MIGRATE, [TASK], temp)
    if code != 0:
        shutil.rmtree(temp, ignore_errors=True)
        errors.append(
            f"TC-35: the migration returned the code {code}. The test expects the code 0. "
            f"The output holds '{output.strip()}'"
        )
        return errors
    state = read_state(task_dir)
    if state.get("schema_version") != 2:
        errors.append(
            f"TC-35: the state holds the version '{state.get('schema_version')}'. "
            f"The test expects the version 2"
        )
    design = (state.get("phases") or {}).get("design") or {}
    if not design.get("approval_request"):
        errors.append("TC-35: the phase 'design' holds no request after the migration")
    code, output = run_script(STATE_VALIDATOR, [], temp)
    shutil.rmtree(temp, ignore_errors=True)
    if code != 0:
        errors.append(
            f"TC-35: the validator returned the code {code} after the migration. "
            f"The test expects the code 0. The output holds '{output.strip()}'"
        )
    return errors


def run_hook(temp, command, mode="default", tool="Bash", event="PreToolUse", tool_use_id="call-1"):
    """Run the hook with the command on stdin. Return the code and the output."""
    payload = {
        "tool_name": tool,
        "tool_input": {"command": command},
        "permission_mode": mode,
        "session_id": "test-session",
        "hook_event_name": event,
        "tool_use_id": tool_use_id,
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
    request = ((state.get("phases") or {}).get("design") or {}).get("approval_request") or {}
    if request.get("permission_mode") == "bypassPermissions":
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
    for key in [
        "requested_at",
        "phase",
        "artifact_hash",
        "permission_mode",
        "script",
        "tool_use_id",
        "command_hash",
        "confirmed_at",
    ]:
        if key not in request:
            errors.append(f"TC-27: the request holds no '{key}'. The test expects the key '{key}'")
    if request.get("confirmed_at"):
        errors.append(
            "TC-27: the request was confirmed before the call ran. The test expects an empty confirmation"
        )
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
    if "the hash of the artifact in the request differs" not in output:
        errors.append(
            f"TC-32: the script reported '{output.strip()}'. "
            f"The test expects the report of the guard 'approval_reason'"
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
    if "of the request leaves no user" not in output:
        errors.append(
            f"TC-33: the script reported '{output.strip()}'. "
            f"The test expects the report of the guard 'approval_reason'"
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
    runner_script = (REPO_ROOT / "tests" / "run-checks.sh").read_text(encoding="utf-8")
    if "test-approval" not in runner_script:
        errors.append(
            "TC-36: the script of the checks does not run the new suite. "
            "The test expects the name of the suite"
        )
    pre_commit = (REPO_ROOT / "tests" / "pre-commit.sh").read_text(encoding="utf-8")
    if "run-checks.sh" not in pre_commit:
        errors.append(
            "TC-36: the script of the pre-commit does not call the script of the checks. "
            "The test expects the name of the script"
        )
    pipeline = (REPO_ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    if "run-checks.sh" not in pipeline:
        errors.append(
            "TC-36: the pipeline of the CI does not call the script of the checks. "
            "The test expects the name of the script"
        )
    return errors


def check_list_complete():
    """Check TC-41. The script of the checks runs every suite of the folder."""
    errors = []
    text = (REPO_ROOT / "tests" / "run-checks.sh").read_text(encoding="utf-8")
    listed = set()
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("for check in"):
            tail = stripped[len("for check in"):].split(";")[0].strip()
            listed = {name for name in tail.split() if name}
            break
    if not listed:
        errors.append(
            "TC-41: the script of the checks holds no list of the suites. "
            "The test expects the line 'for check in'"
        )
    for path in sorted((REPO_ROOT / "tests").glob("test-*.py")):
        if path.stem not in listed:
            errors.append(
                f"TC-41: the script of the checks does not run the suite '{path.stem}'. "
                "The test expects the name of the suite"
            )
    return errors


def check_indirect_command():
    """Check TC-38. The hook asks the user for a command that hides the script."""
    errors = []
    temp, _ = build_task()
    command = (
        "python -c \"import runpy,sys; runpy.run_path('aisdlc/scripts/advance-state.py', "
        "run_name='__main__')\" {task} design approved --approved-by demo-user"
    )
    code, output = run_hook(temp, command.format(task=TASK))
    shutil.rmtree(temp, ignore_errors=True)
    decision = decision_of(output)
    if decision.get("permissionDecision") != "ask":
        errors.append(
            f"TC-38: the hook returned the decision '{decision.get('permissionDecision')}'. "
            f"The test expects the decision 'ask'"
        )
    return errors


def check_used_request():
    """Check TC-39. The script refuses a request that the script already used."""
    errors = []
    temp, task_dir = build_task(set_version_two_running)
    run_hook(temp, APPROVAL_COMMAND.format(task=TASK))
    code, output = run_script(
        ADVANCE, [TASK, "design", "approved", "--approved-by", "demo-user"], temp
    )
    code, output = run_script(
        ADVANCE, [TASK, "design", "approved", "--approved-by", "demo-user"], temp
    )
    shutil.rmtree(temp, ignore_errors=True)
    if code != 1:
        errors.append(
            f"TC-39: the script returned the code {code} for a used request. "
            f"The test expects the code 1. The output holds '{output.strip()}'"
        )
    if "already used" not in output:
        errors.append(
            f"TC-39: the script reported '{output.strip()}'. "
            f"The test expects the report 'already used'"
        )
    return errors


def check_missing_artifact():
    """Check TC-37. The script refuses the approval when the phase holds no artifact."""
    errors = []
    temp, task_dir = build_task(set_design_request)
    path = task_dir / "03-design.md"
    if path.is_file():
        path.unlink()
    run_hook(temp, APPROVAL_COMMAND.format(task=TASK))
    code, output = run_script(
        ADVANCE, [TASK, "design", "approved", "--approved-by", "demo-user"], temp
    )
    shutil.rmtree(temp, ignore_errors=True)
    if code != 1:
        errors.append(
            f"TC-37: the script returned the code {code} for a phase that holds no artifact. "
            f"The test expects the code 1. The output holds '{output.strip()}'"
        )
    if "holds no artifact" not in output:
        errors.append(
            f"TC-37: the script reported '{output.strip()}'. "
            f"The test expects the report 'holds no artifact'"
        )
    return errors


def check_stale_marker():
    """Check TC-46. The script refuses the close when the artifact kept the marker of the template."""
    errors = []
    temp, task_dir = build_task(set_design_request)
    path = task_dir / "03-design.md"
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace("---", "---\n<!-- aisdlc:template -->", 1), encoding="utf-8")
    code, output = run_script(
        ADVANCE, [TASK, "design", "completed", "--actor", "agent"], temp
    )
    shutil.rmtree(temp, ignore_errors=True)
    if code != 1:
        errors.append(
            f"TC-46: the script returned the code {code} for an artifact that holds the marker of the template. "
            f"The test expects the code 1. The output holds '{output.strip()}'"
        )
    if "holds the marker of the template" not in output:
        errors.append(
            f"TC-46: the script reported '{output.strip()}'. "
            f"The test expects the report 'holds the marker of the template'"
        )
    return errors


def check_journal():
    """Check TC-40. The journal holds the trace of the request."""
    errors = []
    temp, task_dir = build_task()
    run_hook(temp, APPROVAL_COMMAND.format(task=TASK))
    state = read_state(task_dir)
    shutil.rmtree(temp, ignore_errors=True)
    entries = [
        entry
        for entry in (state.get("journal") or [])
        if entry.get("actor") == "hook" and entry.get("phase") == "design"
    ]
    if not entries:
        errors.append(
            "TC-40: the journal holds no entry of the request. "
            "The test expects the entry of the hook"
        )
    return errors


def set_version_two_pending(state, task_dir):
    """Raise the state to the version 2. The phases hold a request that no call confirmed."""
    set_version_two(state, task_dir)
    for name, phase in (state.get("phases") or {}).items():
        if phase.get("status") != "approved":
            continue
        phase["approval_request"] = {
            "requested_at": "2026-01-01T00:00:00Z",
            "phase": name,
            "artifact_hash": "0000000000000000",
            "permission_mode": "default",
            "script": "advance-state.py",
            "tool_use_id": "call-1",
            "command_hash": "0000000000000000",
            "confirmed_at": "",
        }


def check_confirmation():
    """Check TC-41. The hook confirms the request when the call that was asked about ran."""
    errors = []
    temp, task_dir = build_task()
    run_hook(temp, APPROVAL_COMMAND.format(task=TASK), tool_use_id="call-9")
    state = read_state(task_dir)
    request = ((state.get("phases") or {}).get("design") or {}).get("approval_request") or {}
    if request.get("confirmed_at"):
        errors.append(
            "TC-41: the request was confirmed before the call ran. The test expects an empty confirmation"
        )
    run_hook(
        temp,
        APPROVAL_COMMAND.format(task=TASK),
        event="PostToolUse",
        tool_use_id="call-9",
    )
    state = read_state(task_dir)
    request = ((state.get("phases") or {}).get("design") or {}).get("approval_request") or {}
    shutil.rmtree(temp, ignore_errors=True)
    if not request.get("confirmed_at"):
        errors.append(
            "TC-41: the request holds no confirmation after the call ran. "
            "The test expects the confirmation"
        )
    entries = [
        entry
        for entry in (state.get("journal") or [])
        if entry.get("actor") == "hook" and entry.get("phase") == "design"
    ]
    if len(entries) < 2:
        errors.append(
            f"TC-41: the journal holds {len(entries)} entries of the hook. The test expects two"
        )
    return errors


def check_unconfirmed_request():
    """Check TC-42. The validator of the state fails an approval that no request confirms."""
    errors = []
    temp, _ = build_task(set_version_two_pending)
    code, output = run_script(STATE_VALIDATOR, [], temp)
    shutil.rmtree(temp, ignore_errors=True)
    if code == 0:
        errors.append(
            "TC-42: the validator returned the code 0 for an approval that no request confirms"
        )
    if "not confirmed" not in output:
        errors.append(
            f"TC-42: the validator reported '{output.strip()}'. "
            f"The test expects the report 'not confirmed'"
        )
    return errors


def set_verify_running(state, task_dir):
    """Put the task at the phase 'verify'. The phase runs and holds a request."""
    state["schema_version"] = 2
    fixture.migrated_requests(state, task_dir, skip=["verify"])
    state["current_phase"] = "verify"
    record = state["phases"]["verify"]
    record["status"] = "in_progress"
    record["approved_by"] = None
    record["approval_request"] = {
        "requested_at": "2026-01-01T00:00:00Z",
        "phase": "verify",
        "artifact_hash": aisdlc.content_hash(task_dir / "07-review.md"),
        "permission_mode": "default",
        "script": "advance-state.py",
        "tool_use_id": "call-1",
        "command_hash": "0000000000000000",
        "confirmed_at": "2026-01-01T00:00:00Z",
        "consumed_at": "",
    }


def set_open_findings(state, task_dir):
    """Put the task at the phase 'verify'. The review holds two open findings."""
    path = task_dir / "07-review.md"
    text = path.read_text(encoding="utf-8").replace("open-findings: 0", "open-findings: 2")
    path.write_text(text, encoding="utf-8")
    set_verify_running(state, task_dir)


def check_refuse_open_findings():
    """Check TC-43. The script refuses the approval while the review holds open findings."""
    errors = []
    temp, _ = build_task(set_open_findings)
    code, output = run_script(
        ADVANCE, [TASK, "verify", "approved", "--approved-by", "demo-user"], temp
    )
    shutil.rmtree(temp, ignore_errors=True)
    if code != 1:
        errors.append(
            f"TC-43: the script returned the code {code}. The test expects the code 1. "
            f"The output holds '{output.strip()}'"
        )
    if "open finding" not in output:
        errors.append(
            f"TC-43: the script reported '{output.strip()}'. "
            f"The test expects the report 'open finding'"
        )
    return errors


def check_accept_no_open_findings():
    """Check TC-44. The script accepts the approval when the review holds no open finding."""
    errors = []
    temp, task_dir = build_task(set_verify_running)
    code, output = run_script(
        ADVANCE, [TASK, "verify", "approved", "--approved-by", "demo-user"], temp
    )
    state = read_state(task_dir)
    shutil.rmtree(temp, ignore_errors=True)
    if code != 0:
        errors.append(
            f"TC-44: the script returned the code {code}. The test expects the code 0. "
            f"The output holds '{output.strip()}'"
        )
    phase = (state.get("phases") or {}).get("verify") or {}
    if phase.get("status") != "approved":
        errors.append(
            f"TC-44: the phase 'verify' holds the status '{phase.get('status')}'. "
            f"The test expects the status 'approved'"
        )
    return errors


def check_review_artifact():
    """Check TC-45. The validator fails a review artifact that holds no count of the open findings."""
    errors = []
    temp, task_dir = build_task()
    path = task_dir / "07-review.md"
    text = path.read_text(encoding="utf-8").replace("open-findings: 0\n\n", "")
    path.write_text(text, encoding="utf-8")
    code, output = run_script(ARTIFACT_VALIDATOR, [], temp)
    shutil.rmtree(temp, ignore_errors=True)
    if code != 1:
        errors.append(
            f"TC-45: the validator returned the code {code}. The test expects the code 1. "
            f"The output holds '{output.strip()}'"
        )
    if "holds no count of the open findings" not in output:
        errors.append(
            f"TC-45: the validator reported '{output.strip()}'. "
            f"The test expects the report 'holds no count of the open findings'"
        )
    return errors


def check_refuse_completed_human_phase():
    """Check TC-53. The script refuses the status 'completed' for a phase of the human gate."""
    errors = []
    temp, task_dir = build_task(lambda state, task_dir: set_design_running(state))
    code, output = run_script(
        ADVANCE, [TASK, "design", "completed", "--actor", "agent"], temp
    )
    state = read_state(task_dir)
    shutil.rmtree(temp, ignore_errors=True)
    if code == 0:
        errors.append(
            f"TC-53: the script returned the code {code}. The test expects a refusal. "
            f"The output holds '{output.strip()}'"
        )
    if "needs the decision of the user" not in output:
        errors.append(
            f"TC-53: the script reported '{output.strip()}'. "
            f"The test expects the report 'needs the decision of the user'"
        )
    phase = (state.get("phases") or {}).get("design") or {}
    if phase.get("status") == "completed":
        errors.append(
            f"TC-53: the phase 'design' holds the status 'completed'. "
            f"The test expects a phase without the status 'completed'"
        )
    return errors


def check_accept_completed_agent_phase():
    """Check TC-54. The script accepts the status 'completed' for a phase without the human gate."""
    errors = []
    temp, task_dir = build_task(lambda state, task_dir: set_research_running(state))
    code, output = run_script(
        ADVANCE, [TASK, "research", "completed", "--actor", "agent"], temp
    )
    state = read_state(task_dir)
    shutil.rmtree(temp, ignore_errors=True)
    if code != 0:
        errors.append(
            f"TC-54: the script returned the code {code}. The test expects the code 0. "
            f"The output holds '{output.strip()}'"
        )
    phase = (state.get("phases") or {}).get("research") or {}
    if phase.get("status") != "completed":
        errors.append(
            f"TC-54: the phase 'research' holds the status '{phase.get('status')}'. "
            f"The test expects the status 'completed'"
        )
    return errors


def check_validator_refuses_completed():
    """Check TC-55. The validator fails a task whose phase of the human gate holds 'completed'."""
    errors = []

    def set_completed(state, task_dir):
        state["current_phase"] = "design"
        state["phases"]["design"]["status"] = "completed"
        state["phases"]["design"]["approved_by"] = None

    temp, task_dir = build_task(set_completed)
    code, output = run_script(STATE_VALIDATOR, [], temp)
    shutil.rmtree(temp, ignore_errors=True)
    if code != 1:
        errors.append(
            f"TC-55: the validator returned the code {code}. The test expects the code 1. "
            f"The output holds '{output.strip()}'"
        )
    if "needs the decision of the user" not in output:
        errors.append(
            f"TC-55: the validator reported '{output.strip()}'. "
            f"The test expects the report 'needs the decision of the user'"
        )
    return errors


def write_state_through_store(temp, phase, status="approved", content_hash=None):
    """Write the state of the task through the module 'store'. Return the code and the output.

    The command sets the status of the phase and calls the write of the store.
    The check of the written state runs inside the write.
    """
    environment = dict(os.environ)
    environment["CLAUDE_PROJECT_DIR"] = str(temp)
    command = (
        "import json, pathlib, sys;"
        "sys.path.insert(0, sys.argv[5]);"
        "import store;"
        "path = pathlib.Path(sys.argv[1]);"
        "state = json.loads(path.read_text(encoding='utf-8'));"
        "state['phases'][sys.argv[2]]['status'] = sys.argv[3];"
        "state['phases'][sys.argv[2]]['approved_by'] = 'demo-user';"
        "state['phases'][sys.argv[2]]['content_hash'] = sys.argv[4];"
        "store.write_state_atomic(path, state)"
    )
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            command,
            f"aisdlc/docs/tasks/{TASK}/state.json",
            phase,
            status,
            content_hash or "",
            str(SCRIPTS),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(temp),
        env=environment,
    )
    return result.returncode, result.stdout + result.stderr


def check_write_refuses_wrong_hash():
    """Check TC-77. The check of the written state refuses a request with a wrong hash."""
    errors = []
    temp, task_dir = build_task(set_wrong_hash)
    code, output = write_state_through_store(temp, "design")
    state = read_state(task_dir)
    shutil.rmtree(temp, ignore_errors=True)
    phase = (state.get("phases") or {}).get("design") or {}
    if phase.get("status") == "approved":
        errors.append(
            "TC-77: the write of the state closed the phase 'design'. "
            "The test expects a refusal of the write"
        )
    if "the hash of its request differs from the hash of its artifact" not in output:
        errors.append(
            f"TC-77: the write reported '{output.strip()}'. "
            f"The test expects the report of the guard 'check_written_state'"
        )
    return errors


def check_write_accepts_the_right_hash():
    """Check TC-78. The check of the written state accepts a request with the right hash."""
    errors = []
    temp, task_dir = build_task(set_design_request)
    path = task_dir / "03-design.md"
    digest = aisdlc.content_hash(path)
    code, output = write_state_through_store(temp, "design", content_hash=digest)
    state = read_state(task_dir)
    shutil.rmtree(temp, ignore_errors=True)
    phase = (state.get("phases") or {}).get("design") or {}
    if phase.get("status") != "approved":
        errors.append(
            f"TC-78: the phase 'design' holds the status '{phase.get('status')}'. "
            f"The test expects the status 'approved'. The write reported '{output[-600:]}'"
        )
    return errors


def main():
    code = runner.run(
        "test-approval",
        [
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
            check_list_complete,
            check_indirect_command,
            check_used_request,
            check_missing_artifact,
            check_stale_marker,
            check_journal,
            check_confirmation,
            check_unconfirmed_request,
            check_refuse_open_findings,
            check_accept_no_open_findings,
            check_review_artifact,
            check_refuse_completed_human_phase,
            check_accept_completed_agent_phase,
            check_validator_refuses_completed,
            check_write_refuses_wrong_hash,
            check_write_accepts_the_right_hash,
        ],
        CASES,
    )
    return code


if __name__ == "__main__":
    sys.exit(main())
