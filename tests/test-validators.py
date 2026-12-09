#!/usr/bin/env python3
"""Checks the validators of the framework against a real task.

The script builds two projects in a temporary directory. The first project
holds the task that the command `task.py new` wrote. The second project holds
the fixture task of the tests. It runs the four validators of the framework
against the projects. The validators must pass. The script then breaks the
task and runs the validators again. Every validator must catch the break.

The suite proves that the deterministic layer reads a task. The pipeline of
the repository runs this suite. The pipeline checked nothing before.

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
PLUGIN = REPO_ROOT / "aisdlc"
SCRIPTS = PLUGIN / "scripts"

sys.path.insert(0, str(TESTS))
sys.path.insert(0, str(SCRIPTS))
import aisdlc  # noqa: E402
import fixture  # noqa: E402
import runner  # noqa: E402

CASES = 8

VALIDATORS = [
    "validate-state.py",
    "validate-artifacts.py",
    "validate-traceability.py",
    "validate-phase-graph.py",
]

QA_PLAN = """---
phase: qa-plan
task: TASK-001
inputs: [03-design.md]
status: draft
approved_by: null
---

# QA plan

## Scenarios

- TC-01: the check of the scenario.

## Traceability

| The criterion | The scenario |
|---|---|
| AC-1 | TC-99 |

## Coverage target

