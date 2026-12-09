#!/usr/bin/env python3
"""Blocks the edit of a protected path and the write through the shell.

The script reads the tool input as JSON on stdin. It exits with the code 2 when
the action is forbidden. The hook reports the reason on stderr.

The rules:
- the components of the plugin are protected
- the settings, the CI, the QA plan, and the state of a task are protected
- the content of an artifact may not carry an approval
- a shell command may not write a protected path

The rule of the project starts at the root of the project. The path of the
plugin does not match the rule of the project, even when the plugin lives
inside the project.

The shell check looks at the target of the write. The script reads the path of
a call of `open(`, of `write_text(`, of `writeFile(`, and of `Path(`. A command
that reads a protected file and writes another file stays allowed.

The phase that owns an artifact may write that artifact. The implementer may not
write the QA plan.
"""

import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import aisdlc  # noqa: E402
import store  # noqa: E402

DEFAULT_PROJECT_PATHS = [
    ".claude/settings.json",
    ".claude/aisdlc-policy.json",
    ".github/workflows/",
    "docs/architecture/engineering-principles.md",
    "aisdlc/docs/tasks/*/04-qa-plan.md",
    "aisdlc/docs/tasks/*/state.json",
    "aisdlc/docs/tasks/*/traceability.md",
]

PLUGIN_PROTECTED = [
    ".claude-plugin/plugin.json",
    "agents/",
    "docs/",
    "hooks/",
    "profiles/",
    "schemas/",
    "scripts/",
    "skills/",
    "templates/",
]

DEV_MODE_FILE = ".claude/aisdlc-dev-mode"

WRITE_PATTERN = re.compile(
    r"(^|\s)>>?(\s|$)|\|\s*tee\s|\btee\s+-|sed\s+-i|sed\s+--in-place|\bcp\s|\bmv\s|\brm\s|\brmdir\s|\binstall\s|\bdd\s|\btruncate\s|\bpatch\s"
    r"|\bAdd-Content\b|\bSet-Content\b|\bOut-File\b|\bopen\s*\(|\bwrite_text\s*\(|\bwriteFile\s*\(|\bwriteFileSync\s*\("
)

SEGMENT_SPLIT = re.compile(r"[|;&\n]+")

LAST_TOKEN_OPERATORS = {"cp", "mv", "install", "ln", "truncate", "patch", "sed"}
ALL_TOKEN_OPERATORS = {"rm", "rmdir", "del", "erase"}
NEXT_TOKEN_OPERATORS = {"tee", "Add-Content", "Set-Content", "Out-File", "copy", "move"}
INLINE_PATH_OPERATORS = {
    "open(": re.compile(r"open\s*\(\s*['\"]([^'\"]+)['\"]"),
    "write_text(": re.compile(r"write_text\s*\(\s*['\"]([^'\"]+)['\"]"),
    "writeFile(": re.compile(r"writeFile(?:Sync)?\s*\(\s*['\"]([^'\"]+)['\"]"),
    "Path(": re.compile(r"Path\s*\(\s*['\"]([^'\"]+)['\"]"),
}


def utf8_output():
    """Return the stdout of the script in UTF-8. The console of Windows uses a narrow code page."""
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def resolve_project_root(argument=""):
    """Return the root of the project.

    The variable of the harness wins. Then the current directory and its
    parents. The argument serves the manual use.
    """
    if argument and not argument.startswith("${") and Path(argument).is_dir():
        return argument
    value = os.environ.get("CLAUDE_PROJECT_DIR", "").strip()
    if value and Path(value).is_dir():
        return value
    cwd = Path.cwd()
    for candidate in [cwd, *cwd.parents]:
        if (candidate / ".git").exists() or (candidate / "aisdlc" / "docs" / "tasks").is_dir():
            return str(candidate)
    return str(cwd)


def resolve_plugin_root(argument=""):
    """Return the root of the plugin.

    The variable of the harness wins. The argument serves the manual use.
    """
    if argument and not argument.startswith("${") and Path(argument).is_dir():
        return argument
    value = os.environ.get("CLAUDE_PLUGIN_ROOT", "").strip()
    if value and Path(value).is_dir():
        return value
    return str(Path(__file__).resolve().parents[1])


def resolve_path(path, project_root):
    """Return the absolute path of the file.

    The tools accept a relative path. The relative path starts at the root of
    the project. The guard must see the same file as the tool.
    """
    if not path:
        return ""
    candidate = Path(path)
    if candidate.is_absolute():
        return str(candidate)
    root = Path(project_root) if project_root else Path.cwd()
    try:
        return str((root / candidate).resolve())
    except OSError:
        return str(root / candidate)


