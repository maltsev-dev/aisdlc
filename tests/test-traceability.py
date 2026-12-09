#!/usr/bin/env python3
"""Checks the traceability validator against a task without a QA plan.

The script holds the cases TC-01 to TC-03 and TC-21 of the fixture task.
It builds the fixture task in a temporary directory.
It runs the validator on the copy.
It reads the exit code and the output of the validator.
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
VALIDATOR = SCRIPTS / "validate-traceability.py"

sys.path.insert(0, str(TESTS))
import fixture  # noqa: E402
import runner  # noqa: E402

TASK = fixture.TASK_ID

CASES = 5


def build_task(changes=None):
    """Build the fixture task in a temporary directory. Return the root and the task."""
    temp = Path(tempfile.mkdtemp(prefix="aisdlc-test-"))
    task_dir = fixture.build(temp, TASK)
    state = json.loads((task_dir / "state.json").read_text(encoding="utf-8"))
    if changes:
        changes(state, task_dir)
    (task_dir / "state.json").write_text(
        json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return temp, task_dir


def skip_qa_plan(state, task_dir):
    """Mark the phase 'qa-plan' as skipped. Remove its artifact."""
    state["routing"]["phases"] = [name for name in state["routing"]["phases"] if name != "qa-plan"]
    state["routing"]["skipped_phases"] = ["qa-plan"]
    state["phases"]["qa-plan"]["status"] = "skipped"
    state["phases"]["qa-plan"]["artifact"] = None
    path = task_dir / "04-qa-plan.md"
    if path.is_file():
        path.unlink()


def rename_requirement(state, task_dir):
    """Change the requirement of the enrich artifact. The plan keeps the old id."""
    path = task_dir / "00-enrich.md"
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace("REQ-001", "REQ-002"), encoding="utf-8")


def drop_qa_row(state, task_dir):
    """Remove the row of the criterion from the traceability table of the QA plan."""
    path = task_dir / "04-qa-plan.md"
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    kept = [line for line in lines if not line.startswith("| AC-1 |")]
    path.write_text("".join(kept), encoding="utf-8")


def drop_qa_file(state, task_dir):
    """Remove the file of the QA plan. The routing keeps the phase."""
    path = task_dir / "04-qa-plan.md"
    if path.is_file():
        path.unlink()


def run_validator(temp, write=False):
    """Run the validator on the temporary project. Return the code and the output."""
    environment = dict(os.environ)
    environment["CLAUDE_PROJECT_DIR"] = str(temp)
    command = [sys.executable, str(VALIDATOR)]
    if write:
        command.append("--write")
    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(temp),
        env=environment,
    )
    return result.returncode, result.stdout + result.stderr


def check_no_qa_plan():
    """Check TC-01. The validator accepts a task without a QA plan."""
    errors = []
    temp, _ = build_task(skip_qa_plan)
    code, output = run_validator(temp)
    shutil.rmtree(temp, ignore_errors=True)
    if code != 0:
        errors.append(
            f"TC-01: the validator returned the code {code} for a task without a QA plan. "
            f"The test expects the code 0. The output holds '{output.strip()}'"
        )
    return errors


def check_requirement_without_qa_plan():
    """Check TC-02. The validator checks the requirements of a task without a QA plan."""
    errors = []
    temp, _ = build_task(skip_qa_plan)
    rename_requirement(None, temp / "aisdlc" / "docs" / "tasks" / TASK)
    code, output = run_validator(temp)
    shutil.rmtree(temp, ignore_errors=True)
    if code == 0:
        errors.append("TC-02: the validator returned the code 0 for a plan that covers no requirement")
    if "the plan does not cover REQ-002" not in output:
        errors.append(
            f"TC-02: the validator reported '{output.strip()}'. "
            f"The test expects the report 'the plan does not cover REQ-002'"
        )
    return errors


def check_qa_plan_coverage():
    """Check TC-03. The validator still checks the QA plan of a task that has one."""
    errors = []
    temp, _ = build_task(drop_qa_row)
    code, output = run_validator(temp)
    shutil.rmtree(temp, ignore_errors=True)
    if code == 0:
        errors.append("TC-03: the validator returned the code 0 for a QA plan that covers no criterion")
    if "the QA plan does not cover AC-1" not in output:
        errors.append(
            f"TC-03: the validator reported '{output.strip()}'. "
            f"The test expects the report 'the QA plan does not cover AC-1'"
        )
    return errors


def check_skipped():
    """Check TC-21. The validator names the check that it skipped."""
    errors = []
    temp, _ = build_task(drop_qa_file)
    code, output = run_validator(temp)
    shutil.rmtree(temp, ignore_errors=True)
    if "qa-plan - the file 04-qa-plan.md is missing" not in output:
        errors.append(
            f"TC-21: the validator reported '{output.strip()}'. "
            f"The test expects the line 'SKIPPED: TASK-001 qa-plan - the file 04-qa-plan.md is missing'"
        )
    return errors


def check_write_matrix():
    """Check TC-22. The validator writes the matrix of the task with the flag --write."""
    errors = []
    temp, task_dir = build_task()
    code, output = run_validator(temp, write=True)
    matrix = task_dir / "traceability.md"
    if not matrix.is_file():
        errors.append(
            f"TC-22: the validator with --write wrote no file 'traceability.md'. "
            f"The output holds '{output.strip()}'"
        )
    else:
        text = matrix.read_text(encoding="utf-8")
        if "| AC-1 |" not in text:
            errors.append(
                f"TC-22: the matrix holds no row of the criterion AC-1. The file holds '{text[:200]}'"
            )
        if "phase: plan" not in text:
            errors.append(
                f"TC-22: the matrix declares no phase. The file holds '{text[:200]}'"
            )
    shutil.rmtree(temp, ignore_errors=True)
    return errors


def main():
    code = runner.run(
        "test-traceability",
        [
            check_no_qa_plan,
            check_requirement_without_qa_plan,
            check_qa_plan_coverage,
            check_skipped,
            check_write_matrix,
        ],
        CASES,
    )
    return code


if __name__ == "__main__":
    sys.exit(main())
