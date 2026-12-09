#!/usr/bin/env python3
"""Runs the quick checks after an edit. The hook never blocks.

The script reads the tool input as JSON on stdin. The path of the file sits
in .tool_input.file_path. It uses the standard library only.

The script prints the rule of the changed path. The rule tells the agent who
writes the path. The agent reads it at the moment of the edit.
"""

import json
import shutil
import subprocess
import sys
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = PLUGIN_ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))
import aisdlc  # noqa: E402


def check_python(path):
    """Return the message of the check. Return an empty string when the file is good.

    The function compiles the source in memory. It writes no file of the
    repository.
    """
    try:
        source = Path(path).read_text(encoding="utf-8")
        compile(source, str(path), "exec")
    except (OSError, UnicodeDecodeError, SyntaxError, ValueError):
        return f"post-edit: the file '{path}' does not compile"
    return ""


def check_json(path):
    """Return the message of the check. Return an empty string when the file is good."""
    try:
        json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return f"post-edit: the file '{path}' is invalid JSON"
    return ""


def check_shell(path):
    """Return the message of the check. Return an empty string when the file is good."""
    shell = shutil.which("bash")
    if not shell:
        return ""
    result = subprocess.run(
        [shell, "-n", str(path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if result.returncode == 0:
        return ""
    return f"post-edit: the file '{path}' has a syntax error"


def check_diff():
    """Return the message of the check. Return an empty string when the diff is clean.

    The function returns an empty string when the project holds no repository.
    The command of the git fails outside a repository.
    """
    result = subprocess.run(
        ["git", "-C", str(aisdlc.ROOT), "rev-parse", "--git-dir"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if result.returncode != 0:
        return ""
    result = subprocess.run(
        ["git", "-C", str(aisdlc.ROOT), "diff", "--check"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if result.returncode == 0:
        return ""
    return "post-edit: the diff has whitespace errors"


def rule_of_the_path(path):
    """Return the rule that the changed path triggers. Return an empty string when no rule applies."""
    try:
        resolved = str(Path(path).resolve())
    except OSError:
        resolved = str(path)
    normalized = resolved.replace("\\", "/").lower()
    plugin_root = str(PLUGIN_ROOT.resolve()).replace("\\", "/").lower()
    if plugin_root in normalized:
        return (
            f"post-edit: the path '{path}' belongs to the plugin. "
            f"The user reviews the diff of a plugin component before the merge"
        )
    if "/tasks/" in normalized and normalized.endswith(".md"):
        return (
            f"post-edit: the path '{path}' is an artifact of a task. "
            f"The phase that owns the artifact writes it"
        )
    return ""


def utf8_output():
    """Return the stdout of the script in UTF-8. The console of Windows uses a narrow code page."""
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def main():
    utf8_output()
    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0

    file_path = (data.get("tool_input", {}) or {}).get("file_path", "")
    path = Path(file_path)
    if not file_path or not path.is_file():
        return 0

    checks = {".py": check_python, ".json": check_json, ".sh": check_shell}
    check = checks.get(path.suffix.lower())
    messages = []
    if check:
        messages.append(check(path))
    messages.append(check_diff())
    messages.append(rule_of_the_path(path))

    for message in messages:
        if message:
            print(message, file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
