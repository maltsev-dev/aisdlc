#!/usr/bin/env python3
"""Moves the task to the next phase and records the transition.

The script takes the lock of the task. The lock keeps two sessions from
writing the state of the same task at the same time. The write replaces the
old file in one step.

Usage:
    python aisdlc/scripts/advance-state.py <TASK-ID> <phase> <status> [--actor NAME] [--approved-by NAME] [--commit SHA] [--notes TEXT] [--arm-next]
"""

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aisdlc  # noqa: E402
import cleanup  # noqa: E402
import store  # noqa: E402
import worktree as worktree_store  # noqa: E402


def update_front_matter(path, status, approved_by):
    """Write the status of the phase into the front matter of the artifact.

    The agent never writes an approval. The script writes the word of the user
    into the file, so the file shows the same truth as the state.
    """
    if not path.is_file():
        return False
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return False
    end = None
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            end = index
            break
    if end is None:
        return False

    value = approved_by if approved_by else "null"
    changed = False
    for index in range(1, end):
        stripped = lines[index].strip()
        newline = "\r\n" if lines[index].endswith("\r\n") else "\n"
        if stripped.startswith("status:"):
            lines[index] = f"status: {status}{newline}"
            changed = True
        elif stripped.startswith("approved_by:"):
            lines[index] = f"approved_by: {value}{newline}"
            changed = True
    if changed:
        path.write_text("".join(lines), encoding="utf-8")
    return changed


def sync_artifacts(task_dir, phase, status, approved_by):
    """Write the status of the phase into the artifacts of the phase."""
    front_status = "approved" if status in aisdlc.TERMINAL_STATUSES else "draft"
    for file_name in aisdlc.ARTIFACTS.get(phase, []):
        update_front_matter(task_dir / file_name, front_status, approved_by)


def journal_entry(phase, previous, status, actor, notes):
    """Return the journal entry of a transition."""
    return {
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "phase": phase,
        "from": previous,
        "to": status,
        "actor": actor,
        "reason": notes or "The phase moved.",
        "evidence": [],
    }


def arm_next_phase(state, phase, actor):
    """Mark the phase after the phase as queued. The phase waits for its trigger.

    The function returns the name of the armed phase. It returns an empty string
    when the phase is the last one of the routing.
    """
    target = aisdlc.next_phase(phase, state)
    if not target:
        return ""
    phases = state.setdefault("phases", {})
    entry = phases.setdefault(target, {"artifact": None, "inputs": [], "depends_on": []})
    previous = entry.get("status", "pending")
    entry["status"] = "queued"
    state["current_phase"] = target
    state.setdefault("journal", []).append(
        journal_entry(target, previous, "queued", actor, "The phase waits for its trigger.")
    )
    return target


def commit_is_valid(task_id, commit):
    """Return True when the branch of the task holds the commit.

    The check does nothing when the project holds no git repository or when the
    task holds no branch. The state keeps the value in both cases.
    """
    root = aisdlc.find_project_root()
    if not worktree_store.in_git_repository(root):
        return True
    branch = worktree_store.branch_of(task_id)
    if not worktree_store.ref_exists(root, branch):
        return True
    if not worktree_store.commit_exists(root, commit):
        return False
    return worktree_store.contains(root, branch, commit)


def approval_is_valid(task_dir, phase, record):
    """Return True when the request of the approval backs the status 'approved'.

    The function returns False and the reason when the state holds no request,
    when the mode of the request leaves no user, or when the hash of the
    artifact in the request differs from the hash of the artifact now.
    """
    request = record.get("approval_request") if isinstance(record, dict) else None
    if not request:
        return False, "the state holds no request of the approval"
    if request.get("consumed_at"):
        return False, "the request of the approval was already used"
    mode = request.get("permission_mode")
    if aisdlc.mode_leaves_no_user(mode):
        return False, f"the mode '{mode}' of the request leaves no user"
    path = aisdlc.artifact_of(task_dir, phase, record)
    if aisdlc.ARTIFACTS.get(phase) and path is None:
        return False, "the phase holds no artifact"
    current = aisdlc.content_hash(path) if path else None
    if request.get("artifact_hash") != current:
        return False, "the hash of the artifact in the request differs from the hash of the artifact now"
    return True, ""


