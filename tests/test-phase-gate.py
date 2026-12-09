#!/usr/bin/env python3
"""Checks the phase gate against the scenarios of the QA plan.

The script holds the cases TC-01 to TC-06, TC-11 to TC-14, and TC-19 to TC-24 of the fixture task.
It copies the project to a temporary directory.
It builds the fixture task there.
It changes the state of the task for every case.
It reads the blockers that the gate returns.
It never touches the repository.
It uses the standard library only.
"""

import contextlib
import importlib.util
import io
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

sys.path.insert(0, str(TESTS))
sys.path.insert(0, str(SCRIPTS))
import aisdlc  # noqa: E402
import fixture  # noqa: E402
import runner  # noqa: E402

TASK = fixture.TASK_ID

CASES = 32

spec = importlib.util.spec_from_file_location("phase_gate", SCRIPTS / "phase-gate.py")
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)

spec = importlib.util.spec_from_file_location("advance_state", SCRIPTS / "advance-state.py")
advance = importlib.util.module_from_spec(spec)
spec.loader.exec_module(advance)

TEMP = None
PRISTINE = None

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


def copy_project():
    """Copy the project to a temporary directory. Return the path of the copy."""
    temp = Path(tempfile.mkdtemp(prefix="aisdlc-test-"))
    shutil.copytree(REPO_ROOT, temp, dirs_exist_ok=True, ignore=ignore_entry)
    return temp


def prepare():
    """Copy the project and build the fixture task. Return the path of the task."""
    temp = copy_project()
    task_dir = fixture.build(temp, TASK)

    remove_other_tasks(temp)

    pristine = temp / "pristine" / TASK
    pristine.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(task_dir, pristine)
    return temp, pristine


def remove_other_tasks(temp):
    """Remove every task but the fixture. The validators read the other tasks."""
    tasks_dir = temp / "aisdlc" / "docs" / "tasks"
    if not tasks_dir.is_dir():
        return
    for task_dir in tasks_dir.iterdir():
        if task_dir.name != TASK:
            shutil.rmtree(task_dir, ignore_errors=True)


def restore_task():
    """Copy the fixture task back. Return the path of the task."""
    task_dir = TEMP / "aisdlc" / "docs" / "tasks" / TASK
    if task_dir.is_dir():
        shutil.rmtree(task_dir)
    shutil.copytree(PRISTINE, task_dir)
    return task_dir


def write_state(task_dir, changes):
    """Write the state of the fixture task. The function applies the changes."""
    path = task_dir / "state.json"
    state = json.loads(path.read_text(encoding="utf-8"))
    changes(state)
    path.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    sync_artifacts(task_dir, state)


def sync_artifacts(task_dir, state):
    """Write the status of every phase into the artifacts of the task."""
    for phase, phase_state in state.get("phases", {}).items():
        advance.sync_artifacts(task_dir, phase, phase_state.get("status"), phase_state.get("approved_by"))


def set_early(state):
    """Put the task at the phase 'enrich'. The later phases wait."""
    state["current_phase"] = "enrich"
    for name in aisdlc.PHASES:
        state["phases"][name]["status"] = "pending"
        state["phases"][name]["approved_by"] = None
    state["phases"]["enrich"]["status"] = "approved"
    state["phases"]["enrich"]["approved_by"] = "demo-user"


def set_pending_enrich(state):
    """Put the task at the phase 'enrich'. The phase 'enrich' waits."""
    set_early(state)
    state["phases"]["enrich"]["status"] = "pending"
    state["phases"]["enrich"]["approved_by"] = None


def set_plan(state):
    """Put the task at the phase 'plan'. The later phases wait."""
    state["current_phase"] = "plan"
    for name in aisdlc.PHASES:
        state["phases"][name]["status"] = "pending"
        state["phases"][name]["approved_by"] = None
    for name in ["enrich", "research", "design", "qa-plan", "plan"]:
        state["phases"][name]["status"] = "approved"
        state["phases"][name]["approved_by"] = "demo-user"


def set_verify_red(state):
    """Put the task at the phase 'verify'. The gate of the verify phase is red."""
    state["current_phase"] = "verify"
    for name in aisdlc.PHASES:
        state["phases"][name]["status"] = "pending"
        state["phases"][name]["approved_by"] = None
    for name in ["enrich", "research", "design", "qa-plan", "plan"]:
        state["phases"][name]["status"] = "approved"
        state["phases"][name]["approved_by"] = "demo-user"
    state["phases"]["implement"]["status"] = "completed"
    state["phases"]["verify"]["status"] = "review_required"