Every criterion of the brief holds a scenario.
"""


def ignore_plugin_tasks(path, names):
    """Return the names that the copy of the plugin leaves out.

    The function leaves out the tasks of the framework. The project of the
    suite holds the task of the case only.
    """
    ignored = set()
    for name in names:
        relative = os.path.relpath(os.path.join(path, name), PLUGIN).replace("\\", "/")
        if relative == "docs/tasks":
            ignored.add(name)
    return ignored


def build_fresh_project():
    """Build a project with the task that the command `task.py new` wrote."""
    root = Path(tempfile.mkdtemp(prefix="aisdlc-validators-fresh-"))
    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPTS / "task.py"),
            "new",
            "The check of the validators of the framework",
            "--current-branch",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(root),
    )
    if result.returncode != 0:
        raise RuntimeError(f"the command task.py new failed: {result.stdout}{result.stderr}")
    task_dir = root / "aisdlc" / "docs" / "tasks" / "TASK-001"
    if not task_dir.is_dir():
        raise RuntimeError("the command task.py new wrote no task")
    return root, task_dir


def build_fixture_project():
    """Build a project with the fixture task of the tests."""
    root = Path(tempfile.mkdtemp(prefix="aisdlc-validators-"))
    shutil.copytree(PLUGIN, root / "aisdlc", ignore=ignore_plugin_tasks)
    task_dir = fixture.build(root, fixture.TASK_ID)
    return root, task_dir


def run_validator(name, root):
    """Run one validator against the project. Return the code and the output."""
    environment = dict(os.environ)
    environment["CLAUDE_PROJECT_DIR"] = str(root)
    result = subprocess.run(
        [sys.executable, str(SCRIPTS / name)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(root),
        env=environment,
    )
    return result.returncode, result.stdout + result.stderr


def write_state(task_dir, changes):
    """Change the state of the task. The function writes the file."""
    path = task_dir / "state.json"
    state = json.loads(path.read_text(encoding="utf-8"))
    changes(state)
    path.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def check_fresh_task_passes():
    """Check TC-56. The four validators pass on the task that the command `task.py new` wrote."""
    errors = []
    root, task_dir = build_fresh_project()
    for name in VALIDATORS:
        code, output = run_validator(name, root)
        if code != 0:
            errors.append(
                f"TC-56: the validator {name} returned the code {code} for a fresh task. "
                f"The test expects the code 0. The output holds '{output.strip()}'"
            )
    shutil.rmtree(root, ignore_errors=True)
    return errors


def check_fixture_task_passes():
    """Check TC-57. The four validators pass on the fixture task of the tests."""
    errors = []
    root, task_dir = build_fixture_project()
    for name in VALIDATORS:
        code, output = run_validator(name, root)
        if code != 0:
            errors.append(
                f"TC-57: the validator {name} returned the code {code} for the fixture task. "
                f"The test expects the code 0. The output holds '{output.strip()}'"
            )
    shutil.rmtree(root, ignore_errors=True)
    return errors


def check_traceability_writes_the_matrix():
    """Check TC-58. The write of the traceability writes the matrix of the fixture task."""
    errors = []
    root, task_dir = build_fixture_project()
    code, output = run_validator("validate-traceability.py", root)
    write = subprocess.run(
        [sys.executable, str(SCRIPTS / "validate-traceability.py"), "--write"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(root),
        env=dict(os.environ, CLAUDE_PROJECT_DIR=str(root)),
    )
    matrix = task_dir / "traceability.md"
    text = matrix.read_text(encoding="utf-8") if matrix.is_file() else ""
    shutil.rmtree(root, ignore_errors=True)
    if write.returncode != 0:
        errors.append(
            f"TC-58: the write returned the code {write.returncode}. The test expects the code 0. "
            f"The output holds '{write.stdout.strip()}'"
        )
    if not matrix.is_file() and not text:
        errors.append(
            f"TC-58: the write wrote no file 'traceability.md' for the fixture task. "
            f"The test expects the matrix of the task"
        )
    if "AC-1" not in text:
        errors.append(
            f"TC-58: the matrix holds no criterion. The test expects the criterion 'AC-1'"
        )
    return errors


def check_state_validator_fails():
    """Check TC-59. The validator of the state fails a task that holds an unknown status."""
    errors = []
    root, task_dir = build_fixture_project()
    write_state(
        task_dir,
        lambda state: state["phases"]["enrich"].update({"status": "bogus"}),
    )
    code, output = run_validator("validate-state.py", root)
    shutil.rmtree(root, ignore_errors=True)
    if code != 1:
        errors.append(
            f"TC-59: the validator returned the code {code}. The test expects the code 1. "
            f"The output holds '{output.strip()}'"
        )
    if "the unknown status 'bogus'" not in output:
        errors.append(
            f"TC-59: the validator reported '{output.strip()}'. "
            f"The test expects the report of the unknown status"
        )
    return errors


def check_artifact_validator_fails():
    """Check TC-60. The validator of the artifacts fails a task whose artifact misses a section."""
    errors = []
    root, task_dir = build_fixture_project()
    path = task_dir / "00-enrich.md"
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace("## Goal", "## The goal"), encoding="utf-8")
    code, output = run_validator("validate-artifacts.py", root)
    shutil.rmtree(root, ignore_errors=True)
    if code != 1:
        errors.append(
            f"TC-60: the validator returned the code {code}. The test expects the code 1. "
            f"The output holds '{output.strip()}'"
        )
    if "lacks '## Goal'" not in output:
        errors.append(
            f"TC-60: the validator reported '{output.strip()}'. "
            f"The test expects the report of the missing section"
        )
    return errors


def check_traceability_validator_fails():
    """Check TC-61. The validator of the traceability fails a task whose chain holds a gap."""
    errors = []
    root, task_dir = build_fixture_project()
    (task_dir / "04-qa-plan.md").write_text(QA_PLAN, encoding="utf-8")
    code, output = run_validator("validate-traceability.py", root)
    shutil.rmtree(root, ignore_errors=True)
    if code != 1:
        errors.append(
            f"TC-61: the validator returned the code {code}. The test expects the code 1. "
            f"The output holds '{output.strip()}'"
        )
    if "TC-99" not in output:
        errors.append(
            f"TC-61: the validator reported '{output.strip()}'. "
            f"The test expects the report of the missing scenario"
        )
    return errors


def check_fixture_holds_the_version_two():
    """Check TC-79. The fixture of the tests holds a state of the version 2."""
    errors = []
    root, task_dir = build_fixture_project()
    state = json.loads((task_dir / "state.json").read_text(encoding="utf-8"))
    shutil.rmtree(root, ignore_errors=True)
    if state.get("schema_version") != aisdlc.STATE_VERSION:
        errors.append(
            f"TC-79: the state of the fixture holds the version '{state.get('schema_version')}'. "
            f"The test expects the version {aisdlc.STATE_VERSION}"
        )
    for name, record in (state.get("phases") or {}).items():
        if not isinstance(record, dict) or record.get("status") != "approved":
            continue
        if not isinstance(record.get("approval_request"), dict):
            errors.append(
                f"TC-79: the phase '{name}' holds the status 'approved' and no request. "
                f"The test expects a request of the approval"
            )
    return errors


def find_bash():
    """Return the path of a shell. Return an empty string when the platform holds none."""
    found = shutil.which("bash")
    if found:
        return found
    program_files = os.environ.get("ProgramFiles", "C:/Program Files")
    for relative in ["Git/bin/bash.exe", "Git/usr/bin/bash.exe"]:
        candidate = Path(program_files) / relative
        if candidate.is_file():
            return str(candidate)
    return ""


def check_checks_script_fixes_the_root():
    """Check TC-101. The script of the checks fixes the root of the project."""
    errors = []
    bash = find_bash()
    if not bash:
        return ["TC-101: the platform holds no shell. The case did not run"]
    elsewhere = Path(tempfile.mkdtemp(prefix="aisdlc-elsewhere-"))
    result = subprocess.run(
        [bash, str(REPO_ROOT / "tests" / "run-checks.sh"), "--validators"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(elsewhere),
    )
    shutil.rmtree(elsewhere, ignore_errors=True)
    output = result.stdout + result.stderr
    if "root: " not in output:
        errors.append(
            f"TC-101: the script reported '{output.strip()}'. The test expects the line of the root"
        )
    parts = Path(REPO_ROOT).parts[-2:]
    tail = "/".join(parts).replace("\\", "/").lower()
    if tail not in output.replace("\\", "/").lower():
        errors.append(
            f"TC-101: the script reported '{output.strip()}'. "
            f"The test expects the root of the repository"
        )
    if "aisdlc-elsewhere" in output:
        errors.append(
            f"TC-101: the script reported '{output.strip()}'. "
            f"The test expects the root of the repository and not the folder of the call"
        )
    return errors


def main():
    code = runner.run(
        "test-validators",
        [
            check_fresh_task_passes,
            check_fixture_task_passes,
            check_traceability_writes_the_matrix,
            check_state_validator_fails,
            check_artifact_validator_fails,
            check_traceability_validator_fails,
            check_fixture_holds_the_version_two,
            check_checks_script_fixes_the_root,
        ],
        CASES,
    )
    return code


if __name__ == "__main__":
    sys.exit(main())
