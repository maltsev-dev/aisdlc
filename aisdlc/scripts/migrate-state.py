#!/usr/bin/env python3
"""Raises a task to the current version of the state.

The script takes the lock of the task. The lock keeps two sessions from
writing the state of the same task at the same time. The write replaces the
old file in one step.

Usage:
    python aisdlc/scripts/migrate-state.py <TASK-ID>
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aisdlc  # noqa: E402
import store  # noqa: E402


def artifact_of(task_dir, phase, record):
    """Return the path of the artifact of the phase. Return an empty path when it misses."""
    names = [record.get("artifact")] if record.get("artifact") else []
    names.extend(aisdlc.ARTIFACTS.get(phase, []))
    for name in names:
        if name and (task_dir / name).is_file():
            return task_dir / name
    return task_dir / "missing"


def main():
    if len(sys.argv) < 2:
        print("migrate-state: the task id is missing", file=sys.stderr)
        return 2

    task_id = sys.argv[1]
    task_dir = aisdlc.TASKS_DIR / task_id
    if not task_dir.is_dir():
        print(f"migrate-state: the task '{task_id}' does not exist", file=sys.stderr)
        return 2

    state_path = task_dir / "state.json"

    try:
        with store.task_lock(task_id):
            state = json.loads(state_path.read_text(encoding="utf-8"))
            version = aisdlc.schema_version(state)
            if version >= aisdlc.STATE_VERSION:
                print(f"migrate-state: the task '{task_id}' holds the version {version}")
                return 0
            state["schema_version"] = aisdlc.STATE_VERSION
            stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            for name, phase in (state.get("phases") or {}).items():
                if not isinstance(phase, dict):
                    continue
                if phase.get("status") != "approved":
                    phase.setdefault("approval_request", None)
                    continue
                phase["approval_request"] = {
                    "requested_at": stamp,
                    "artifact_hash": aisdlc.content_hash(artifact_of(task_dir, name, phase)),
                    "permission_mode": "migrated",
                    "script": "migrate-state.py",
                }
            state["updated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%d")
            store.write_state_atomic(state_path, state)
    except TimeoutError as exc:
        print(f"migrate-state: the task is locked ({exc})", file=sys.stderr)
        return 1

    print(f"migrate-state: the task '{task_id}' holds the version {aisdlc.STATE_VERSION}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