def set_verify_green(state):
    """Put the task at the phase 'verify'. The gate of the verify phase is green."""
    set_verify_red(state)
    state["phases"]["verify"]["status"] = "in_progress"


def set_qa_plan(state):
    """Put the task at the phase 'qa-plan'. The phase runs."""
    state["current_phase"] = "qa-plan"
    for name in aisdlc.PHASES:
        state["phases"][name]["status"] = "pending"
        state["phases"][name]["approved_by"] = None
    for name in ["enrich", "research", "design"]:
        state["phases"][name]["status"] = "approved"
        state["phases"][name]["approved_by"] = "demo-user"
    state["phases"]["qa-plan"]["status"] = "in_progress"


def set_design(state):
    """Put the task at the phase 'design'. The phase 'research' is approved."""
    state["current_phase"] = "design"
    for name in aisdlc.PHASES:
        state["phases"][name]["status"] = "pending"
        state["phases"][name]["approved_by"] = None
    for name in ["enrich", "research"]:
        state["phases"][name]["status"] = "approved"
        state["phases"][name]["approved_by"] = "demo-user"


def set_research_red(state):
    """Put the task at the phase 'research'. The gate of the phase is red."""
    set_design(state)
    state["current_phase"] = "research"
    state["phases"]["research"]["status"] = "review_required"
    state["phases"]["research"]["approved_by"] = None


def set_research_exhausted(state):
    """Put the task at the phase 'research'. The phase used every attempt."""
    set_research_red(state)
    state["phases"]["research"]["attempts"] = aisdlc.MAX_ATTEMPTS


def read_attempts(task_dir, phase):
    """Return the number of the attempts of the phase."""
    state = json.loads((task_dir / "state.json").read_text(encoding="utf-8"))
    return ((state.get("phases") or {}).get(phase) or {}).get("attempts", 0)


RESET_COMMAND = "python aisdlc/scripts/advance-state.py {task} research in_progress --actor agent"


def set_plan_running(state):
    """Put the task at the phase 'plan'. The phase runs."""
    set_qa_plan(state)
    state["current_phase"] = "plan"
    state["phases"]["qa-plan"]["status"] = "completed"
    state["phases"]["plan"]["status"] = "in_progress"


def blockers_for(changes, target, remove=(), damage=(), template=(), content=None):
    """Return the blockers that the gate returns for the target phase."""
    task_dir = restore_task()
    write_state(task_dir, changes)

    for name in remove:
        path = task_dir / name
        if path.is_file():
            path.unlink()

    for name in damage:
        (task_dir / name).write_text("# The artifact is broken.\n", encoding="utf-8")

    for name in template:
        source = TEMP / "aisdlc" / "templates" / name
        (task_dir / name).write_text(
            source.read_text(encoding="utf-8").replace("<TASK-ID>", TASK),
            encoding="utf-8",
        )

    for name, text in (content or {}).items():
        (task_dir / name).write_text(text, encoding="utf-8")

    aisdlc.ROOT = TEMP
    aisdlc.TASKS_DIR = TEMP / "aisdlc" / "docs" / "tasks"
    previous = os.environ.get("CLAUDE_PROJECT_DIR")
    os.environ["CLAUDE_PROJECT_DIR"] = str(TEMP)
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            return gate.check_transition(TASK, target)
    finally:
        if previous:
            os.environ["CLAUDE_PROJECT_DIR"] = previous
        else:
            os.environ.pop("CLAUDE_PROJECT_DIR", None)


def find_bash():
    """Return the path of a shell that runs the hook. Return None when none exists."""
    probe = TEMP / "probe.sh"
    probe.write_text("set -euo pipefail\nexit 0\n", encoding="utf-8", newline="\n")

    candidates = []
    for name in ["bash", "sh"]:
        found = shutil.which(name)
        if found:
            candidates.append(found)

    program_files = os.environ.get("ProgramFiles", "C:/Program Files")
    for relative in ["Git/bin/bash.exe", "Git/usr/bin/bash.exe"]:
        candidate = Path(program_files) / relative
        if candidate.is_file():
            candidates.append(str(candidate))

    for candidate in candidates:
        try:
            result = subprocess.run([candidate, "probe.sh"], capture_output=True, cwd=str(TEMP))
        except OSError:
            continue
        if result.returncode == 0:
            return candidate

    return None


def run_write_hook(bash, path, content, tool="Write"):
    """Run the hook with a write on stdin. Return the exit code and the output."""
    payload = json.dumps(
        {
            "tool_name": tool,
            "tool_input": {"file_path": str(path), "content": content},
            "hook_event_name": "PreToolUse",
        }
    )
    environment = dict(os.environ)
    environment["CLAUDE_PLUGIN_ROOT"] = str(TEMP / "aisdlc")

    result = subprocess.run(
        [bash, "aisdlc/hooks/phase-gate.sh", "protect"],
        input=payload,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(TEMP),
        env=environment,
    )
    return result.returncode, result.stdout + result.stderr


