#!/usr/bin/env python3
"""Runs the quick checks after an edit. The hook never blocks.

The script reads the tool input as JSON on stdin. The path of the file sits
in .tool_input.file_path. It uses the standard library only.

The script prints the rule of the changed path. The rule comes from the map
of the paths of the project. The map of the plugin stays the fallback. The
agent reads it at the moment of the edit.
"""

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = PLUGIN_ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))
import aisdlc  # noqa: E402

PLUGIN_MAP = PLUGIN_ROOT / "docs" / "architecture" / "domain-map.md"

MAP_ROW_PATTERN = re.compile(r"^\|\s*`([^`]+)`\s*\|\s*(Core|Supporting|Generic)\s*\|", re.MULTILINE)

REVIEW_RULES = {
    "Core": "the user reviews every PR",
    "Supporting": "the user reviews about half of the PRs",
    "Generic": "the user reviews about 15% of the PRs",
}


def check_python(path):
    """Return the message of the check. Return an empty string when the file is good."""
    result = subprocess.run(
        [sys.executable, "-m", "py_compile", str(path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if result.returncode == 0:
        return ""
    return f"post-edit: the file '{path}' does not compile"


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
    """Return the message of the check. Return an empty string when the diff is clean."""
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


def relative_to_project(path, project_root):
    """Return the path relative to the root of the project. The separator is a slash."""
    try:
        relative = os.path.relpath(path, project_root)
    except ValueError:
        return path.replace("\\", "/")
    return relative.replace("\\", "/")


def read_map():
    """Return the rules of the domain map. The key is the path. The value is the class.

    The map of the project wins. The plugin holds the default map. The pattern
    of a row ignores the marker of the template.
    """
    for path in [aisdlc.ROOT / aisdlc.DOMAIN_MAP_PATH, PLUGIN_MAP]:
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        rows = [(match.group(1).strip(), match.group(2).strip()) for match in MAP_ROW_PATTERN.finditer(text)]
        if rows:
            return rows
    return []


def classify(path, project_root, rules):
    """Return the class of the path. Return an empty string when the map holds no rule."""
    relative = relative_to_project(path, project_root)
    parts = relative.split("/")
    candidates = [relative]
    if len(parts) > 2:
        candidates.append("/".join(parts[1:]))
    best = ""
    best_class = ""
    for rule_path, class_name in rules:
        for candidate in candidates:
            if candidate.startswith(rule_path) and len(rule_path) > len(best):
                best = rule_path
                best_class = class_name
    return best_class


def rule_of_the_path(path, project_root, rules):
    """Return the rule that the changed path triggers. Return an empty string when no rule applies."""
    relative = relative_to_project(path, project_root)
    normalized = str(path).replace("\\", "/").lower()
    plugin_root = str(PLUGIN_ROOT).replace("\\", "/").lower()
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
    class_name = classify(path, project_root, rules)
    if not class_name:
        return ""
    return (
        f"post-edit: the path '{path}' is {class_name}. "
        f"The rule: {REVIEW_RULES.get(class_name, 'the user reviews the change')}"
    )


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
    messages.append(rule_of_the_path(path, aisdlc.ROOT, read_map()))

    for message in messages:
        if message:
            print(message, file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