def relative_to_project(path, project_root):
    """Return the path relative to the root of the project. The separator is a slash.

    The function resolves the path and the root before the comparison. The
    Windows system holds two spellings of one path, the short name and the
    long name. The relative path of two spellings holds no path at all, so
    the rule of the project would never fire.
    """
    if not path:
        return ""
    try:
        target = str(Path(path).resolve())
        root = str(Path(project_root).resolve())
        relative = os.path.relpath(target, root)
    except (ValueError, OSError):
        try:
            relative = os.path.relpath(path, project_root)
        except ValueError:
            return path.replace("\\", "/")
    return relative.replace("\\", "/")


def load_policy(project_root):
    """Return the policy of the project. The plugin holds the default."""
    policy = {"paths": list(DEFAULT_PROJECT_PATHS)}
    path = Path(project_root) / ".claude" / "aisdlc-policy.json"
    if path.is_file():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return policy
        if isinstance(data.get("protected_paths"), list):
            policy["paths"] = data["protected_paths"]
    return policy


def to_patterns(paths, anchored=True):
    """Return the regex of every rule of the policy."""
    patterns = []
    for rule in paths:
        escaped = re.escape(rule).replace("\\*", "[^/]+")
        if anchored:
            patterns.append(re.compile(r"(^|/)" + escaped + "(/|$)"))
        else:
            patterns.append(re.compile(escaped))
    return patterns


def to_root_patterns(paths):
    """Return the regex of every rule of the policy. The rule starts at the root."""
    patterns = []
    for rule in paths:
        escaped = re.escape(rule).replace("\\*", "[^/]+")
        if escaped.endswith("/"):
            patterns.append(re.compile("^" + escaped))
        else:
            patterns.append(re.compile("^" + escaped + "(/|$)"))
    return patterns


def is_project_protected(path, patterns):
    """Return True when the path of the project is protected."""
    normalized = path.replace("\\", "/")
    return any(pattern.search(normalized) for pattern in patterns)


def relative_to_plugin(path, plugin_root):
    """Return the path relative to the plugin root. Return None when it sits outside."""
    if not plugin_root:
        return None
    normalized = path.replace("\\", "/").lower()
    root = plugin_root.replace("\\", "/").rstrip("/").lower()
    if normalized.startswith(root + "/"):
        return normalized[len(root) + 1:]
    marker = "/" + root.split("/")[-1] + "/"
    index = normalized.find(marker)
    if index >= 0:
        return normalized[index + len(marker):]
    return None


def is_plugin_protected(path, plugin_root):
    """Return True when the path holds a component of the plugin."""
    relative = relative_to_plugin(path, plugin_root)
    if relative is None:
        return False
    for rule in PLUGIN_PROTECTED:
        if rule.endswith("/"):
            if relative.startswith(rule):
                return True
        elif relative == rule or relative.endswith("/" + rule):
            return True
    return False


def development_mode(project_root):
    """Return True when the user opened the development mode of the plugin."""
    return (Path(project_root) / DEV_MODE_FILE).is_file()


def blocks_approval(content):
    """Return True when the content approves an artifact."""
    if not content:
        return False
    for line in content.splitlines():
        stripped = line.strip()
        if stripped.startswith("status:"):
            if stripped.split(":", 1)[1].strip().strip("'\"") == "approved":
                return True
        if stripped.startswith("approved_by:"):
            value = stripped.split(":", 1)[1].strip().strip("'\"")
            if value and value != "null":
                return True
    return False


def owner_phase(artifact):
    """Return the phase that owns the artifact. Return an empty string."""
    for phase, files in aisdlc.ARTIFACTS.items():
        if artifact in files:
            return phase
    return ""


def task_and_artifact(path, project_root):
    """Return the task id and the artifact of a path under aisdlc/docs/tasks."""
    normalized = path.replace("\\", "/")
    parts = normalized.split("/")
    if "tasks" not in parts:
        return "", ""
    index = len(parts) - 1 - parts[::-1].index("tasks")
    if index + 2 >= len(parts):
        return "", ""
    task_id = parts[index + 1]
    if not task_id.startswith("TASK-"):
        return "", ""
    return task_id, parts[index + 2]