def run_command_hook(bash, command):
    """Run the hook with a shell command on stdin. Return the exit code."""
    payload = json.dumps({"tool_name": "Bash", "tool_input": {"command": command}})
    environment = dict(os.environ)
    environment["CLAUDE_PLUGIN_ROOT"] = str(TEMP / "aisdlc")

    result = subprocess.run(
        [bash, "aisdlc/hooks/phase-gate.sh", "protect"],
        input=payload,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(TEMP),
        env=environment,
    )
    return result.returncode


def run_command_hook_output(bash, command, mode="default"):
    """Run the hook with a shell command on stdin. Return the code and the output."""
    payload = json.dumps(
        {
            "tool_name": "Bash",
            "tool_input": {"command": command},
            "permission_mode": mode,
            "hook_event_name": "PreToolUse",
            "tool_use_id": "call-1",
        }
    )
    environment = dict(os.environ)
    environment["CLAUDE_PLUGIN_ROOT"] = str(TEMP / "aisdlc")

    result = subprocess.run(
        [bash, "aisdlc/hooks/phase-gate.sh", "protect"],
        input=payload,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(TEMP),
        env=environment,
    )
    return result.returncode, result.stdout + result.stderr


def decision_of(output):
    """Return the decision of the hook that sits in the output. Return an empty dict."""
    for line in output.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            data = json.loads(line)
        except json.JSONDecodeError:
            continue
        return (data.get("hookSpecificOutput") or {}).get("permissionDecision", "")
    return ""


def run_hook(bash, path, relative=False):
    """Run the hook with the path on stdin. Return the exit code."""
    value = str(path.relative_to(TEMP)) if relative else str(path)
    payload = json.dumps({"tool_input": {"file_path": value}})
    environment = dict(os.environ)
    environment["CLAUDE_PLUGIN_ROOT"] = str(TEMP / "aisdlc")

    result = subprocess.run(
        [bash, "aisdlc/hooks/phase-gate.sh", "protect"],
        input=payload,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(TEMP),
        env=environment,
    )
    return result.returncode


def run_advance(args):
    """Run the script of the state on the temporary project. Return the code and the output."""
    environment = dict(os.environ)
    environment["CLAUDE_PROJECT_DIR"] = str(TEMP)
    result = subprocess.run(
        [sys.executable, str(SCRIPTS / "advance-state.py")] + list(args),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(TEMP),
        env=environment,
    )
    return result.returncode, result.stdout + result.stderr


def check_red_gate_blocks():
    """Check TC-62. The gate blocks the next phase when the predecessor failed."""
    errors = []
    blockers = blockers_for(set_research_red, "design")
    expected = "the phase 'research' produced an artifact that the gate rejected"
    if not any(expected in blocker for blocker in blockers):
        errors.append(
            f"TC-62: the gate returned the blockers {blockers}. The test expects the blocker '{expected}'"
        )
    return errors


def check_red_gate_names_the_phase():
    """Check TC-63. The gate names the phase that must change when the gate is red."""
    errors = []
    blockers = blockers_for(set_research_red, "design")
    expected = "Return to the phase 'research'"
    if not any(expected in blocker for blocker in blockers):
        errors.append(
            f"TC-63: the gate returned the blockers {blockers}. The test expects the blocker '{expected}'"
        )
    return errors


def check_red_gate_asks_the_user():
    """Check TC-64. The gate asks the user when the phase used every attempt."""
    errors = []
    blockers = blockers_for(set_research_exhausted, "design")
    expected = "The user must decide"
    if not any(expected in blocker for blocker in blockers):
        errors.append(
            f"TC-64: the gate returned the blockers {blockers}. The test expects the blocker '{expected}'"
        )
    return errors


def check_script_refuses_wrong_order():
    """Check TC-65. The script of the state refuses a move that breaks the order of the phases."""
    errors = []
    task_dir = restore_task()
    write_state(task_dir, set_design)
    code, output = run_advance([TASK, "enrich", "approved", "--approved-by", "demo-user"])
    expected = "does not follow the phase"
    if code != 1:
        errors.append(
            f"TC-65: the script returned the code {code}. The test expects the code 1. "
            f"The output holds '{output.strip()}'"
        )
    if expected not in output:
        errors.append(
            f"TC-65: the script reported '{output.strip()}'. The test expects the report '{expected}'"
        )
    return errors


