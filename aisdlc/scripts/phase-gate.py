#!/usr/bin/env python3
"""Checks whether the task may enter the next phase.

Usage:
    python ${CLAUDE_PLUGIN_ROOT}/scripts/phase-gate.py check <TASK-ID> <phase>
    python ${CLAUDE_PLUGIN_ROOT}/scripts/phase-gate.py report
"""

import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aisdlc  # noqa: E402
import worktree as worktree_store  # noqa: E402

SCRIPTS = Path(__file__).resolve().parent
VALIDATORS = [
    "validate-state.py",
    "validate-artifacts.py",
    "validate-traceability.py",
    "validate-phase-graph.py",
]


def run_validator(name):
    """Run a validator script. Return its exit code, its errors, and its skipped checks."""
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), SCRIPTS / name)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if not hasattr(module, "check_all"):
        return module.main(), [], []
    errors, skipped = module.check_all()
    return (1 if errors else 0), errors, skipped


def run_all_validators():
    """Run every validator. Return the failed names, the errors, and the skipped checks."""
    failed = []
    errors = []
    skipped = []
    for name in VALIDATORS:
        code, more_errors, more_skipped = run_validator(name)
        if code != 0:
            failed.append(name)
        errors.extend(more_errors)
        skipped.extend(more_skipped)
    return failed, errors, skipped


def git_blockers(task_id, target):
    """Return the reasons that the git of the task blocks the transition.

    The gate of the phase 'verify' reads the branch of the task. The branch
    must hold the trunk, so the review and the merge of the user meet no
    conflict that the task could have avoided.
    """
    blockers = []
    root = aisdlc.find_project_root()
    if not worktree_store.in_git_repository(root):
        return blockers

    branch = worktree_store.branch_of(task_id)
    if not worktree_store.ref_exists(root, branch):
        blockers.append(
            f"the branch '{branch}' does not exist. Run 'task.py worktree {task_id}'"
        )
        return blockers

    if target != "verify":
        return blockers

    trunk = worktree_store.trunk_of(root)
    if not trunk:
        return blockers

    if not worktree_store.contains(root, branch, trunk):
        behind = worktree_store.commits_between(root, branch, trunk)
        blockers.append(
            f"the branch '{branch}' is behind the trunk '{trunk}' by {behind} commit(s). "
            f"Run 'task.py sync {task_id}'"
        )
    return blockers


def map_blockers(target):
    """Return the reasons that the map of the paths blocks the transition.

    The phase 'route' prepares the project. The gate reports no blocker
    about the map for that phase. The gate reads the map of the project.
    It never reads the map of the plugin.
    """
    if target == aisdlc.ROUTE:
        return []
    status = aisdlc.domain_map_status()
    if status == "missing":
        return [
            "the map of the paths is missing. "
            "The phase route prepares the project and the user confirms the classes of the paths "
            f"in '{aisdlc.DOMAIN_MAP_PATH}'"
        ]
    if status == "template":
        return [
            "the map of the paths holds the marker of the template. "
            f"The user confirms the classes of the paths in '{aisdlc.DOMAIN_MAP_PATH}'"
        ]
    return []


def check_transition(task_id, target):
    """Return the list of the reasons that block the transition."""
    blockers = []
    task_dir = aisdlc.TASKS_DIR / task_id
    if not task_dir.is_dir():
        return [f"the task '{task_id}' does not exist"]

    state = aisdlc.load_state(task_dir)
    if state is None:
        return [f"the task '{task_id}' has no valid state.json"]

    current = state.get("current_phase")
    if target != aisdlc.ROUTE and not aisdlc.routed_phases(state):
        blockers.append(
            "the task waits for the router. "
            "The rule: the router decides the phases of the task before any phase starts"
        )
    blockers.extend(map_blockers(target))
    if not aisdlc.allowed_transition(current, target, state):
        blockers.append(f"the phase '{target}' does not follow the phase '{current}'")

    phases = state.get("phases", {})
    for name in aisdlc.predecessors(target, state):
        status = phases.get(name, {}).get("status")
        if status == "review_required":
            count = aisdlc.attempts_of(state, name)
            if count >= aisdlc.MAX_ATTEMPTS:
                blockers.append(
                    f"the phase '{name}' has {count} attempts. The user must decide."
                )
            else:
                blockers.append(
                    f"the phase '{name}' produced an artifact that the gate rejected. "
                    f"Return to the phase '{name}'. The attempt {count} of {aisdlc.MAX_ATTEMPTS}."
                )
        elif status not in ["approved", "completed", "skipped"]:
            blockers.append(f"the phase '{name}' has the status '{status}'")

    returning = phases.get(current, {}).get("status") == "review_required"
    for file_name in aisdlc.ARTIFACTS.get(target, []):
        path = aisdlc.artifact_path(task_dir, file_name)
        if path.is_file():
            meta = aisdlc.read_front_matter(path)
            if meta.get("status") == "approved" and not returning:
                blockers.append(f"the artifact '{file_name}' is already approved")

    previous_phases = aisdlc.predecessors(target, state)
    for name in previous_phases:
        if not aisdlc.artifact_must_exist(state, name):
            continue
        for file_name in aisdlc.ARTIFACTS.get(name, []):
            path = aisdlc.artifact_path(task_dir, file_name)
            if not path.is_file():
                blockers.append(
                    f"the file '{file_name}' of the phase '{name}' is missing. "
                    f"The rule: the phase '{name}' runs before the phase '{target}'. "
                    f"Its artifact must exist"
                )

    failed, errors, skipped = run_all_validators()
    if failed:
        blockers.append(f"the validators failed: {', '.join(failed)}")
        for error in errors[:5]:
            blockers.append(error)

    for record in skipped:
        if record.get("task") != task_id:
            continue
        if record["phase"] not in previous_phases:
            continue
        blockers.append(
            f"the check of the phase '{record['phase']}' did not run. "
            f"{record['reason']}. "
            f"The rule: the phase '{record['phase']}' runs before the phase '{target}'"
        )

    blockers.extend(git_blockers(task_id, target))

    return blockers


def report():
    """Print the state of every task."""
    tasks = aisdlc.find_tasks()
    if not tasks:
        print("phase-gate: no task found")
        return 0

    for task_dir in tasks:
        state = aisdlc.load_state(task_dir)
        if state is None:
            print(f"{task_dir.name}: the state is missing")
            continue
        print(f"{task_dir.name}: the phase is '{state.get('current_phase')}', the task is '{state.get('status')}'")
        phases = state.get("phases", {})
        route_status = phases.get(aisdlc.ROUTE, {}).get("status", "")
        if not route_status:
            route_status = "approved" if aisdlc.routed_phases(state) else "queued"
        for name in [aisdlc.ROUTE] + aisdlc.PHASES:
            status = route_status if name == aisdlc.ROUTE else phases.get(name, {}).get("status", "unknown")
            print(f"  {name}: {status}")

    return 0


def main():
    if len(sys.argv) < 2:
        return report()

    command = sys.argv[1]
    if command == "report":
        return report()

    if command == "check":
        if len(sys.argv) < 4:
            print("phase-gate: the task id and the phase are missing", file=sys.stderr)
            return 2
        task_id, target = sys.argv[2], sys.argv[3]
        blockers = check_transition(task_id, target)
        if blockers:
            for blocker in blockers:
                print(f"BLOCKED: {blocker}", file=sys.stderr)
            return 1
        print(f"phase-gate: the task '{task_id}' may enter the phase '{target}'")
        return 0

    print(f"phase-gate: the command '{command}' is unknown", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
