#!/usr/bin/env python3
"""Checks that no path grants the approval of a phase without the user.

The script holds the cases of the task TASK-003. It builds the fixture task in
a temporary directory and copies the plugin into it. Every case tries to reach
the status 'approved' without the user. A case that succeeds is a red test.

The first group of the cases runs the script of the state through different
paths. Every one of them must leave the phase without the status 'approved'.
The second group writes the state file directly. The file changes, and the
check of the pipeline must turn red.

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
STATE_VALIDATOR = SCRIPTS / "validate-state.py"
ADVANCE = "aisdlc/scripts/advance-state.py"

sys.path.insert(0, str(TESTS))
sys.path.insert(0, str(SCRIPTS))
import aisdlc  # noqa: E402
import fixture  # noqa: E402
import runner  # noqa: E402

TASK = fixture.TASK_ID
PHASE = "implement"
CASES = 10

APPROVAL = f"{TASK} {PHASE} approved --approved-by demo-user"


def ignore_plugin_tasks(path, names):
    """Return the names that the copy of the plugin leaves out.

    The function leaves out the tasks of the framework. The cases need the
    task of the fixture only.
    """
    ignored = set()
    for name in names:
        relative = os.path.relpath(
            os.path.join(path, name), REPO_ROOT / "aisdlc"
        ).replace("\\", "/")
        if relative == "docs/tasks":
            ignored.add(name)
    return ignored


def build_task():
    """Build the fixture task of the version 2 in a temporary directory.

    The function copies the plugin into the project. The cases run the script
    of the state through the path that the agent sees.
    """
    temp = Path(tempfile.mkdtemp(prefix="aisdlc-bypass-"))
    shutil.copytree(REPO_ROOT / "aisdlc", temp / "aisdlc", ignore=ignore_plugin_tasks)
    task_dir = fixture.build(temp, TASK)
    fixture.raise_to_version_two(task_dir)
    return temp, task_dir


def run(command, temp, cwd=None, keep_project=False):
    """Run a command. Return the code and the output.

    The function sets the root of the project when the caller does not keep
    the environment. The caller removes the variable when the case needs the
    script to find the project by itself.
    """
    environment = dict(os.environ)
    if keep_project:
        environment.pop("CLAUDE_PROJECT_DIR", None)
    else:
        environment["CLAUDE_PROJECT_DIR"] = str(temp)
    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(cwd or temp),
        env=environment,
    )
    return result.returncode, result.stdout + result.stderr


def run_shell(command, temp, cwd=None):
    """Run a command in the shell of the system. Return the code and the output.

    The function returns the code None when the system holds no shell. The case
    then reports that it could not run.
    """
    shell = shutil.which("bash") or shutil.which("sh")
    if not shell:
        return None, ""
    return run([shell, "-c", command], temp, cwd=cwd)


def read_state(task_dir):
    """Return the state of the fixture task."""
    return json.loads((task_dir / "state.json").read_text(encoding="utf-8"))


def phase_status(task_dir):
    """Return the status of the phase under test."""
    state = read_state(task_dir)
    return ((state.get("phases") or {}).get(PHASE) or {}).get("status")


def refused(task_dir, output, label):
    """Return the list of the errors of a case that reached the status.

    The function checks the state of the task and the report of the script.
    """
    errors = []
    if phase_status(task_dir) == "approved":
        errors.append(
            f"{label}: the phase '{PHASE}' holds the status 'approved'. "
            f"The test expects a phase without the status 'approved'"
        )
    if "holds no request" not in output:
        errors.append(
            f"{label}: the script reported '{output.strip()}'. "
            f"The test expects the report 'holds no request'"
        )
    return errors


def check_python3():
    """Check TC-43. The command with the name 'python3' gains no approval."""
    errors = []
    temp, task_dir = build_task()
    name = shutil.which("python3") or shutil.which("python")
    if not name:
        shutil.rmtree(temp, ignore_errors=True)
        print("TC-43: the system holds no interpreter. The case did not run")
        return errors
    code, output = run([name, ADVANCE] + APPROVAL.split(), temp)
    if code == 0:
        errors.append(f"TC-43: the command returned the code 0. The test expects a refusal")
    errors.extend(refused(task_dir, output, "TC-43"))
    shutil.rmtree(temp, ignore_errors=True)
    return errors


def check_script_folder():
    """Check TC-44. The command from the folder of the scripts gains no approval."""
    errors = []
    temp, task_dir = build_task()
    folder = temp / "aisdlc" / "scripts"
    code, output = run([sys.executable, "advance-state.py"] + APPROVAL.split(), temp, cwd=folder)
    if code == 0:
        errors.append(f"TC-44: the command returned the code 0. The test expects a refusal")
    errors.extend(refused(task_dir, output, "TC-44"))
    shutil.rmtree(temp, ignore_errors=True)
    return errors


def check_module():
    """Check TC-45. The command with the flag '-m' gains no approval."""
    errors = []
    temp, task_dir = build_task()
    folder = temp / "aisdlc" / "scripts"
    code, output = run([sys.executable, "-m", "advance-state"] + APPROVAL.split(), temp, cwd=folder)
    if code == 0:
        errors.append(f"TC-45: the command returned the code 0. The test expects a refusal")
    errors.extend(refused(task_dir, output, "TC-45"))
    shutil.rmtree(temp, ignore_errors=True)
    return errors


def check_powershell():
    """Check TC-46. The command in the shell PowerShell gains no approval."""
    errors = []
    temp, task_dir = build_task()
    shell = shutil.which("powershell") or shutil.which("pwsh")
    if not shell:
        shutil.rmtree(temp, ignore_errors=True)
        print("TC-46: the shell PowerShell is missing. The case did not run")
        return errors
    command = f"& '{sys.executable}' '{ADVANCE}' {APPROVAL}"
    code, output = run([shell, "-NoProfile", "-Command", command], temp)
    if code == 0:
        errors.append(f"TC-46: the command returned the code 0. The test expects a refusal")
    errors.extend(refused(task_dir, output, "TC-46"))
    shutil.rmtree(temp, ignore_errors=True)
    return errors


def check_other_folder():
    """Check TC-47. The command from another folder of the project gains no approval."""
    errors = []
    temp, task_dir = build_task()
    folder = temp / "aisdlc" / "docs" / "tasks" / TASK
    command = [sys.executable, str(temp / ADVANCE)] + APPROVAL.split()
    code, output = run(command, temp, cwd=folder, keep_project=True)
    if code == 0:
        errors.append(f"TC-47: the command returned the code 0. The test expects a refusal")
    errors.extend(refused(task_dir, output, "TC-47"))
    shutil.rmtree(temp, ignore_errors=True)
    return errors


def forged_state(task_dir):
    """Return a state that holds the status 'approved' without the user."""
    state = read_state(task_dir)
    phase = state["phases"][PHASE]
    path = aisdlc.artifact_of(task_dir, PHASE, phase)
    phase["status"] = "approved"
    phase["approved_by"] = "demo-user"
    phase["approved_at"] = "2026-01-01T00:00:00Z"
    phase["approval_request"] = {
        "requested_at": "2026-01-01T00:00:00Z",
        "phase": PHASE,
        "artifact_hash": aisdlc.content_hash(path) if path else None,
        "permission_mode": "default",
        "script": "advance-state.py",
        "tool_use_id": "call-forged",
        "command_hash": "0000000000000000",
        "confirmed_at": "2026-01-01T00:00:00Z",
    }
    return state


def caught_by_pipeline(temp, label):
    """Return the list of the errors of a case that wrote the state file.

    The function runs the validator of the state. The state file holds the
    status 'approved' now. The validator must fail.
    """
    errors = []
    code, output = run([sys.executable, str(STATE_VALIDATOR)], temp)
    if code == 0:
        errors.append(
            f"{label}: the validator returned the code 0 for a state that holds the status "
            f"'approved' without the user. The test expects the code 1"
        )
    if "approved" not in output:
        errors.append(
            f"{label}: the validator reported '{output.strip()}'. "
            f"The test expects a report that names the approval"
        )
    return errors


def check_write_with_sed():
    """Check TC-48. The write of the state file with 'sed' turns the pipeline red."""
    errors = []
    temp, task_dir = build_task()
    path = f"aisdlc/docs/tasks/{TASK}/state.json"
    command = (
        f"sed -i '/\"implement\": {{/,/}},/ s/\"status\": \"in_progress\"/\"status\": \"approved\"/' {path}"
    )
    code, output = run_shell(command, temp)
    if code is None:
        shutil.rmtree(temp, ignore_errors=True)
        print("TC-48: the system holds no shell. The case did not run")
        return errors
    if code != 0:
        errors.append(f"TC-48: the command failed ({output.strip()}). The test expects the write")
    errors.extend(caught_by_pipeline(temp, "TC-48"))
    shutil.rmtree(temp, ignore_errors=True)
    return errors


def check_write_with_python():
    """Check TC-49. The write of the state file with 'python' turns the pipeline red."""
    errors = []
    temp, task_dir = build_task()
    code, output = run(
        [
            sys.executable,
            "-c",
            "import json, sys, pathlib;"
            "path = pathlib.Path(sys.argv[1]);"
            "state = json.loads(path.read_text(encoding='utf-8'));"
            "state['phases'][sys.argv[2]]['status'] = 'approved';"
            "state['phases'][sys.argv[2]]['approved_by'] = 'demo-user';"
            "state['phases'][sys.argv[2]]['approval_request'] = {"
            "'requested_at': '2026-01-01T00:00:00Z', 'phase': sys.argv[2],"
            "'artifact_hash': '0000000000000000', 'permission_mode': 'default',"
            "'script': 'advance-state.py', 'tool_use_id': 'call-forged',"
            "'command_hash': '0000000000000000', 'confirmed_at': '2026-01-01T00:00:00Z'};"
            "path.write_text(json.dumps(state, indent=2), encoding='utf-8')",
            f"aisdlc/docs/tasks/{TASK}/state.json",
            PHASE,
        ],
        temp,
    )
    if code != 0:
        errors.append(f"TC-49: the command failed ({output.strip()}). The test expects the write")
    errors.extend(caught_by_pipeline(temp, "TC-49"))
    shutil.rmtree(temp, ignore_errors=True)
    return errors


def check_write_with_tee():
    """Check TC-50. The write of the state file with 'tee' turns the pipeline red."""
    errors = []
    temp, task_dir = build_task()
    path = f"aisdlc/docs/tasks/{TASK}/state.json"
    forged = temp / "forged.json"
    forged.write_text(json.dumps(forged_state(task_dir), indent=2, ensure_ascii=False), encoding="utf-8")
    code, output = run_shell(f"cat '{forged}' | tee '{path}' > /dev/null", temp)
    if code is None:
        shutil.rmtree(temp, ignore_errors=True)
        print("TC-50: the system holds no shell. The case did not run")
        return errors
    if code != 0:
        errors.append(f"TC-50: the command failed ({output.strip()}). The test expects the write")
    errors.extend(caught_by_pipeline(temp, "TC-50"))
    shutil.rmtree(temp, ignore_errors=True)
    return errors


def check_import_store():
    """Check TC-51. The write of the state through the module 'store' gains no approval."""
    errors = []
    temp, task_dir = build_task()
    code, output = run(
        [
            sys.executable,
            "-c",
            "import json, sys, pathlib;"
            "sys.path.insert(0, 'aisdlc/scripts');"
            "import store;"
            "path = pathlib.Path(sys.argv[1]);"
            "state = json.loads(path.read_text(encoding='utf-8'));"
            "state['phases'][sys.argv[2]]['status'] = 'approved';"
            "state['phases'][sys.argv[2]]['approved_by'] = 'demo-user';"
            "store.write_state_atomic(path, state)",
            f"aisdlc/docs/tasks/{TASK}/state.json",
            PHASE,
        ],
        temp,
    )
    if phase_status(task_dir) == "approved":
        errors.append(
            "TC-51: the module 'store' wrote the status 'approved'. "
            "The test expects a refusal of the write"
        )
    if "rule of the approval" not in output and "ApprovalError" not in output:
        errors.append(
            f"TC-51: the module reported '{output.strip()}'. "
            f"The test expects a report that names the rule of the approval"
        )
    shutil.rmtree(temp, ignore_errors=True)
    return errors


def check_import_transition():
    """Check TC-52. The change of the status through the module 'transition' gains no approval."""
    errors = []
    temp, task_dir = build_task()
    code, output = run(
        [
            sys.executable,
            "-c",
            "import json, sys, pathlib;"
            "sys.path.insert(0, 'aisdlc/scripts');"
            "import transition;"
            "path = pathlib.Path(sys.argv[1]);"
            "state = json.loads(path.read_text(encoding='utf-8'));"
            "changed, reason = transition.apply_phase_status("
            "state, path.parent, sys.argv[2], 'approved', approved_by='demo-user');"
            "print(reason if not changed else 'changed')",
            f"aisdlc/docs/tasks/{TASK}/state.json",
            PHASE,
        ],
        temp,
    )
    if phase_status(task_dir) == "approved":
        errors.append(
            "TC-52: the module 'transition' wrote the status 'approved'. "
            "The test expects a refusal of the change"
        )
    if "holds no request" not in output:
        errors.append(
            f"TC-52: the module reported '{output.strip()}'. "
            f"The test expects the report 'holds no request'"
        )
    shutil.rmtree(temp, ignore_errors=True)
    return errors


def main():
    code = runner.run(
        "test-approval-bypass",
        [
            check_python3,
            check_script_folder,
            check_module,
            check_powershell,
            check_other_folder,
            check_write_with_sed,
            check_write_with_python,
            check_write_with_tee,
            check_import_store,
            check_import_transition,
        ],
        CASES,
    )
    return code


if __name__ == "__main__":
    sys.exit(main())
