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

CASES = 16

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
        ],
        CASES,
    )

    shutil.rmtree(temp, ignore_errors=True)
    return code


if __name__ == "__main__":
    sys.exit(main())
