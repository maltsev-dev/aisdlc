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
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aisdlc  # noqa: E402
import cleanup  # noqa: E402
import store  # noqa: E402
import transition  # noqa: E402
import worktree as worktree_store  # noqa: E402

TASK_ID_PATTERN = re.compile(r"^TASK-\d+$")


def valid_task_id(task_id):
    """Return True when the id of the task holds the form of the framework."""
    return bool(TASK_ID_PATTERN.match(str(task_id or "")))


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


def stale_markers(task_dir, phase):
    """Return the names of the artifacts of the phase that kept the marker of the template.

    The phase wrote its artifact when the body of the file differs from the
    body of the template of the plugin. The marker of a file that holds no
    result stays. The gate of the next phase blocks that file.
    """
    names = []
    for file_name in aisdlc.ARTIFACTS.get(phase, []):
        path = task_dir / file_name
        if not path.is_file():
            continue
        if aisdlc.artifact_is_untouched(task_dir, file_name):
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        if aisdlc.TEMPLATE_MARKER in text:
            names.append(file_name)
    return names


def commit_is_valid(task_id, commit):
    """Return True when the branch of the task holds the commit.

    The check does nothing when the project holds no git repository or when the
    task holds no branch. The state keeps the value in both cases.
    """
    root = aisdlc.find_project_root()
    if not worktree_store.in_git_repository(root):
        return True
    state = aisdlc.load_state(aisdlc.TASKS_DIR / task_id) or {}
    branch = state.get("branch") or worktree_store.branch_of(task_id)
    if not worktree_store.ref_exists(root, branch):
        return True
    if not worktree_store.commit_exists(root, commit):
        return False
    return worktree_store.contains(root, branch, commit)


def arm_repair_phase(state, task_dir, actor):
    """Arm the phase that repairs the findings of the review. Return the name of the phase.

    The phase `verify` holds the status `review_required` while the review holds
    the open findings. The task returns to the phase `implement`, because the
    repair of a finding changes the code. The function arms the phase when the
    task holds it. It returns an empty string when the task holds no phase
    `implement` or when the routing skips the phase.
    """
    target = "implement"
    phases = state.get("phases") or {}
    record = phases.get(target)
    if not isinstance(record, dict):
        return ""
    if record.get("status") == "skipped":
        return ""
    transition.apply_phase_status(
        state,
        task_dir,
        target,
        "queued",
        actor=actor,
        notes="The phase waits for the repair of the findings of the review.",
    )
    return target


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

    if not valid_task_id(args.task_id):
        print(
            f"advance-state: the task id '{args.task_id}' is invalid. "
            f"The rule: the id of a task holds the form 'TASK-001'",
            file=sys.stderr,
        )
        return 2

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

            if args.status in ["queued", "pending"] and (
                (phases.get(args.phase) or {}).get("status") in aisdlc.TERMINAL_STATUSES
            ):
                print(
                    f"advance-state: the phase '{args.phase}' holds the status "
                    f"'{((phases.get(args.phase) or {}).get('status'))}'. "
                    f"The status '{args.status}' reopens a closed phase. "
                    f"The rule: a closed phase moves to the status 'review_required' or 'rejected'",
                    file=sys.stderr,
                )
                return 1

            if args.status == "skipped" and args.phase in aisdlc.routed_phases(state):
                print(
                    f"advance-state: the phase '{args.phase}' runs in the routing of the task. "
                    f"The status 'skipped' closes a phase that the routing leaves out. "
                    f"The rule: the router marks the phases that it skips",
                    file=sys.stderr,
                )
                return 1

            if args.status == "review_required":
                count = int((phases.get(args.phase) or {}).get("attempts", 0) or 0)
                if count + 1 > aisdlc.MAX_ATTEMPTS:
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

            if args.status in aisdlc.TERMINAL_STATUSES:
                stale = stale_markers(task_dir, args.phase)
                if stale:
                    print(
                        f"advance-state: the artifact '{stale[0]}' of the phase '{args.phase}' "
                        f"holds the marker of the template. "
                        f"The rule: the phase wrote its artifact. The file holds no marker. "
                        f"The marker is '{aisdlc.TEMPLATE_MARKER}'",
                        file=sys.stderr,
                    )
                    return 1

            changed, reason = transition.apply_phase_status(
                state,
                task_dir,
                args.phase,
                args.status,
                actor=args.actor,
                notes=args.notes,
                approved_by=args.approved_by,
                commit=args.commit,
            )
            if not changed:
                print(
                    f"advance-state: the phase '{args.phase}' cannot hold the status '{args.status}'. "
                    f"{reason}. "
                    f"The rule: the hook asks the user and writes the request of the approval",
                    file=sys.stderr,
                )
                return 1

            record = state["phases"][args.phase]
            if args.status == "in_progress":
                record["attempts"] = 0

            armed = ""
            if args.status == "review_required" and args.phase == "verify":
                armed = arm_repair_phase(state, task_dir, args.actor)
            if args.arm_next:
                armed = transition.arm_next_phase(state, task_dir, args.phase, args.actor)

            store.write_state_atomic(state_path, state)
            sync_artifacts(task_dir, args.phase, args.status, state["phases"][args.phase].get("approved_by"))
    except TimeoutError as exc:
        print(f"advance-state: the task is locked ({exc})", file=sys.stderr)
        return 1
    except transition.ApprovalError as exc:
        print(
            f"advance-state: the state breaks the rule of the approval ({exc}). "
            f"The rule: the hook asks the user and writes the request of the approval",
            file=sys.stderr,
        )
        return 1

    print(f"advance-state: the task '{args.task_id}' is in the phase '{args.phase}' with the status '{args.status}'")
    if armed:
        print(f"advance-state: the phase '{armed}' waits for its trigger")
    return 0


if __name__ == "__main__":
    sys.exit(main())
