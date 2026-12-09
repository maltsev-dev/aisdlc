#!/usr/bin/env python3
"""Checks the components that run on every event of the harness.

The script builds a project with the plugin and the fixture task. It runs the
hook of the edit, the hook of the end of a turn, and the status line against
the project. The three components run on every edit, on every end of a turn,
and on every refresh of the status line. No case of the suite ran them before.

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
HOOKS = PLUGIN / "hooks"

sys.path.insert(0, str(TESTS))
sys.path.insert(0, str(SCRIPTS))
import fixture  # noqa: E402
import runner  # noqa: E402

CASES = 10

SESSION_ID = "session-of-the-components"


def ignore_plugin_tasks(path, names):
    """Return the names that the copy of the plugin leaves out."""
    ignored = set()
    for name in names:
        relative = os.path.relpath(os.path.join(path, name), PLUGIN).replace("\\", "/")
        if relative == "docs/tasks":
            ignored.add(name)
    return ignored


def build_project(with_task=True):
    """Build a project with the plugin and the fixture task. Return the root and the task.

    The function returns a root without a task when the flag `with_task` is
    false. The status line of a project without a task shows the row of a
    session that holds no task.
    """
    root = Path(tempfile.mkdtemp(prefix="aisdlc-components-"))
    shutil.copytree(PLUGIN, root / "plugin" / "aisdlc", ignore=ignore_plugin_tasks)
    if not with_task:
        return root, None
    task_dir = fixture.build(root, fixture.TASK_ID)
    return root, task_dir


def run_hook(hook, root, payload, env=None):
    """Run a hook of the plugin. Return the code and the output."""
    environment = dict(os.environ)
    environment["CLAUDE_PROJECT_DIR"] = str(root)
    environment["CLAUDE_PLUGIN_ROOT"] = str(root / "plugin" / "aisdlc")
    if env:
        environment.update(env)
    result = subprocess.run(
        [sys.executable, str(root / "plugin" / "aisdlc" / "hooks" / hook)],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(root),
        env=environment,
    )
    return result.returncode, result.stdout + result.stderr


def run_statusline(root, payload, env=None):
    """Run the status line. Return the code and the output."""
    environment = dict(os.environ)
    environment["CLAUDE_PROJECT_DIR"] = str(root)
    environment["AISDLC_ASCII"] = "1"
    if env:
        environment.update(env)
    result = subprocess.run(
        [sys.executable, str(root / "plugin" / "aisdlc" / "scripts" / "statusline.py")],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(root),
        env=environment,
    )
    return result.returncode, result.stdout + result.stderr


def write_binding(root, session_id, task_id):
    """Write the binding of the session in the project."""
    folder = root / ".claude" / "aisdlc" / "sessions"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{session_id}.json"
    path.write_text(
        json.dumps({"session_id": session_id, "task": task_id, "name": "", "updated_at": "2026-01-01"}),
        encoding="utf-8",
    )
    return path


def check_post_edit_reports_a_broken_python():
    """Check TC-80. The hook of the edit reports a Python file that does not compile."""
    errors = []
    root, task_dir = build_project()
    path = root / "broken.py"
    path.write_text("def broken(:\n    pass\n", encoding="utf-8")
    code, output = run_hook("post-edit.py", root, {"tool_input": {"file_path": str(path)}})
    shutil.rmtree(root, ignore_errors=True)
    if code != 0:
        errors.append(
            f"TC-80: the hook returned the code {code}. The test expects the code 0. "
            f"The output holds '{output.strip()}'"
        )
    if "does not compile" not in output:
        errors.append(
            f"TC-80: the hook reported '{output.strip()}'. "
            f"The test expects the report of the file that does not compile"
        )
    return errors


def check_post_edit_reports_a_broken_json():
    """Check TC-81. The hook of the edit reports a JSON file that is invalid."""
    errors = []
    root, task_dir = build_project()
    path = root / "broken.json"
    path.write_text("{not json", encoding="utf-8")
    code, output = run_hook("post-edit.py", root, {"tool_input": {"file_path": str(path)}})
    shutil.rmtree(root, ignore_errors=True)
    if "is invalid JSON" not in output:
        errors.append(
            f"TC-81: the hook reported '{output.strip()}'. "
            f"The test expects the report of the invalid JSON"
        )
    return errors


def check_post_edit_reports_a_broken_shell():
    """Check TC-82. The hook of the edit reports a shell file with a syntax error."""
    errors = []
    if shutil.which("bash") is None:
        return ["TC-82: the system holds no shell. The case did not run"]
    root, task_dir = build_project()
    path = root / "broken.sh"
    path.write_text("if [ -z ]; then\n", encoding="utf-8")
    code, output = run_hook("post-edit.py", root, {"tool_input": {"file_path": str(path)}})
    shutil.rmtree(root, ignore_errors=True)
    if "has a syntax error" not in output:
        errors.append(
            f"TC-82: the hook reported '{output.strip()}'. "
            f"The test expects the report of the syntax error"
        )
    return errors


def check_post_edit_says_nothing_for_a_clean_file():
    """Check TC-83. The hook of the edit says nothing for a file that holds no error."""
    errors = []
    root, task_dir = build_project()
    path = root / "clean.py"
    path.write_text("value = 1\n", encoding="utf-8")
    code, output = run_hook("post-edit.py", root, {"tool_input": {"file_path": str(path)}})
    shutil.rmtree(root, ignore_errors=True)
    if output.strip():
        errors.append(
            f"TC-83: the hook reported '{output.strip()}'. The test expects no report"
        )
    return errors


def check_post_edit_names_the_rule_of_the_plugin():
    """Check TC-84. The hook of the edit names the rule of a path of the plugin."""
    errors = []
    root, task_dir = build_project()
    path = root / "plugin" / "aisdlc" / "skills" / "route" / "SKILL.md"
    code, output = run_hook("post-edit.py", root, {"tool_input": {"file_path": str(path)}})
    shutil.rmtree(root, ignore_errors=True)
    if "belongs to the plugin" not in output:
        errors.append(
            f"TC-84: the hook reported '{output.strip()}'. "
            f"The test expects the report of the path of the plugin"
        )
    return errors


def check_post_edit_names_the_rule_of_an_artifact():
    """Check TC-85. The hook of the edit names the rule of an artifact of a task."""
    errors = []
    root, task_dir = build_project()
    path = task_dir / "03-design.md"
    code, output = run_hook("post-edit.py", root, {"tool_input": {"file_path": str(path)}})
    shutil.rmtree(root, ignore_errors=True)
    if "is an artifact of a task" not in output:
        errors.append(
            f"TC-85: the hook reported '{output.strip()}'. "
            f"The test expects the report of the artifact of a task"
        )
    return errors


def check_task_status_names_the_task():
    """Check TC-86. The hook of the end of a turn names the task of the session."""
    errors = []
    root, task_dir = build_project()
    write_binding(root, SESSION_ID, fixture.TASK_ID)
    code, output = run_hook("task-status.py", root, {}, env={"CLAUDE_CODE_SESSION_ID": SESSION_ID})
    shutil.rmtree(root, ignore_errors=True)
    if fixture.TASK_ID not in output:
        errors.append(
            f"TC-86: the hook reported '{output.strip()}'. "
            f"The test expects the id of the task of the session"
        )
    return errors


def check_statusline_names_the_task_and_the_phase():
    """Check TC-87. The status line names the task, the phase, and the next command."""
    errors = []
    root, task_dir = build_project()
    write_binding(root, SESSION_ID, fixture.TASK_ID)
    payload = {
        "session_id": SESSION_ID,
        "model": {"display_name": "Model"},
        "workspace": {"repo": {"host": "host", "owner": "owner", "name": "name"}},
    }
    code, output = run_statusline(root, payload, env={"CLAUDE_CODE_SESSION_ID": SESSION_ID})
    shutil.rmtree(root, ignore_errors=True)
    if code != 0:
        errors.append(
            f"TC-87: the status line returned the code {code}. The test expects the code 0. "
            f"The output holds '{output.strip()}'"
        )
    for expected in [fixture.TASK_ID, "implement", "next:"]:
        if expected not in output:
            errors.append(
                f"TC-87: the status line printed '{output.strip()}'. "
                f"The test expects the text '{expected}'"
            )
    return errors


def check_statusline_shows_the_flow():
    """Check TC-88. The status line shows the flow of the phases of the task."""
    errors = []
    root, task_dir = build_project()
    write_binding(root, SESSION_ID, fixture.TASK_ID)
    payload = {"session_id": SESSION_ID, "model": {"display_name": "Model"}}
    code, output = run_statusline(root, payload, env={"CLAUDE_CODE_SESSION_ID": SESSION_ID})
    shutil.rmtree(root, ignore_errors=True)
    for expected in ["route", "enrich", "design", "plan", "implement", "verify"]:
        if expected not in output:
            errors.append(
                f"TC-88: the status line printed '{output.strip()}'. "
                f"The test expects the phase '{expected}'"
            )
    return errors


def check_statusline_shows_no_task():
    """Check TC-89. The status line shows the row of a session that holds no task."""
    errors = []
    root, task_dir = build_project(with_task=False)
    payload = {"session_id": "session-without-task", "model": {"display_name": "Model"}}
    code, output = run_statusline(root, payload, env={"CLAUDE_CODE_SESSION_ID": "session-without-task"})
    shutil.rmtree(root, ignore_errors=True)
    if code != 0:
        errors.append(
            f"TC-89: the status line returned the code {code}. The test expects the code 0. "
            f"The output holds '{output.strip()}'"
        )
    if "no task" not in output:
        errors.append(
            f"TC-89: the status line printed '{output.strip()}'. "
            f"The test expects the row of a session without a task"
        )
    if "/aisdlc:task" not in output:
        errors.append(
            f"TC-89: the status line printed '{output.strip()}'. "
            f"The test expects the command that picks a task"
        )
    return errors


def main():
    code = runner.run(
        "test-components",
        [
            check_post_edit_reports_a_broken_python,
            check_post_edit_reports_a_broken_json,
            check_post_edit_reports_a_broken_shell,
            check_post_edit_says_nothing_for_a_clean_file,
            check_post_edit_names_the_rule_of_the_plugin,
            check_post_edit_names_the_rule_of_an_artifact,
            check_task_status_names_the_task,
            check_statusline_names_the_task_and_the_phase,
            check_statusline_shows_the_flow,
            check_statusline_shows_no_task,
        ],
        CASES,
    )
    return code


if __name__ == "__main__":
    sys.exit(main())
