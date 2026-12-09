#!/usr/bin/env python3
"""Checks the cleanup of the branch of a task.

The script builds a repository with two tasks in a temporary directory.
The root working directory holds the branch of the task. The script runs the
cleanup of one task and reads the state of the other one.
It never touches the repository.
It holds the cases TC-01 to TC-13.
It uses the standard library only.
"""

import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

TESTS = Path(__file__).resolve().parent
REPO_ROOT = TESTS.parent
PLUGIN_ROOT = REPO_ROOT / "aisdlc"
SCRIPTS = PLUGIN_ROOT / "scripts"

sys.path.insert(0, str(SCRIPTS))
import aisdlc  # noqa: E402
import runner  # noqa: E402

CASES = 12

TEMP = Path(tempfile.mkdtemp(prefix="aisdlc-cleanup-test-"))
FIRST = "TASK-001"
SECOND = "TASK-002"
TASKS_RELATIVE = "aisdlc/docs/tasks"


def run_git(args, cwd):
    """Run a git command in the folder. Return the code and the output."""
    result = subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return result.returncode, result.stdout.strip()


def write(path, text):
    """Write the text into the file. The function creates the folder."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def task_dir_of(root, task_id):
    """Return the path of the task directory of the repository."""
    return Path(root) / "aisdlc" / "docs" / "tasks" / task_id


def build_state(task_id, branch, base_commit):
    """Return the state of a task of the repository."""
    phases = {
        "route": {
            "status": "approved",
            "artifact": None,
            "inputs": [],
            "depends_on": [],
            "approved_by": "demo-user",
            "approved_at": "2026-01-01",
            "content_hash": None,
            "commit": None,
            "notes": "",
            "attempts": 0,
        }
    }
    for name in aisdlc.PHASES:
        phases[name] = {
            "status": "pending",
            "artifact": "",
            "artifacts": [],
            "inputs": [],
            "depends_on": [],
            "approved_by": None,
            "approved_at": None,
            "content_hash": None,
            "commit": None,
            "notes": "",
            "attempts": 0,
        }

    return {
        "task_id": task_id,
        "title": task_id,
        "status": "active",
        "current_phase": "enrich",
        "created_at": "2026-01-01",
        "updated_at": "2026-01-01",
        "branch": branch,
        "base_commit": base_commit,
        "phases": phases,
        "routing": {
            "type": "feature",
            "label": "New feature",
            "size": "medium",
            "phases": list(aisdlc.PHASES),
            "skipped_phases": [],
            "specialization": "",
            "phase_notes": {},
            "scores": {},
            "decided_at": "2026-01-01T00:00:00Z",
        },
        "journal": [],
    }


def write_state(root, task_id, branch, base_commit):
    """Write the state of a task of the repository."""
    task_dir = task_dir_of(root, task_id)
    task_dir.mkdir(parents=True, exist_ok=True)
    state = build_state(task_id, branch, base_commit)
    (task_dir / "state.json").write_text(
        json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def build_task(root, task_id, files, check):
    """Write the plan of a task. The plan holds the files and the check."""
    body = "# Plan\n\n## Steps\n\n### Step S1: the step\n\n"
    body += "- depends_on: []\n"
    body += f"- files: [{', '.join(files)}]\n"
    body += f"- check: `{check}`\n"
    body += "- covers: AC-1\n\n"
    body += "## Cross-step acceptance criteria\n\n"
    body += "| Criterion | Description | Requirements | Step |\n"
    body += "|---|---|---|---|\n"
    body += "| AC-1 | The task holds the file. | REQ-001 | S1 |\n"
    write(task_dir_of(root, task_id) / "06-plan.md", body)


COUNTER = [0]


def build_repository():
    """Build a repository with two tasks. Return the root of the repository.

    The function builds every repository in its own folder. The cases run one
    after the other. The cases never share a repository. The root working
    directory holds the branch of the first task.
    """
    COUNTER[0] += 1
    root = TEMP / f"repo-{COUNTER[0]}"
    root.mkdir(parents=True, exist_ok=True)
    run_git(["init", "-q", "-b", "main"], root)
    run_git(["config", "user.name", "test"], root)
    run_git(["config", "user.email", "test@example.com"], root)

    write(root / ".gitignore", f"{TASKS_RELATIVE}/\n")
    write(root / "base.txt", "base\n")
    write(root / "keep.py", "keep\n")
    run_git(["add", "-A"], root)
    run_git(["commit", "-q", "-m", "base"], root)

    _, base_commit = run_git(["rev-parse", "HEAD"], root)

    for task_id in [FIRST, SECOND]:
        code, _ = run_git(["branch", f"task/{task_id}"], root)
        if code != 0:
            raise RuntimeError(f"the branch of the task '{task_id}' failed")
        write_state(root, task_id, f"task/{task_id}", base_commit)

    build_task(root, FIRST, ["keep.py"], "test -f keep.py")
    build_task(root, SECOND, ["keep.py"], "test -f keep.py")

    run_git(["checkout", "-q", f"task/{FIRST}"], root)
    return root


def commit_in_task(root, task_id, files, message):
    """Write the files on the branch of the task and commit them.

    The function returns to the branch that the root working directory held
    before the call.
    """
    _, current = run_git(["rev-parse", "--abbrev-ref", "HEAD"], root)
    run_git(["checkout", "-q", f"task/{task_id}"], root)
    for name, text in files.items():
        write(root / name, text)
    run_git(["add", "-A"], root)
    run_git(["-c", "user.email=test@example.com", "-c", "user.name=test",
             "commit", "-q", "-m", message], root)
    run_git(["checkout", "-q", current], root)


def load_cleanup(root):
    """Return the module of the cleanup. The module reads the root of the project."""
    spec = importlib.util.spec_from_file_location("cleanup_module", SCRIPTS / "cleanup.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.aisdlc.TASKS_DIR = Path(root) / TASKS_RELATIVE
    return module


def check_names_junk():
    """Check TC-01. The check names the junk that the branch adds."""
    errors = []
    root = build_repository()
    commit_in_task(root, FIRST, {"debug.log": "junk\n"}, "work")
    module = load_cleanup(root)

    verdict = module.check_task(FIRST, root)
    if verdict["status"] != "junk":
        errors.append(f"TC-01: the verdict is '{verdict['status']}'. The test expects 'junk'")
    if "debug.log" not in verdict["paths"]:
        errors.append(f"TC-01: the verdict names {verdict['paths']}. The test expects 'debug.log'")
    return errors


def check_ignores_declared():
    """Check TC-02. The check ignores the files that the plan declares."""
    errors = []
    root = build_repository()
    commit_in_task(root, FIRST, {"keep.py": "changed\n"}, "work")
    module = load_cleanup(root)

    verdict = module.check_task(FIRST, root)
    if verdict["status"] != "clean":
        errors.append(f"TC-02: the verdict is '{verdict['status']}'. The test expects 'clean'")
    return errors


def check_ignores_other_task():
    """Check TC-03. The check ignores the junk that the plan of another task declares."""
    errors = []
    root = build_repository()
    build_task(root, SECOND, ["keep.py", "shared.log"], "test -f keep.py")
    commit_in_task(root, FIRST, {"shared.log": "junk\n"}, "work")
    module = load_cleanup(root)

    verdict = module.check_task(FIRST, root)
    if verdict["status"] != "clean":
        errors.append(
            f"TC-03: the verdict is '{verdict['status']}'. The test expects 'clean'. "
            "The plan of the other task declares the file"
        )
    return errors


def check_removes_and_commits():
    """Check TC-04. The cleanup removes the junk and commits the removal."""
    errors = []
    root = build_repository()
    commit_in_task(root, FIRST, {"debug.log": "junk\n", "keep.py": "changed\n"}, "work")
    module = load_cleanup(root)

    report = module.run_cleanup(FIRST, root)
    if report["status"] != "passed":
        errors.append(f"TC-04: the report is '{report['status']}'. The test expects 'passed'")
    if "debug.log" not in report["removed"]:
        errors.append(f"TC-04: the report removed {report['removed']}. The test expects 'debug.log'")
    if not report["commit"]:
        errors.append("TC-04: the report holds no commit")

    code, out = run_git(["ls-tree", "-r", "--name-only", f"task/{FIRST}"], root)
    if "debug.log" in out.splitlines():
        errors.append("TC-04: the branch of the task holds the junk after the cleanup")
    if "keep.py" not in out.splitlines():
        errors.append("TC-04: the branch of the task lost the file of the plan")
    return errors


def check_restores_after_regression():
    """Check TC-05. The cleanup brings the files back when a check fails."""
    errors = []
    root = build_repository()
    build_task(root, FIRST, ["keep.py"], "test -f keep.py && test -f debug.log")
    commit_in_task(root, FIRST, {"debug.log": "junk\n"}, "work")
    module = load_cleanup(root)

    report = module.run_cleanup(FIRST, root)
    if report["status"] != "failed":
        errors.append(f"TC-05: the report is '{report['status']}'. The test expects 'failed'")
    if not report["regression"]:
        errors.append("TC-05: the report names no failing command")

    code, out = run_git(["ls-tree", "-r", "--name-only", f"task/{FIRST}"], root)
    if "debug.log" not in out.splitlines():
        errors.append("TC-05: the branch of the task lost the file. The cleanup must restore it")
    return errors


def check_trace_removes_check_files():
    """Check TC-06. The trace removes the files that the check commands made."""
    errors = []
    root = build_repository()
    build_task(root, FIRST, ["keep.py"], "python -c \"open('check.log','w').write('x')\"")
    commit_in_task(root, FIRST, {"keep.py": "changed\n"}, "work")
    module = load_cleanup(root)

    report = module.run_cleanup(FIRST, root)
    if report["status"] != "passed":
        errors.append(f"TC-06: the report is '{report['status']}'. The test expects 'passed'")
    if "check.log" not in report["removed"]:
        errors.append(f"TC-06: the report removed {report['removed']}. The test expects 'check.log'")
    return errors


def check_trace_reports_undeclared():
    """Check TC-07. The trace reports the files that no plan declares."""
    errors = []
    root = build_repository()
    build_task(
        root,
        FIRST,
        ["keep.py"],
        "python -c \"open('report.json','w').write('x')\"",
    )
    commit_in_task(root, FIRST, {"keep.py": "changed\n"}, "work")
    module = load_cleanup(root)

    report = module.run_cleanup(FIRST, root)
    if "report.json" not in report["reported"]:
        errors.append(f"TC-07: the report names {report['reported']}. The test expects 'report.json'")
    return errors


def check_removes_the_junk_of_the_root():
    """Check TC-08. The cleanup removes the junk of the root working directory."""
    errors = []
    root = build_repository()
    commit_in_task(root, FIRST, {"debug.log": "junk\n"}, "work")
    write(root / "root_junk.log", "junk\n")
    module = load_cleanup(root)

    module.run_cleanup(FIRST, root)
    if (root / "root_junk.log").is_file():
        errors.append("TC-08: the cleanup kept the junk of the root working directory")
    return errors


def check_refuses_without_task():
    """Check TC-09. The cleanup refuses when the task of the repository misses."""
    errors = []
    root = build_repository()
    module = load_cleanup(root)

    report = module.run_cleanup("TASK-999", root)
    if report["status"] != "skipped":
        errors.append(f"TC-09: the report is '{report['status']}'. The test expects 'skipped'")
    return errors


def check_other_task_untouched():
    """Check TC-10. The cleanup of one task touches no file of the other task."""
    errors = []
    root = build_repository()
    commit_in_task(root, FIRST, {"debug.log": "junk of the first\n"}, "work of the first")
    commit_in_task(root, SECOND, {"debug.log": "junk of the second\n"}, "work of the second")
    module = load_cleanup(root)

    module.run_cleanup(FIRST, root)

    code, out = run_git(["ls-tree", "-r", "--name-only", f"task/{SECOND}"], root)
    if "debug.log" not in out.splitlines():
        errors.append("TC-10: the branch of the other task lost its file")

    code, content = run_git(["show", f"task/{SECOND}:debug.log"], root)
    if content != "junk of the second":
        errors.append("TC-10: the content of the file of the other task changed")
    return errors


def check_gate_blocks_and_passes():
    """Check TC-11 and TC-12. The gate blocks the close of the verify phase.

    The gate passes when the branch holds no junk. The gate passes when the
    repository holds no branch of the task.
    """
    errors = []
    root = build_repository()
    commit_in_task(root, FIRST, {"debug.log": "junk\n"}, "work")
    module = load_cleanup(root)

    verdict = module.check_task(FIRST, root)
    if verdict["status"] != "junk":
        errors.append(f"TC-11: the verdict is '{verdict['status']}'. The test expects 'junk'")

    verdict = module.check_task("TASK-999", root)
    if verdict["status"] != "skipped":
        errors.append(f"TC-12: the verdict is '{verdict['status']}'. The test expects 'skipped'")
    return errors


def check_uses_the_base_commit():
    """Check TC-13. The cleanup compares the branch of the task with the base commit."""
    errors = []
    root = build_repository()
    module = load_cleanup(root)

    state = module.cleanup_state(FIRST, root)
    if not state["ready"]:
        errors.append(f"TC-13: the cleanup is not ready. The reason: {state['reason']}")
        return errors

    _, base_commit = run_git(["rev-parse", "HEAD"], root)
    if state["base"] != base_commit:
        errors.append(
            f"TC-13: the cleanup compares with '{state['base']}'. "
            f"The test expects the base commit '{base_commit}'"
        )
    return errors


def main():
    code = runner.run(
        "test-cleanup",
        [
            check_names_junk,
            check_ignores_declared,
            check_ignores_other_task,
            check_removes_and_commits,
            check_restores_after_regression,
            check_trace_removes_check_files,
            check_trace_reports_undeclared,
            check_removes_the_junk_of_the_root,
            check_refuses_without_task,
            check_other_task_untouched,
            check_gate_blocks_and_passes,
            check_uses_the_base_commit,
        ],
        CASES,
    )
    shutil.rmtree(TEMP, ignore_errors=True)
    return code


if __name__ == "__main__":
    sys.exit(main())