def main():
    parser = argparse.ArgumentParser(description="Move the task to the next phase.")
    parser.add_argument("task_id")
    parser.add_argument("phase", choices=aisdlc.PHASES + [aisdlc.ROUTE])
    parser.add_argument("status", choices=aisdlc.STATUSES)
    parser.add_argument("--actor", default="agent")
    parser.add_argument("--approved-by", default=None)
    parser.add_argument("--commit", default=None)
    parser.add_argument("--notes", default="")
    parser.add_argument("--arm-next", action="store_true")
    args = parser.parse_args()

    task_dir = aisdlc.TASKS_DIR / args.task_id
    if not task_dir.is_dir():
        print(f"advance-state: the task '{args.task_id}' does not exist", file=sys.stderr)
        return 2

    state_path = task_dir / "state.json"

    try:
        with store.task_lock(args.task_id):
            try:
                state = json.loads(state_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                print(f"advance-state: the state of the task cannot be read ({exc})", file=sys.stderr)
                return 2

            current = state.get("current_phase")
            phases = state.get("phases", {})

            if args.status == "approved" and not args.approved_by:
                print("advance-state: the status needs --approved-by", file=sys.stderr)
                return 2

            if args.status == "approved":
                record = phases.get(args.phase) or {}
                valid, reason = approval_is_valid(task_dir, args.phase, record)
                if not valid:
                    print(
                        f"advance-state: the phase '{args.phase}' cannot hold the status 'approved'. "
                        f"{reason}. "
                        f"The rule: the hook asks the user and writes the request of the approval",
                        file=sys.stderr,
                    )
                    return 1

            if args.phase == aisdlc.ROUTE and args.status in ["approved", "completed"]:
                if not aisdlc.routed_phases(state):
                    print(
                        "advance-state: the phase 'route' needs the routing decision. "
                        "Run route-task.py with the flag --write",
                        file=sys.stderr,
                    )
                    return 2

            if args.commit and not commit_is_valid(args.task_id, args.commit):
                print(
                    f"advance-state: the commit '{args.commit}' is not in the branch of the task",
                    file=sys.stderr,
                )
                return 1

            if args.status == "review_required":
                count = int((phases.get(args.phase) or {}).get("attempts", 0) or 0) + 1
                if count > aisdlc.MAX_ATTEMPTS:
                    print(
                        f"advance-state: the phase '{args.phase}' has {count} attempts. The user must decide.",
                        file=sys.stderr,
                    )
                    return 1

            if current != args.phase and not aisdlc.allowed_transition(current, args.phase, state):
                print(
                    f"advance-state: the phase '{args.phase}' does not follow the phase '{current}'",
                    file=sys.stderr,
                )
                return 1

            if current != args.phase:
                for name in aisdlc.predecessors(args.phase, state):
                    status = (phases.get(name) or {}).get("status")
                    if status not in aisdlc.TERMINAL_STATUSES:
                        print(
                            f"advance-state: the phase '{name}' has the status '{status}'. The gate blocks the transition.",
                            file=sys.stderr,
                        )
                        return 1

            if args.phase == "verify" and args.status in ["approved", "completed"]:
                verdict = cleanup.check_task(args.task_id)
                if verdict["status"] == "junk":
                    names = ", ".join(verdict["paths"])
                    print(
                        f"advance-state: the task '{args.task_id}' holds the junk {names}. "
                        f"Run 'task.py cleanup {args.task_id}' before the close.",
                        file=sys.stderr,
                    )
                    return 1

            phase = phases.setdefault(args.phase, {"artifact": None, "inputs": [], "depends_on": []})
            previous_status = phase.get("status", "pending")
            phase["status"] = args.status
            attempts = int(phase.get("attempts", 0) or 0)
            if args.status == "review_required":
                attempts += 1
            phase["attempts"] = attempts
            if args.status in aisdlc.TERMINAL_STATUSES:
                path = aisdlc.artifact_of(task_dir, args.phase, phase)
                if path:
                    phase["content_hash"] = aisdlc.content_hash(path)
            request = phase.get("approval_request")
            if args.status == "approved" and isinstance(request, dict):
                request["consumed_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            if args.approved_by:
                phase["approved_by"] = args.approved_by
                phase["approved_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            if args.commit:
                phase["commit"] = args.commit
            if args.notes:
                phase["notes"] = args.notes

            state["current_phase"] = args.phase
            state["updated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%d")

            order = aisdlc.active_phases(state)
            if args.status in ["approved", "completed"] and order and order[-1] == args.phase:
                state["status"] = "completed"

            state.setdefault("journal", []).append(
                journal_entry(args.phase, previous_status, args.status, args.actor, args.notes)
            )

            armed = ""
            if args.arm_next:
                armed = arm_next_phase(state, args.phase, args.actor)

            store.write_state_atomic(state_path, state)
            sync_artifacts(task_dir, args.phase, args.status, phase.get("approved_by"))
    except TimeoutError as exc:
        print(f"advance-state: the task is locked ({exc})", file=sys.stderr)
        return 1

    print(f"advance-state: the task '{args.task_id}' is in the phase '{args.phase}' with the status '{args.status}'")
    if armed:
        print(f"advance-state: the phase '{armed}' waits for its trigger")
    return 0


if __name__ == "__main__":
    sys.exit(main())