def check_attempts_limit():
    """Check TC-66. The script refuses the attempt that passes the limit of the attempts."""
    errors = []
    task_dir = restore_task()
    write_state(task_dir, set_research_exhausted)
    code, output = run_advance([TASK, "research", "review_required", "--actor", "agent"])
    if code != 1:
        errors.append(
            f"TC-66: the script returned the code {code}. The test expects the code 1. "
            f"The output holds '{output.strip()}'"
        )
    if "The user must decide" not in output:
        errors.append(
            f"TC-66: the script reported '{output.strip()}'. "
            f"The test expects the report 'The user must decide'"
        )
    return errors


def check_attempts_reset():
    """Check TC-67. The reset of the counter lets the phase try again."""
    errors = []
    task_dir = restore_task()
    write_state(task_dir, set_research_exhausted)
    code, output = run_advance([TASK, "research", "in_progress", "--actor", "user"])
    attempts = read_attempts(task_dir, "research")
    if code != 0:
        errors.append(
            f"TC-67: the reset returned the code {code}. The test expects the code 0. "
            f"The output holds '{output.strip()}'"
        )
    if attempts != 0:
        errors.append(
            f"TC-67: the phase 'research' holds {attempts} attempts. "
            f"The test expects the counter 0 after the reset"
        )
    code, output = run_advance([TASK, "research", "review_required", "--actor", "agent"])
    if code != 0:
        errors.append(
            f"TC-67: the attempt after the reset returned the code {code}. "
            f"The test expects the code 0. The output holds '{output.strip()}'"
        )
    return errors


def check_hook_asks_for_the_reset():
    """Check TC-68. The hook asks the user when the command resets the attempts."""
    errors = []
    bash = find_bash()
    if bash is None:
        return ["TC-68: the platform holds no shell that runs the hook"]
    task_dir = restore_task()
    write_state(task_dir, set_research_exhausted)
    code, output = run_command_hook_output(bash, RESET_COMMAND.format(task=TASK))
    decision = decision_of(output)
    if decision != "ask":
        errors.append(
            f"TC-68: the hook returned the decision '{decision}'. The test expects the decision 'ask'"
        )
    return errors


def check_hook_denies_the_reset_without_a_user():
    """Check TC-69. The hook denies the reset of the attempts when the mode leaves no user."""
    errors = []
    bash = find_bash()
    if bash is None:
        return ["TC-69: the platform holds no shell that runs the hook"]
    task_dir = restore_task()
    write_state(task_dir, set_research_exhausted)
    code, output = run_command_hook_output(
        bash, RESET_COMMAND.format(task=TASK), mode="bypassPermissions"
    )
    decision = decision_of(output)
    if decision != "deny":
        errors.append(
            f"TC-69: the hook returned the decision '{decision}'. The test expects the decision 'deny'"
        )
    return errors


def check_content_guard_refuses_an_approval():
    """Check TC-71. The hook denies a write whose content holds the status 'approved'."""
    errors = []
    bash = find_bash()
    if bash is None:
        return ["TC-71: the platform holds no shell that runs the hook"]
    task_dir = restore_task()
    path = task_dir / "03-design.md"
    code, output = run_write_hook(bash, path, "---\nstatus: approved\n---\n")
    if code != 2:
        errors.append(
            f"TC-71: the hook returned the exit code {code} for a write with an approval. "
            f"The test expects the code 2"
        )
    if "the content approves an artifact" not in output:
        errors.append(
            f"TC-71: the hook reported '{output.strip()}'. "
            f"The test expects the report of the approval inside the content"
        )
    return errors


def check_content_guard_refuses_an_approver():
    """Check TC-72. The hook denies a write whose content holds the name of an approver."""
    errors = []
    bash = find_bash()
    if bash is None:
        return ["TC-72: the platform holds no shell that runs the hook"]
    task_dir = restore_task()
    path = task_dir / "03-design.md"
    code, output = run_write_hook(bash, path, "---\napproved_by: demo-user\n---\n")
    if code != 2:
        errors.append(
            f"TC-72: the hook returned the exit code {code} for a write with an approver. "
            f"The test expects the code 2"
        )
    if "the content approves an artifact" not in output:
        errors.append(
            f"TC-72: the hook reported '{output.strip()}'. "
            f"The test expects the report of the approval inside the content"
        )
    return errors


