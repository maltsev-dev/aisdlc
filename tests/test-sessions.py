#!/usr/bin/env python3
"""Checks the commands of the sessions and the lock of the task.

The script builds a project with the plugin and the fixture task. It runs the
commands of the sessions of the task CLI against the project. The commands
decide the task of the session. No case of the suite ran them before.

The script checks the lock of the task too. A lock that lives more than five
minutes is stale. A fresh lock holds the script.

It uses the standard library only.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

TESTS = Path(__file__).resolve().parent
REPO_ROOT = TESTS.parent
PLUGIN = REPO_ROOT / "aisdlc"
SCRIPTS = PLUGIN / "scripts"

sys.path.insert(0, str(TESTS))
sys.path.insert(0, str(SCRIPTS))
import fixture  # noqa: E402
import runner  # noqa: E402

CASES = 12

SESSION_ID = "session-of-the-tests"


def ignore_plugin_tasks(path, names):
    """Return the names that the copy of the plugin leaves out."""
    ignored = set()
    for name in names:
        relative = os.path.relpath(os.path.join(path, name), PLUGIN).replace("\\", "/")
        if relative == "docs/tasks":
            ignored.add(name)
    return ignored


def init_git(root):
    """Make the project a git repository with one commit. Return True when it worked."""
    if shutil.which("git") is None:
        return False
    commands = [
        ["git", "init", "-q"],
        ["git", "config", "user.name", "test"],
        ["git", "config", "user.email", "test@example.com"],
        ["git", "add", "-A"],
        [
            "git",
            "-c",
            "user.email=test@example.com",
            "-c",
            "user.name=test",
            "commit",
            "-q",
            "-m",
            "base",
        ],
    ]
    for command in commands:
        result = subprocess.run(command, cwd=str(root), capture_output=True)
        if result.returncode != 0:
            return False
    branch = subprocess.run(
        ["git", "branch", f"task/{fixture.TASK_ID}"],
        cwd=str(root),
        capture_output=True,
    )
    return branch.returncode == 0


def build_project():
    """Build a project with the plugin and the fixture task. Return the root and the task."""
    root = Path(tempfile.mkdtemp(prefix="aisdlc-sessions-"))
    shutil.copytree(PLUGIN, root / "plugin" / "aisdlc", ignore=ignore_plugin_tasks)
    task_dir = fixture.build(root, fixture.TASK_ID)
    checks = root / "tests"
    checks.mkdir(parents=True, exist_ok=True)
    (checks / "validate-plugin.py").write_text("print('ok')\n", encoding="utf-8")
    init_git(root)
    return root, task_dir


def run_task(root, args, env=None):
    """Run the task CLI on the project. Return the code and the output."""
    environment = dict(os.environ)
    environment["CLAUDE_PROJECT_DIR"] = str(root)
    environment["CLAUDE_CODE_SESSION_ID"] = SESSION_ID
    if env:
        environment.update(env)
    result = subprocess.run(
        [sys.executable, str(root / "plugin" / "aisdlc" / "scripts" / "task.py")] + list(args),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(root),
        env=environment,
    )
    return result.returncode, result.stdout + result.stderr


def binding_of(root, session_id=SESSION_ID):
    """Return the binding of the session. Return an empty dict when the file misses."""
    path = root / ".claude" / "aisdlc" / "sessions" / f"{session_id}.json"
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def check_use_binds_the_session():
    """Check TC-90. The command `use` binds the session to the task."""
    errors = []
    root, task_dir = build_project()
    code, output = run_task(root, ["use", fixture.TASK_ID])
    binding = binding_of(root)
    shutil.rmtree(root, ignore_errors=True)
    if code != 0:
        errors.append(
            f"TC-90: the command returned the code {code}. The test expects the code 0. "
            f"The output holds '{output.strip()}'"
        )
    if binding.get("task") != fixture.TASK_ID:
        errors.append(
            f"TC-90: the binding of the session names the task '{binding.get('task')}'. "
            f"The test expects the task '{fixture.TASK_ID}'"
        )
    return errors


def check_current_names_the_task():
    """Check TC-91. The command `current` names the task of the session."""
    errors = []
    root, task_dir = build_project()
    run_task(root, ["use", fixture.TASK_ID])
    code, output = run_task(root, ["current"])
    shutil.rmtree(root, ignore_errors=True)
    if code != 0:
        errors.append(
            f"TC-91: the command returned the code {code}. The test expects the code 0. "
            f"The output holds '{output.strip()}'"
        )
    if f"task: {fixture.TASK_ID}" not in output:
        errors.append(
            f"TC-91: the command reported '{output.strip()}'. "
            f"The test expects the line of the task of the session"
        )
    return errors


def check_unuse_removes_the_binding():
    """Check TC-92. The command `unuse` removes the binding of the session."""
    errors = []
    root, task_dir = build_project()
    run_task(root, ["use", fixture.TASK_ID])
    code, output = run_task(root, ["unuse"])
    binding = binding_of(root)
    shutil.rmtree(root, ignore_errors=True)
    if code != 0:
        errors.append(
            f"TC-92: the command returned the code {code}. The test expects the code 0. "
            f"The output holds '{output.strip()}'"
        )
    if binding:
        errors.append(
            f"TC-92: the binding of the session holds the task '{binding.get('task')}'. "
            f"The test expects no binding"
        )
    return errors


def check_status_names_the_task():
    """Check TC-93. The command `status` names the task, the phase, and the next command."""
    errors = []
    root, task_dir = build_project()
    run_task(root, ["use", fixture.TASK_ID])
    code, output = run_task(root, ["status"])
    shutil.rmtree(root, ignore_errors=True)
    if code != 0:
        errors.append(
            f"TC-93: the command returned the code {code}. The test expects the code 0. "
            f"The output holds '{output.strip()}'"
        )
    for expected in [fixture.TASK_ID, "implement", "next:"]:
        if expected not in output:
            errors.append(
                f"TC-93: the command reported '{output.strip()}'. "
                f"The test expects the text '{expected}'"
            )
    return errors


def check_list_shows_the_task():
    """Check TC-94. The command `list` shows the task of the repository."""
    errors = []
    root, task_dir = build_project()
    code, output = run_task(root, ["list"])
    shutil.rmtree(root, ignore_errors=True)
    if code != 0:
        errors.append(
            f"TC-94: the command returned the code {code}. The test expects the code 0. "
            f"The output holds '{output.strip()}'"
        )
    if fixture.TASK_ID not in output:
        errors.append(
            f"TC-94: the command reported '{output.strip()}'. "
            f"The test expects the row of the task"
        )
    return errors


def check_prune_deletes_the_old_bindings():
    """Check TC-95. The command `prune` deletes the bindings of the old sessions."""
    errors = []
    root, task_dir = build_project()
    run_task(root, ["use", fixture.TASK_ID])
    code, output = run_task(root, ["prune", "--days", "0"])
    binding = binding_of(root)
    shutil.rmtree(root, ignore_errors=True)
    if code != 0:
        errors.append(
            f"TC-95: the command returned the code {code}. The test expects the code 0. "
            f"The output holds '{output.strip()}'"
        )
    if binding:
        errors.append(
            "TC-95: the binding of the session holds a task. The test expects no binding"
        )
    return errors


def check_sessions_lists_the_sessions():
    """Check TC-96. The command `sessions` returns the list of the sessions of the harness."""
    errors = []
    root, task_dir = build_project()
    code, output = run_task(root, ["sessions", "--json"])
    shutil.rmtree(root, ignore_errors=True)
    if code != 0:
        errors.append(
            f"TC-96: the command returned the code {code}. The test expects the code 0. "
            f"The output holds '{output.strip()}'"
        )
    try:
        json.loads(output)
    except json.JSONDecodeError:
        errors.append(
            f"TC-96: the command reported '{output.strip()}'. The test expects a list of JSON"
        )
    return errors


def check_start_fails_without_the_harness():
    """Check TC-97. The command `start` fails with a report when the harness is missing."""
    errors = []
    root, task_dir = build_project()
    empty = root / "empty"
    empty.mkdir()
    code, output = run_task(root, ["start", fixture.TASK_ID], env={"PATH": str(empty)})
    shutil.rmtree(root, ignore_errors=True)
    if code == 0:
        errors.append(
            f"TC-97: the command returned the code 0. The test expects a failure. "
            f"The output holds '{output.strip()}'"
        )
    if "failed" not in output:
        errors.append(
            f"TC-97: the command reported '{output.strip()}'. "
            f"The test expects the report of the failure of the command"
        )
    return errors


def check_stale_lock_does_not_hold_the_script():
    """Check TC-98. The lock that lives more than five minutes does not hold the script."""
    errors = []
    root, task_dir = build_project()
    locks = root / ".claude" / "aisdlc" / "locks"
    locks.mkdir(parents=True, exist_ok=True)
    lock = locks / f"{fixture.TASK_ID}.lock"
    lock.write_text("99999\n", encoding="utf-8")
    old = time.time() - 3600
    os.utime(lock, (old, old))
    environment = dict(os.environ)
    environment["CLAUDE_PROJECT_DIR"] = str(root)
    environment.pop("CLAUDE_CODE_SESSION_ID", None)
    result = subprocess.run(
        [
            sys.executable,
            str(root / "plugin" / "aisdlc" / "scripts" / "advance-state.py"),
            fixture.TASK_ID,
            "implement",
            "in_progress",
            "--actor",
            "agent",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(root),
        env=environment,
    )
    shutil.rmtree(root, ignore_errors=True)
    if result.returncode != 0:
        errors.append(
            f"TC-98: the script returned the code {result.returncode}. The test expects the code 0. "
            f"The output holds '{(result.stdout + result.stderr).strip()}'"
        )
    return errors


def check_prune_keeps_the_fresh_bindings():
    """Check TC-99. The command `prune` keeps the bindings of the new sessions."""
    errors = []
    root, task_dir = build_project()
    run_task(root, ["use", fixture.TASK_ID])
    code, output = run_task(root, ["prune"])
    binding = binding_of(root)
    shutil.rmtree(root, ignore_errors=True)
    if code != 0:
        errors.append(
            f"TC-99: the command returned the code {code}. The test expects the code 0. "
            f"The output holds '{output.strip()}'"
        )
    if binding.get("task") != fixture.TASK_ID:
        errors.append(
            f"TC-99: the binding of the session names the task '{binding.get('task')}'. "
            f"The test expects the binding of the session"
        )
    return errors


def check_fresh_lock_holds_the_script():
    """Check TC-100. The lock that lives less than five minutes holds the script."""
    errors = []
    root, task_dir = build_project()
    locks = root / ".claude" / "aisdlc" / "locks"
    locks.mkdir(parents=True, exist_ok=True)
    lock = locks / f"{fixture.TASK_ID}.lock"
    lock.write_text("99999\n", encoding="utf-8")
    environment = dict(os.environ)
    environment["CLAUDE_PROJECT_DIR"] = str(root)
    environment.pop("CLAUDE_CODE_SESSION_ID", None)
    result = subprocess.run(
        [
            sys.executable,
            str(root / "plugin" / "aisdlc" / "scripts" / "advance-state.py"),
            fixture.TASK_ID,
            "implement",
            "in_progress",
            "--actor",
            "agent",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(root),
        env=environment,
        timeout=120,
    )
    shutil.rmtree(root, ignore_errors=True)
    if result.returncode != 1:
        errors.append(
            f"TC-100: the script returned the code {result.returncode}. The test expects the code 1. "
            f"The output holds '{(result.stdout + result.stderr).strip()}'"
        )
    if "is locked" not in (result.stdout + result.stderr):
        errors.append(
            f"TC-100: the script reported '{(result.stdout + result.stderr).strip()}'. "
            f"The test expects the report that the task is locked"
        )
    return errors


def check_cleanup_prints_its_report():
    """Check TC-103. The command `cleanup` prints the report of the four steps."""
    errors = []
    root, task_dir = build_project()
    code, output = run_task(root, ["cleanup", fixture.TASK_ID])
    shutil.rmtree(root, ignore_errors=True)
    if "runs the cleanup in 4 steps" not in output:
        errors.append(
            f"TC-103: the command reported '{output.strip()}'. "
            f"The test expects the report of the cleanup"
        )
    for step in ["baseline", "cleanup", "regression", "trace"]:
        if step not in output:
            errors.append(
                f"TC-103: the command reported '{output.strip()}'. The test expects the step '{step}'"
            )
    return errors


def main():
    code = runner.run(
        "test-sessions",
        [
            check_use_binds_the_session,
            check_current_names_the_task,
            check_unuse_removes_the_binding,
            check_status_names_the_task,
            check_list_shows_the_task,
            check_prune_deletes_the_old_bindings,
            check_sessions_lists_the_sessions,
            check_start_fails_without_the_harness,
            check_stale_lock_does_not_hold_the_script,
            check_prune_keeps_the_fresh_bindings,
            check_fresh_lock_holds_the_script,
            check_cleanup_prints_its_report,
        ],
        CASES,
    )
    return code


if __name__ == "__main__":
    sys.exit(main())
