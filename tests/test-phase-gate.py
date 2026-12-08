#!/usr/bin/env python3
"""Checks the phase gate against the scenarios of the QA plan.

The script holds the cases TC-01 to TC-06, TC-11 to TC-14, and TC-19 to TC-23 of the fixture task.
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

TASK = fixture.TASK_ID

spec = importlib.util.spec_from_file_location("phase_gate", SCRIPTS / "phase-gate.py")
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)

spec = importlib.util.spec_from_file_location("advance_state", SCRIPTS / "advance-state.py")
advance = importlib.util.module_from_spec(spec)
spec.loader.exec_module(advance)

TEMP = None
PRISTINE = None

SKIP_NAMES = {".git", ".worktrees", "__pycache__"}
SKIP_PATHS = {".claude/aisdlc", ".claude/aisdlc-dev-mode", "docs/tasks"}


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
    tasks_dir = temp / "docs" / "tasks"
    for task_dir in tasks_dir.iterdir():
        if task_dir.name != TASK:
            shutil.rmtree(task_dir, ignore_errors=True)


def restore_task():
    """Copy the fixture task back. Return the path of the task."""
    task_dir = TEMP / "docs" / "tasks" / TASK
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


def set_plan_running(state):
    """Put the task at the phase 'plan'. The phase runs."""
    set_qa_plan(state)
    state["current_phase"] = "plan"
    state["phases"]["qa-plan"]["status"] = "completed"
    state["phases"]["plan"]["status"] = "in_progress"


def blockers_for(changes, target, remove=(), damage=()):
    """Return the blockers that the gate returns for the target phase."""
    task_dir = restore_task()
    write_state(task_dir, changes)

    for name in remove:
        path = task_dir / name
        if path.is_file():
            path.unlink()

    for name in damage:
        (task_dir / name).write_text("# The artifact is broken.\n", encoding="utf-8")

    aisdlc.ROOT = TEMP
    aisdlc.TASKS_DIR = TEMP / "docs" / "tasks"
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


def write_map(state):
    """Write the map of the paths of the temporary project. Return the path.

    The state 'confirmed' holds rows and no marker. The state 'template' holds
    the marker of the template. The state 'missing' removes the file.
    """
    path = TEMP / aisdlc.DOMAIN_MAP_PATH
    if state == "missing":
        if path.is_file():
            path.unlink()
        return path
    if state == "template":
        text = f"{aisdlc.DOMAIN_MAP_MARKER}\n{fixture.DOMAIN_MAP}"
    else:
        text = fixture.DOMAIN_MAP
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def check_map_template():
    """Check TC-12. The gate blocks a phase while the map holds the marker."""
    errors = []
    write_map("template")
    blockers = blockers_for(set_early, "research", remove=["01-questions.md", "02-research.md"])
    expected = "the map of the paths holds the marker of the template"
    if not any(expected in blocker for blocker in blockers):
        errors.append(f"TC-12: the gate returned the blockers {blockers}. The test expects the blocker '{expected}'")
    write_map("confirmed")
    return errors


def check_map_missing():
    """Check TC-11. The gate blocks a phase while the map of the project misses."""
    errors = []
    write_map("missing")
    blockers = blockers_for(set_early, "research", remove=["01-questions.md", "02-research.md"])
    expected = (
        "the map of the paths is missing. "
        "The phase route prepares the project and the user confirms the classes of the paths "
        f"in '{aisdlc.DOMAIN_MAP_PATH}'"
    )
    if not any(expected in blocker for blocker in blockers):
        errors.append(f"TC-11: the gate returned the blockers {blockers}. The test expects the blocker '{expected}'")
    write_map("confirmed")
    return errors


def check_route_without_map():
    """Check TC-13. The gate lets the phase route start while the map misses."""
    errors = []
    write_map("missing")
    blockers = blockers_for(set_early, "route")
    if any("map of the paths" in blocker for blocker in blockers):
        errors.append(f"TC-13: the gate returned the blockers {blockers}. The test expects no blocker about the map")
    write_map("confirmed")
    return errors


def check_map_confirmed():
    """Check TC-14. The gate passes a phase while the map describes the project."""
    errors = []
    write_map("confirmed")
    blockers = blockers_for(set_early, "research", remove=["01-questions.md", "02-research.md"])
    if blockers:
        errors.append(f"TC-14: the gate returned the blockers {blockers}. The test expects no blocker")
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


def main():
    global TEMP, PRISTINE

    temp, pristine = prepare()

    TEMP = temp
    PRISTINE = pristine

    errors = []
    for check in [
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
        check_map_template,
        check_map_missing,
        check_route_without_map,
        check_map_confirmed,
    ]:
        errors.extend(check())

    shutil.rmtree(temp, ignore_errors=True)

    for error in errors:
        print(f"ERROR: {error}")

    if errors:
        print(f"test-phase-gate: FAILED ({len(errors)} errors)")
        return 1

    print("test-phase-gate: OK (14 cases)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