def check_content_guard_allows_a_draft():
    """Check TC-73. The hook allows a write whose content holds no approval."""
    errors = []
    bash = find_bash()
    if bash is None:
        return ["TC-73: the platform holds no shell that runs the hook"]
    task_dir = restore_task()
    path = task_dir / "03-design.md"
    code, output = run_write_hook(bash, path, "---\nstatus: draft\n---\n")
    if code != 0:
        errors.append(
            f"TC-73: the hook returned the exit code {code} for a write with a draft. "
            f"The test expects the code 0. The output holds '{output.strip()}'"
        )
    return errors


def check_owner_may_write_its_artifact():
    """Check TC-74. The hook allows the phase that owns an artifact to write it."""
    errors = []
    bash = find_bash()
    if bash is None:
        return ["TC-74: the platform holds no shell that runs the hook"]
    task_dir = restore_task()
    write_state(task_dir, set_qa_plan)
    path = task_dir / "04-qa-plan.md"
    code, output = run_write_hook(bash, path, "---\nstatus: draft\n---\n")
    if code != 0:
        errors.append(
            f"TC-74: the hook returned the exit code {code} for the owner of the artifact. "
            f"The test expects the code 0. The output holds '{output.strip()}'"
        )
    return errors


def check_other_phase_may_not_write_the_artifact():
    """Check TC-75. The hook denies the write of an artifact to another phase."""
    errors = []
    bash = find_bash()
    if bash is None:
        return ["TC-75: the platform holds no shell that runs the hook"]
    task_dir = restore_task()
    write_state(task_dir, set_design)
    path = task_dir / "04-qa-plan.md"
    code, output = run_write_hook(bash, path, "---\nstatus: draft\n---\n")
    if code != 2:
        errors.append(
            f"TC-75: the hook returned the exit code {code} for another phase. "
            f"The test expects the code 2. The output holds '{output.strip()}'"
        )
    return errors


def check_content_guard_allows_no_approver():
    """Check TC-76. The hook allows a write whose content holds the approver 'null'."""
    errors = []
    bash = find_bash()
    if bash is None:
        return ["TC-76: the platform holds no shell that runs the hook"]
    task_dir = restore_task()
    path = task_dir / "03-design.md"
    code, output = run_write_hook(bash, path, "---\napproved_by: null\n---\n")
    if code != 0:
        errors.append(
            f"TC-76: the hook returned the exit code {code} for a write with no approver. "
            f"The test expects the code 0. The output holds '{output.strip()}'"
        )
    return errors