def phase_may_write(path, project_root):
    """Return True when the current phase of the task owns the artifact.

    The phase that writes the artifact may write it. The other phases may not.
    """
    task_id, artifact = task_and_artifact(path, project_root)
    if not task_id:
        return False
    owner = owner_phase(artifact)
    if not owner:
        return False
    state = aisdlc.load_state(aisdlc.TASKS_DIR / task_id)
    if state is None:
        return False
    return state.get("current_phase") == owner


def tokens_of(segment):
    """Return the tokens of a segment of the command."""
    return [token.strip("\"'") for token in segment.split() if token.strip()]


def write_targets(command):
    """Return the paths that the command writes to.

    The function returns an empty list when the command holds no known writer.
    """
    targets = []

    for segment in SEGMENT_SPLIT.split(command):
        tokens = tokens_of(segment)
        if not tokens:
            continue

        for index, token in enumerate(tokens):
            base = token.strip("\"'")
            if base in (">", ">>"):
                if index + 1 < len(tokens):
                    targets.append(tokens[index + 1])
                continue
            if base in NEXT_TOKEN_OPERATORS:
                for follower in tokens[index + 1:]:
                    if not follower.startswith("-"):
                        targets.append(follower)
                        break
                continue
            if base in ALL_TOKEN_OPERATORS:
                targets.extend(token for token in tokens[index + 1:] if not token.startswith("-"))
                continue
            if base in LAST_TOKEN_OPERATORS:
                if base == "sed" and not any(token.startswith("-") and "i" in token for token in tokens):
                    continue
                candidates = [token for token in tokens[index + 1:] if not token.startswith("-")]
                if candidates:
                    targets.append(candidates[-1])
                continue
            if base == "dd":
                for follower in tokens[index + 1:]:
                    if follower.startswith("of="):
                        targets.append(follower[3:])
                continue

        for name, pattern in INLINE_PATH_OPERATORS.items():
            for match in pattern.finditer(segment):
                targets.append(match.group(1))
    return targets


def writes_protected(command, patterns, project_root, plugin_root=None):
    """Return True when the shell command writes a protected path.

    The patterns of the project match the path relative to the root of the
    project. The components of the plugin match the path relative to the root
    of the plugin. The rule of the plugin never reaches a folder of the user
    that holds the name of a component.

    A command that hides the path inside a variable holds no target. The
    function then reads the command as text.
    """
    if not command:
        return False
    targets = write_targets(command)
    if targets:
        for target in targets:
            resolved = resolve_path(target, project_root)
            if phase_may_write(resolved, project_root):
                continue
            relative = relative_to_project(resolved, project_root)
            if any(pattern.search(relative) for pattern in patterns):
                return True
            if plugin_root and is_plugin_protected(resolved, plugin_root):
                return True
        return False
    if not WRITE_PATTERN.search(command):
        return False
    normalized = command.replace("\\", "/")
    loose = to_patterns(load_policy(project_root)["paths"], anchored=False)
    return any(pattern.search(normalized) for pattern in loose)


TASK_PATTERN = re.compile(r"\bTASK-[A-Za-z0-9._-]+")
STATUS_PATTERN = re.compile(r"(?<![\w-])approved(?![\w-])")
RESET_PATTERN = re.compile(r"(?<![\w-])in_progress(?![\w-])")


def approval_command(command):
    """Return the task and the phase of a command that writes an approval.

    The function reads the whole command of the shell. It finds the script of
    the state by its name, the task by its id, and the status by the word
    'approved'. The phase is the first phase that follows the id of the task.
    The function returns a pair of empty strings when the command writes no
    approval.
    """
    text = command or ""
    index = text.rfind("advance-state")
    if index < 0:
        return "", ""
    tail = text[index:]
    if not STATUS_PATTERN.search(tail) and "--approved-by" not in tail:
        return "", ""
    match = TASK_PATTERN.search(tail)
    if not match:
        return "", ""
    task = match.group(0)
    phase = ""
    for token in tail[match.end():].split():
        clean = token.strip("\"',;:()")
        if clean in aisdlc.PHASES or clean == aisdlc.ROUTE:
            phase = clean
            break
    return task, phase


