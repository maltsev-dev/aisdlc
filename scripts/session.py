#!/usr/bin/env python3
"""Resolves the task of a session and stores the binding of a session.

The module holds the session store and the order of the task resolution.
The status line, the phase gate, and the task CLI import it.
It uses the standard library only.
"""

import json
import os
from datetime import datetime, timezone
from pathlib import Path

import aisdlc

ROOT = aisdlc.ROOT
SESSIONS_DIR = ROOT / ".claude" / "aisdlc" / "sessions"
DEFAULT_POINTER = ROOT / ".claude" / "current-task"

SESSION_ENV_NAMES = ["CLAUDE_CODE_SESSION_ID", "CLAUDE_SESSION_ID", "AISDLC_SESSION"]
TASK_ENV_NAME = "AISDLC_TASK"


def now():
    """Return the current UTC time in the format of the journal."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def current_session_id(explicit=None):
    """Return the id of the session. Return an empty string when the id is unknown."""
    if explicit:
        return str(explicit).strip()
    for name in SESSION_ENV_NAMES:
        value = os.environ.get(name, "").strip()
        if value:
            return value
    return ""


def binding_path(session_id):
    """Return the path of the binding file of the session."""
    return SESSIONS_DIR / f"{session_id}.json"


def read_binding(session_id):
    """Return the task id of the session. Return an empty string when the binding is missing.

    The function accepts the short form of the id. It returns the binding only
    when the short form names one file.
    """
    if not session_id:
        return ""
    path = binding_path(session_id)
    if not path.is_file():
        path = match_short_id(session_id)
        if path is None:
            return ""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return ""
    return str(data.get("task") or "").strip()


def match_short_id(session_id):
    """Return the file of the binding that starts with the short id. Return None."""
    if not SESSIONS_DIR.is_dir():
        return None
    clean = "".join(char for char in session_id if char.isalnum() or char == "-")
    if not clean:
        return None
    matches = sorted(SESSIONS_DIR.glob(f"{clean}*.json"))
    if len(matches) != 1:
        return None
    return matches[0]


def write_binding(session_id, task_id, name=""):
    """Store the binding of the session. Return the path of the file."""
    SESSIONS_DIR.mkdir(parents=True, exist_ok=True)
    data = {
        "session_id": session_id,
        "task": task_id,
        "name": name,
        "updated_at": now(),
    }
    path = binding_path(session_id)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


def remove_binding(session_id):
    """Delete the binding of the session. Return True when a file was deleted."""
    path = binding_path(session_id)
    if not path.is_file():
        return False
    path.unlink()
    return True


def list_bindings():
    """Return the map of session id to task id. The map holds every stored binding.

    The map skips the bindings of the tasks that do not exist.
    """
    bindings = {}
    if not SESSIONS_DIR.is_dir():
        return bindings
    for path in sorted(SESSIONS_DIR.glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        session_id = str(data.get("session_id") or path.stem).strip()
        task = str(data.get("task") or "").strip()
        if session_id and task and (aisdlc.TASKS_DIR / task).is_dir():
            bindings[session_id] = task
    return bindings


def active_task_ids():
    """Return the ids of the tasks that run. The list holds the active and the blocked tasks."""
    result = []
    for task_dir in aisdlc.find_tasks():
        state = aisdlc.load_state(task_dir)
        if state is None:
            continue
        if state.get("status") in ["active", "blocked"]:
            result.append(task_dir.name)
    return result


def default_task():
    """Return the task of the pointer of the project. Return an empty string."""
    if not DEFAULT_POINTER.is_file():
        return ""
    return DEFAULT_POINTER.read_text(encoding="utf-8").strip()


def resolve_task(session_id=None):
    """Return the task id of the session.

    The order is the binding of the session, the environment, the pointer of
    the project, and the only active task of the repository. The binding wins
    because the user changes it at runtime with the skill `task`.
    """
    bound = read_binding(current_session_id(session_id))
    if bound and (aisdlc.TASKS_DIR / bound).is_dir():
        return bound

    env = os.environ.get(TASK_ENV_NAME, "").strip()
    if env and (aisdlc.TASKS_DIR / env).is_dir():
        return env

    pointer = default_task()
    if pointer and (aisdlc.TASKS_DIR / pointer).is_dir():
        return pointer

    active = active_task_ids()
    if len(active) == 1:
        return active[0]
    return ""


def prune_bindings(days=7):
    """Delete the bindings that are old. Return the list of the deleted session ids."""
    deleted = []
    if not SESSIONS_DIR.is_dir():
        return deleted
    limit = datetime.now(timezone.utc).timestamp() - days * 86400
    for path in sorted(SESSIONS_DIR.glob("*.json")):
        try:
            if path.stat().st_mtime < limit:
                path.unlink()
                deleted.append(path.stem)
        except OSError:
            continue
    return deleted