def check_report_names_every_task():
    """Check TC-102. The report of the gate names the task and the status of every phase."""
    errors = []
    task_dir = restore_task()
    environment = dict(os.environ)
    environment["CLAUDE_PROJECT_DIR"] = str(TEMP)
    result = subprocess.run(
        [sys.executable, str(SCRIPTS / "phase-gate.py"), "report"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(TEMP),
        env=environment,
    )
    output = result.stdout + result.stderr
    shutil.rmtree(task_dir, ignore_errors=True)
    if result.returncode != 0:
        errors.append(
            f"TC-102: the report returned the code {result.returncode}. The test expects the code 0. "
            f"The output holds '{output.strip()}'"
        )
    if TASK not in output:
        errors.append(
            f"TC-102: the report printed '{output.strip()}'. The test expects the id of the task"
        )
    for phase in ["enrich", "research", "design", "plan", "implement", "verify"]:
        if phase not in output:
            errors.append(
                f"TC-102: the report printed '{output.strip()}'. The test expects the phase '{phase}'"
            )
    return errors


def check_attempts_count():
    """Check TC-70. The script counts the attempt of a failed phase."""
    errors = []
    task_dir = restore_task()
    write_state(task_dir, set_research_red)
    code, output = run_advance([TASK, "research", "review_required", "--actor", "agent"])
    attempts = read_attempts(task_dir, "research")
    if code != 0:
        errors.append(
            f"TC-70: the script returned the code {code}. The test expects the code 0. "
            f"The output holds '{output.strip()}'"
        )
    if attempts != 1:
        errors.append(
            f"TC-70: the phase 'research' holds {attempts} attempts. "
            f"The test expects the counter 1 after the first failure"
        )
    code, output = run_advance([TASK, "research", "completed", "--actor", "agent"])
    attempts = read_attempts(task_dir, "research")
    if code != 0:
        errors.append(
            f"TC-70: the close returned the code {code}. The test expects the code 0. "
            f"The output holds '{output.strip()}'"
        )
    if attempts != 1:
        errors.append(
            f"TC-70: the phase 'research' holds {attempts} attempts. "
            f"The test expects the counter 1 after the close of the phase"
        )
    return errors


def check_allow():
    """Check TC-01. The gate allows the next phase."""
    errors = []
    blockers = blockers_for(set_early, "research", remove=["01-questions.md", "02-research.md"])
    if blockers:
        errors.append(f"TC-01: the gate returned the blockers {blockers}. The test expects no blocker")
    return errors


def check_pending_predecessor():
    """Check TC-02. The gate blocks a phase whose predecessor waits."""
    errors = []
    blockers = blockers_for(set_pending_enrich, "research", remove=["01-questions.md", "02-research.md"])
    expected = "the phase 'enrich' has the status 'pending'"
    if not any(expected in blocker for blocker in blockers):
        errors.append(f"TC-02: the gate returned the blockers {blockers}. The test expects the blocker '{expected}'")
    return errors


def check_skipped_phase():
    """Check TC-03. The gate blocks a phase that skips another phase."""
    errors = []
    blockers = blockers_for(set_early, "plan", remove=["01-questions.md", "02-research.md"])
    expected = "the phase 'plan' does not follow the phase 'enrich'"
    if not any(expected in blocker for blocker in blockers):
        errors.append(f"TC-03: the gate returned the blockers {blockers}. The test expects the blocker '{expected}'")
    return errors


def check_failed_validator():
    """Check TC-04. The gate blocks a task with a broken artifact."""
    errors = []
    blockers = blockers_for(set_plan, "implement", damage=["05-outline.md"])
    expected = "the validators failed"
    if not any(expected in blocker for blocker in blockers):
        errors.append(f"TC-04: the gate returned the blockers {blockers}. The test expects the blocker '{expected}'")
    return errors


def check_return():
    """Check TC-06. The task returns to the phase that must change when the gate is red."""
    errors = []
    blockers = blockers_for(set_verify_red, "implement")
    if blockers:
        errors.append(f"TC-06: the gate returned the blockers {blockers}. The test expects no blocker")

    blockers = blockers_for(set_verify_green, "implement")
    expected = "does not follow"
    if not any(expected in blocker for blocker in blockers):
        errors.append(f"TC-06: the gate returned the blockers {blockers}. The test expects the blocker '{expected}'")
    return errors


def check_protection():
    """Check TC-05. The hook blocks the edit of a protected path."""
    errors = []
    bash = find_bash()
    if bash is None:
        return ["TC-05: the platform holds no shell that runs the hook"]

    code = run_hook(bash, TEMP / "aisdlc" / "skills" / "route" / "SKILL.md")
    if code != 2:
        errors.append(f"TC-05: the hook returned the exit code {code} for a protected path. The test expects the code 2")

    code = run_hook(bash, TEMP / "aisdlc" / "skills" / "route" / "SKILL.md", relative=True)
    if code != 2:
        errors.append(f"TC-05: the hook returned the exit code {code} for a relative path. The test expects the code 2")

    code = run_hook(bash, TEMP / "aisdlc" / "templates" / "00-enrich.md")
    if code != 2:
        errors.append(f"TC-05: the hook returned the exit code {code} for a template. The test expects the code 2")

    code = run_hook(bash, TEMP / "aisdlc" / "templates" / "00-enrich.md", relative=True)
    if code != 2:
        errors.append(
            f"TC-05: the hook returned the exit code {code} for a relative path of a template. "
            "The test expects the code 2"
        )

    code = run_command_hook(bash, "echo test >> aisdlc/templates/00-enrich.md")
    if code != 2:
        errors.append(f"TC-05: the hook returned the exit code {code} for a shell write. The test expects the code 2")

    code = run_command_hook(bash, "echo test >> aisdlc/skills/route/SKILL.md")
    if code != 2:
        errors.append(f"TC-05: the hook returned the exit code {code} for a shell write. The test expects the code 2")

    code = run_command_hook(bash, "python -c \"open('aisdlc/skills/route/SKILL.md','a').write('x')\"")
    if code != 2:
        errors.append(f"TC-05: the hook returned the exit code {code} for a hidden write. The test expects the code 2")

    code = run_command_hook(
        bash,
        "python -c \"from pathlib import Path; Path('aisdlc/skills/route/SKILL.md').write_text('x')\"",
    )
    if code != 2:
        errors.append(
            f"TC-05: the hook returned the exit code {code} for a write through a path object. "
            "The test expects the code 2"
        )

    code = run_command_hook(
        bash,
        "python -c \"from pathlib import Path; p = Path('aisdlc/skills/route/SKILL.md'); p.write_text('x')\"",
    )
    if code != 2:
        errors.append(
            f"TC-05: the hook returned the exit code {code} for a write through a path variable. "
            "The test expects the code 2"
        )

    code = run_command_hook(
        bash, "python -c \"from pathlib import Path; Path('/tmp/out.txt').write_text('x')\""
    )
    if code != 0:
        errors.append(
            f"TC-05: the hook returned the exit code {code} for a write to an ordinary path. "
            "The test expects the code 0"
        )

    code = run_command_hook(bash, "cat aisdlc/skills/route/SKILL.md | grep test > /tmp/out.txt")
    if code != 0:
        errors.append(f"TC-05: the hook returned the exit code {code} for a read of a protected file. The test expects the code 0")

    code = run_command_hook(bash, "cp aisdlc/skills/route/SKILL.md /tmp/out.md")
    if code != 0:
        errors.append(f"TC-05: the hook returned the exit code {code} for a copy of a protected file. The test expects the code 0")

    code = run_command_hook(bash, "cp /tmp/in.md aisdlc/skills/route/SKILL.md")
    if code != 2:
        errors.append(f"TC-05: the hook returned the exit code {code} for a copy onto a protected file. The test expects the code 2")

    code = run_hook(bash, TEMP / "docs" / "notes.md")
    if code != 0:
        errors.append(f"TC-05: the hook returned the exit code {code} for a normal path. The test expects the code 0")

    return errors


def check_missing_artifact():
    """Check TC-19. The gate blocks when the artifact of a phase before it is missing."""
    errors = []
    blockers = blockers_for(set_plan_running, "plan", remove=["04-qa-plan.md"])
    expected = "the file '04-qa-plan.md' of the phase 'qa-plan' is missing"
    if not any(expected in blocker for blocker in blockers):
        errors.append(
            f"TC-19: the gate returned the blockers {blockers}. "
            f"The test expects the blocker '{expected}'"
        )
    return errors


def check_present_artifact():
    """Check TC-20. The gate passes when the artifact of every phase before it exists."""
    errors = []
    blockers = blockers_for(set_plan_running, "plan")
    if blockers:
        errors.append(
            f"TC-20: the gate returned the blockers {blockers}. The test expects no blocker"
        )
    return errors


def check_skipped_check():
    """Check TC-22. The gate blocks when a validator skipped the check of a phase before it."""
    errors = []
    blockers = blockers_for(set_qa_plan, "plan", remove=["04-qa-plan.md"])
    expected = "the check of the phase 'qa-plan' did not run"
    if not any(expected in blocker for blocker in blockers):
        errors.append(
            f"TC-22: the gate returned the blockers {blockers}. "
            f"The test expects the blocker '{expected}'"
        )
    return errors


def check_later_skip():
    """Check TC-23. The gate passes when a validator skipped the check of a later phase."""
    errors = []
    blockers = blockers_for(set_plan_running, "plan", remove=["06-implement.md"])
    if blockers:
        errors.append(
            f"TC-23: the gate returned the blockers {blockers}. The test expects no blocker"
        )
    return errors


def check_template_artifact():
    """Check TC-24. The gate blocks a phase whose predecessor holds a template.

    The gate passes when the predecessor wrote its artifact.
    """
    errors = []
    remove = ["01-questions.md", "02-research.md"]
    blockers = blockers_for(set_early, "research", remove=remove, template=["00-enrich.md"])
    expected = "holds a template"
    if not any(expected in blocker for blocker in blockers):
        errors.append(
            f"TC-24: the gate returned the blockers {blockers}. "
            f"The test expects the blocker '{expected}'"
        )

    blockers = blockers_for(set_early, "research", remove=remove)
    if blockers:
        errors.append(
            f"TC-24: the gate returned the blockers {blockers} when the predecessor wrote its artifact. "
            "The test expects no blocker"
        )
    return errors


def check_research_blindness():
    """Check that the gate blocks a design whose report holds a proposal."""
    errors = []
    header = fixture.build_header(
        "research", TASK, ["00-context.md", "00-enrich.md"], "approved", fixture.APPROVER
    )
    body = """# Research

## Executive summary

The framework runs the phases of a task.

## Repository map

- `aisdlc/scripts/` holds the validators.

## Conventions

- The developer should call the script `advance-state.py`.

## End-to-end trace

1. The skill reads the state of the task.

## Facts

- The module `aisdlc.py` holds the phase order (`aisdlc/scripts/aisdlc.py:71`).

## Constraints

- The scripts find the root of the project at runtime.

## Risks

- The fixture depends on the layout of the repository.
"""
    blockers = blockers_for(
        set_design, "design", content={"02-research.md": header + body}
    )
    expected = "proposal"
    if not any(expected in blocker for blocker in blockers):
        errors.append(
            f"the gate returned the blockers {blockers}. "
            f"The test expects the blocker '{expected}'"
        )
    return errors


def check_research_source_outside_the_project():
    """Check that the gate blocks a design whose report holds a source outside the project."""
    errors = []
    header = fixture.build_header(
        "research", TASK, ["00-context.md", "00-enrich.md"], "approved", fixture.APPROVER
    )
    body = """# Research

## Executive summary

The framework runs the phases of a task.

## Repository map

- `aisdlc/scripts/` holds the validators.

## Conventions

- The scripts use the standard library only.

## End-to-end trace

1. The skill reads the state of the task.

## Facts

- The module `aisdlc.py` holds the phase order (`aisdlc/scripts/aisdlc.py:71`).
- The source sits outside the project (`C:/Windows/System32/drivers/etc/hosts:1`).

## Constraints

- The scripts find the root of the project at runtime.

## Risks

- The fixture depends on the layout of the repository.
"""
    blockers = blockers_for(
        set_design, "design", content={"02-research.md": header + body}
    )
    expected = "outside the project"
    if not any(expected in blocker for blocker in blockers):
        errors.append(
            f"the gate returned the blockers {blockers}. "
            f"The test expects the blocker '{expected}'"
        )
    return errors


def check_research_sections():
    """Check that the gate blocks a design whose report misses a section of the contract."""
    errors = []
    header = fixture.build_header(
        "research", TASK, ["00-context.md", "00-enrich.md"], "approved", fixture.APPROVER
    )
    body = """# Research

## Executive summary

The framework runs the phases of a task.

## Conventions

- The scripts use the standard library only.

## End-to-end trace

1. The skill reads the state of the task.

## Facts

- The module `aisdlc.py` holds the phase order (`aisdlc/scripts/aisdlc.py:71`).

## Constraints

- The scripts find the root of the project at runtime.

## Risks

- The fixture depends on the layout of the repository.
"""
    blockers = blockers_for(
        set_design, "design", content={"02-research.md": header + body}
    )
    expected = "lacks '## Repository map'"
    if not any(expected in blocker for blocker in blockers):
        errors.append(
            f"the gate returned the blockers {blockers}. "
            f"The test expects the blocker '{expected}'"
        )
    return errors


def check_stale_marker():
    """Check that the validator fails the artifact of a phase that kept the marker of the template."""
    errors = []
    header = fixture.build_header(
        "research", TASK, ["00-context.md", "00-enrich.md"], "approved", fixture.APPROVER
    )
    body = "<!-- aisdlc:template -->\n\n## Questions\n\n- What holds the state of the task?\n"
    blockers = blockers_for(set_design, "design", content={"01-questions.md": header + body})
    expected = "holds the marker of the template"
    if not any(expected in blocker for blocker in blockers):
        errors.append(
            f"the gate returned the blockers {blockers}. "
            f"The test expects the blocker '{expected}'"
        )
    return errors


def check_untouched_template():
    """Check that the validator accepts the artifact of a phase that runs while the file holds the template.

    The phase wrote nothing. The marker of the template stays in the file.
    """
    errors = []
    blockers = blockers_for(set_plan_running, "implement", template=["05-outline.md", "06-plan.md"])
    expected = "holds the marker of the template"
    if any(expected in blocker for blocker in blockers):
        errors.append(
            f"the gate returned the blockers {blockers}. "
            f"The test expects no blocker that says '{expected}'"
        )
    return errors


def main():
    global TEMP, PRISTINE

    temp, pristine = prepare()

    TEMP = temp
    PRISTINE = pristine

    code = runner.run(
        "test-phase-gate",
        [
            check_allow,
            check_missing_artifact,
            check_present_artifact,
            check_skipped_check,
            check_later_skip,
            check_pending_predecessor,
            check_skipped_phase,
            check_failed_validator,
            check_return,
            check_protection,
            check_template_artifact,
            check_stale_marker,
            check_untouched_template,
            check_research_blindness,
            check_research_source_outside_the_project,
            check_research_sections,
            check_red_gate_blocks,
            check_red_gate_names_the_phase,
            check_red_gate_asks_the_user,
            check_script_refuses_wrong_order,
            check_attempts_limit,
            check_attempts_reset,
            check_hook_asks_for_the_reset,
            check_hook_denies_the_reset_without_a_user,
            check_attempts_count,
            check_content_guard_refuses_an_approval,
            check_content_guard_refuses_an_approver,
            check_content_guard_allows_a_draft,
            check_owner_may_write_its_artifact,
            check_other_phase_may_not_write_the_artifact,
            check_content_guard_allows_no_approver,
            check_report_names_every_task,
        ],
        CASES,
    )

    shutil.rmtree(temp, ignore_errors=True)
    return code


if __name__ == "__main__":
    sys.exit(main())