def reset_command(command):
    """Return the task and the phase of a command that resets the attempts.

    The function reads the whole command of the shell. It finds the script of
    the state by its name, the task by its id, and the status by the word
    'in_progress'. The phase is the first phase that follows the id of the
    task. The function returns a pair of empty strings when the command resets
    no counter.
    """
    text = command or ""
    index = text.rfind("advance-state")
    if index < 0:
        return "", ""
    tail = text[index:]
    if not RESET_PATTERN.search(tail):
        return "", ""
    match = TASK_PATTERN.search(tail)
    if not match:
        return "", ""
    task = match.group(0)
    phase = ""
    for token in tail[match.end():].split():
        clean = token.strip("\"',;:()")
        if clean in aisdlc.PHASES or clean == aisdlc.ROUTE:
            phase = clean
            break
    return task, phase


def reset_decision(command, mode):
    """Return the answer of the hook for a command that resets the attempts.

    The function returns None when the command resets no counter. The phase
    holds the status 'review_required' when the gate rejected its artifact.
    The user decides whether the phase runs again.
    """
    task_id, phase = reset_command(command)
    if not task_id or not phase:
        return None
    task_dir = aisdlc.TASKS_DIR / task_id
    if not task_dir.is_dir():
        return None
    state = aisdlc.load_state(task_dir) or {}
    record = (state.get("phases") or {}).get(phase) or {}
    if record.get("status") != "review_required":
        return None
    if aisdlc.mode_leaves_no_user(mode):
        return permission_decision(
            "deny",
            f"phase-gate: the command resets the attempts of the phase '{phase}' of the task "
            f"'{task_id}'. The mode '{mode}' leaves no user to answer. The user must run the command.",
        )
    return permission_decision(
        "ask",
        f"phase-gate: the command resets the attempts of the phase '{phase}' of the task "
        f"'{task_id}'. The user must decide.",
    )


def command_hash(command):
    """Return the hash of the command of the shell."""
    import hashlib

    return hashlib.sha256((command or "").encode("utf-8")).hexdigest()[:16]


def record_approval(task_id, phase, mode, tool_use_id="", command=""):
    """Write the request of the approval into the state of the task.

    The function returns the request. It returns None when the task holds no
    phase of that name.
    """
    task_dir = aisdlc.TASKS_DIR / task_id
    if not task_dir.is_dir():
        return None
    state_path = task_dir / "state.json"
    try:
        with store.task_lock(task_id):
            state = aisdlc.load_state(task_dir)
            if state is None:
                return None
            record = (state.get("phases") or {}).get(phase)
            if not isinstance(record, dict):
                return None
            path = aisdlc.artifact_of(task_dir, phase, record)
            stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            request = {
                "requested_at": stamp,
                "phase": phase,
                "artifact_hash": aisdlc.content_hash(path) if path else None,
                "permission_mode": str(mode or "default"),
                "script": "advance-state.py",
                "tool_use_id": str(tool_use_id or ""),
                "command_hash": command_hash(command),
                "confirmed_at": "",
            }
            record["approval_request"] = request
            state.setdefault("journal", []).append(
                {
                    "timestamp": stamp,
                    "phase": phase,
                    "from": record.get("status", "pending"),
                    "to": record.get("status", "pending"),
                    "actor": "hook",
                    "event": "approval_requested",
                    "tool_use_id": request["tool_use_id"],
                    "reason": "The hook asked the user for the approval of the phase.",
                    "evidence": [f"the hash of the artifact is '{request['artifact_hash']}'"],
                }
            )
            store.write_state_atomic(state_path, state)
    except (TimeoutError, OSError):
        return None
    return request


def call_failed(data):
    """Return True when the result of the call names a failure.

    The function reads the result of the tool call. The harness holds the code
    of the exit of the command. A call that failed confirms no request.
    """
    response = data.get("tool_response")
    if not isinstance(response, dict):
        return False
    if response.get("interrupted"):
        return True
    for key in ["exit_code", "returncode", "code"]:
        value = response.get(key)
        if isinstance(value, int) and value != 0:
            return True
    return False


def confirm_approval(command, data):
    """Confirm the request of the approval when the call that was asked about ran.

    The function returns the request. It returns None when no request waits
    for this call. A call that failed confirms no request.
    """
    task_id, phase = approval_command(command)
    if not task_id or not phase:
        return None
    if call_failed(data):
        return None
    task_dir = aisdlc.TASKS_DIR / task_id
    if not task_dir.is_dir():
        return None
    state_path = task_dir / "state.json"
    tool_use_id = str(data.get("tool_use_id") or "")
    try:
        with store.task_lock(task_id):
            state = aisdlc.load_state(task_dir)
            if state is None:
                return None
            record = (state.get("phases") or {}).get(phase)
            if not isinstance(record, dict):
                return None
            request = record.get("approval_request")
            if not isinstance(request, dict):
                return None
            if request.get("confirmed_at"):
                return request
            if tool_use_id and request.get("tool_use_id") != tool_use_id:
                return None
            stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            request["confirmed_at"] = stamp
            state.setdefault("journal", []).append(
                {
                    "timestamp": stamp,
                    "phase": phase,
                    "from": record.get("status", "pending"),
                    "to": record.get("status", "pending"),
                    "actor": "hook",
                    "event": "approval_confirmed",
                    "tool_use_id": request.get("tool_use_id", ""),
                    "reason": "The user approved the phase. The command ran.",
                    "evidence": [f"the hash of the artifact is '{request.get('artifact_hash')}'"],
                }
            )
            store.write_state_atomic(state_path, state)
    except (TimeoutError, OSError):
        return None
    return request


def permission_decision(decision, reason):
    """Return the answer of the hook that asks or denies the tool call."""
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": decision,
            "permissionDecisionReason": reason,
        }
    }


def approval_decision(command, mode, tool_use_id=""):
    """Return the answer of the hook for a command that writes an approval.

    The function returns None when the command writes no approval.
    """
    task_id, phase = approval_command(command)
    if not task_id:
        return None
    if aisdlc.mode_leaves_no_user(mode):
        return permission_decision(
            "deny",
            f"phase-gate: the command writes the approval of the phase '{phase}' of the task '{task_id}'. "
            f"The mode '{mode}' leaves no user to answer. The user must run the command.",
        )
    if not phase:
        return permission_decision(
            "deny",
            f"phase-gate: the command writes the approval of the task '{task_id}'. "
            f"The hook cannot read the phase of the command. The user must run the command.",
        )
    request = record_approval(task_id, phase, mode, tool_use_id, command)
    if request is None:
        return permission_decision(
            "deny",
            f"phase-gate: the task '{task_id}' holds no phase '{phase}'. "
            f"The command writes no approval.",
        )
    return permission_decision(
        "ask",
        f"phase-gate: the command writes the approval of the phase '{phase}' of the task '{task_id}'. "
        f"The hash of the artifact is '{request['artifact_hash']}'. "
        f"The user must approve the phase.",
    )


def main():
    utf8_output()
    project_root = resolve_project_root(sys.argv[1] if len(sys.argv) > 1 else "")
    plugin_root = resolve_plugin_root(sys.argv[2] if len(sys.argv) > 2 else "")

    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0

    tool = data.get("tool_name", "")
    tool_input = data.get("tool_input", {}) or {}
    event = data.get("hook_event_name", "PreToolUse")

    if tool in ["Bash", "PowerShell"] and event == "PostToolUse":
        confirm_approval(tool_input.get("command", ""), data)
        return 0

    if tool in ["Bash", "PowerShell"]:
        command = tool_input.get("command", "")
        patterns = to_root_patterns(load_policy(project_root)["paths"])
        plugin_blocked = not development_mode(project_root)
        if writes_protected(
            command, patterns, project_root, plugin_root if plugin_blocked else None
        ):
            print(
                "phase-gate: the command writes a protected path. The user must change it.",
                file=sys.stderr,
            )
            return 2
        decision = approval_decision(
            command, data.get("permission_mode", "default"), data.get("tool_use_id", "")
        )
        if decision:
            print(json.dumps(decision))
            return 0
        decision = reset_decision(command, data.get("permission_mode", "default"))
        if decision:
            print(json.dumps(decision))
        return 0

    path = tool_input.get("file_path", "")
    if not path:
        return 0

    resolved = resolve_path(path, project_root)

    content = tool_input.get("content") or tool_input.get("new_string") or ""
    if tool in ["Write", "Edit"] and blocks_approval(content):
        print(
            "phase-gate: the content approves an artifact. Only the user approves.",
            file=sys.stderr,
        )
        return 2

    patterns = to_root_patterns(load_policy(project_root)["paths"])
    owner_writes = phase_may_write(resolved, project_root)
    plugin_blocked = (
        is_plugin_protected(resolved, plugin_root)
        and not development_mode(project_root)
        and not owner_writes
    )
    relative = relative_to_project(resolved, project_root)
    if not owner_writes and (is_project_protected(relative, patterns) or plugin_blocked):
        print(f"phase-gate: the path '{resolved}' is protected. The user must change it.", file=sys.stderr)
        return 2

    return 0


if __name__ == "__main__":
    sys.exit(main())
