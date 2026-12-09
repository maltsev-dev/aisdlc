#!/usr/bin/env python3
"""Checks the state.json file of every task.

The script checks the schema, the phase statuses, and the phase order.
Every message carries the rule that it breaks and the form that passes.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aisdlc  # noqa: E402

PHASE_KEYS = ["status", "artifact", "inputs", "depends_on", "approved_by"]
SIZES = ["trivial", "small", "medium", "large"]
REQUIRED_KEYS = ["task_id", "status", "current_phase", "phases", "journal"]
SCHEMA_PATH = aisdlc.PLUGIN_ROOT / "schemas" / "state.schema.json"


def load_schema():
    """Return the schema of the state. Return an empty dict when it misses."""
    if not SCHEMA_PATH.is_file():
        return {}
    try:
        return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}


def check_against_the_schema(task_dir, state):
    """Check the state against the schema of the framework.

    The schema holds the contract of the state file. The function checks the
    required keys, the known properties, and the enumerations. A field that
    the code writes outside the schema fails the check.
    """
    schema = load_schema()
    if not schema:
        return []

    errors = []
    properties = schema.get("properties") or {}

    for key in schema.get("required") or []:
        if key not in state:
            errors.append(
                f"{task_dir.name}: the key '{key}' is missing in state.json. "
                f"The rule: the schema of the state requires the key '{key}'"
            )
    for key in state:
        if key not in properties:
            errors.append(
                f"{task_dir.name}: the key '{key}' sits in state.json. "
                f"The rule: the schema of the state holds no such key"
            )

    for key, field in [("status", "status"), ("current_phase", "current_phase")]:
        allowed = (properties.get(field) or {}).get("enum") or []
        if allowed and state.get(key) not in allowed:
            errors.append(
                f"{task_dir.name}: the key '{key}' holds '{state.get(key)}'. "
                f"The rule: the schema of the state holds the values {', '.join(allowed)}"
            )

    phase_schema = (properties.get("phases") or {}).get("additionalProperties") or {}
    known = phase_schema.get("properties") or {}
    for name, record in (state.get("phases") or {}).items():
        if not isinstance(record, dict):
            continue
        for key in phase_schema.get("required") or []:
            if key not in record:
                errors.append(
                    f"{task_dir.name}: the phase '{name}' holds no key '{key}'. "
                    f"The rule: the schema of the state requires the key '{key}'"
                )
        for key in record:
            if key not in known:
                errors.append(
                    f"{task_dir.name}: the phase '{name}' holds the key '{key}'. "
                    f"The rule: the schema of the state holds no such key"
                )
        allowed = (known.get("status") or {}).get("enum") or []
        if allowed and record.get("status") not in allowed:
            errors.append(
                f"{task_dir.name}: the phase '{name}' holds the status "
                f"'{record.get('status')}'. The rule: the schema of the state holds the values "
                f"{', '.join(allowed)}"
            )

    entry_schema = ((properties.get("journal") or {}).get("items") or {})
    known_entry = entry_schema.get("properties") or {}
    for entry in state.get("journal") or []:
        if not isinstance(entry, dict):
            continue
        for key in entry_schema.get("required") or []:
            if key not in entry:
                errors.append(
                    f"{task_dir.name}: a journal entry lacks the key '{key}'. "
                    f"The rule: the schema of the state requires the key '{key}'"
                )
        for key in entry:
            if key not in known_entry:
                errors.append(
                    f"{task_dir.name}: a journal entry holds the key '{key}'. "
                    f"The rule: the schema of the state holds no such key"
                )

    routing_schema = properties.get("routing") or {}
    known_routing = routing_schema.get("properties") or {}
    routing = state.get("routing")
    if isinstance(routing, dict):
        for key in routing_schema.get("required") or []:
            if key not in routing:
                errors.append(
                    f"{task_dir.name}: the routing holds no key '{key}'. "
                    f"The rule: the schema of the state requires the key '{key}'"
                )
        for key in routing:
            if key not in known_routing:
                errors.append(
                    f"{task_dir.name}: the routing holds the key '{key}'. "
                    f"The rule: the schema of the state holds no such key"
                )
    return errors


def check_routing(task_dir, routing, phases):
    """Check the routing decision of the task."""
    errors = []
    if not isinstance(routing, dict):
        return [
            f"{task_dir.name}: the key 'routing' must be an object. "
            f"The rule: the routing holds the type, the size, and the phase list"
        ]

    if not routing.get("type"):
        errors.append(
            f"{task_dir.name}: the routing has no type. "
            f"The rule: the routing names the type of the task"
        )
    if routing.get("size") not in SIZES:
        errors.append(
            f"{task_dir.name}: the routing size '{routing.get('size')}' is unknown. "
            f"The rule: the size is one of {', '.join(SIZES)}"
        )

    phases_list = routing.get("phases")
    if not isinstance(phases_list, list) or not phases_list:
        errors.append(
            f"{task_dir.name}: the routing has no phase list. "
            f"The rule: the routing names every phase of the task"
        )
        return errors

    order = [phase for phase in aisdlc.PHASES if phase in phases_list]
    if order != list(phases_list):
        errors.append(
            f"{task_dir.name}: the routing phase list does not follow the phase order. "
            f"The order is: {', '.join(aisdlc.PHASES)}"
        )

    for name in phases_list:
        if name not in aisdlc.PHASES:
            errors.append(
                f"{task_dir.name}: the routing holds the unknown phase '{name}'. "
                f"The rule: a phase of the routing is one of {', '.join(aisdlc.PHASES)}"
            )
            continue
        status = phases.get(name, {}).get("status")
        if status == "skipped":
            errors.append(
                f"{task_dir.name}: the routing holds the phase '{name}' but its status is skipped. "
                f"The rule: a skipped phase stays out of the phase list"
            )

    return errors


def has_transition(journal, phase, status):
    """Return True when the journal holds a transition to the status of the phase."""
    for entry in journal:
        if not isinstance(entry, dict):
            continue
        if entry.get("phase") == phase and entry.get("to") == status:
            return True
    return False


def has_confirmation(journal, phase, tool_use_id):
    """Return True when the journal holds the confirmation of the hook for the call.

    The confirmation names the id of the call that the hook asked about. The
    function returns False when the id is empty, because a request without an
    id names no call.
    """
    if not tool_use_id:
        return False
    for entry in journal:
        if not isinstance(entry, dict):
            continue
        if entry.get("phase") != phase:
            continue
        if entry.get("event") != "approval_confirmed":
            continue
        if entry.get("tool_use_id") == tool_use_id:
            return True
    return False


def check_approvals(task_dir, state, phases, journal):
    """Check the approvals of the task against the journal of the hook.

    Every phase that holds the status 'approved' must hold a transition in the
    journal. A phase of the version 2 must hold a request of the approval. The
    journal must hold the confirmation of the hook with the id of the call that
    the request holds. A direct write of the state file cannot add that record
    without leaving a trace, so the check of the pipeline catches it.
    """
    errors = []
    version = aisdlc.schema_version(state)
    for name, record in phases.items():
        if not isinstance(record, dict):
            continue
        if record.get("status") == "completed" and aisdlc.human_gate(name):
            errors.append(
                f"{task_dir.name}: the phase '{name}' has the status 'completed' and needs the "
                f"decision of the user. "
                f"The rule: the phase '{name}' closes with the status 'approved'"
            )
            continue
        if record.get("status") != "approved":
            continue
        if not has_transition(journal, name, "approved"):
            errors.append(
                f"{task_dir.name}: the phase '{name}' has the status 'approved' and the journal "
                f"holds no transition to it. "
                f"The rule: the journal records every transition of the task"
            )
        request = record.get("approval_request")
        if not request:
            if version >= aisdlc.STATE_VERSION:
                errors.append(
                    f"{task_dir.name}: the phase '{name}' has the status 'approved' and holds no request. "
                    f"The rule: a phase of the version {aisdlc.STATE_VERSION} with the status 'approved' "
                    f"holds the request of the approval"
                )
            continue
        if request.get("permission_mode") == aisdlc.MIGRATED_MODE:
            continue
        if not request.get("confirmed_at"):
            errors.append(
                f"{task_dir.name}: the phase '{name}' has the status 'approved' and its request was "
                f"not confirmed. "
                f"The rule: the request of the approval is confirmed by the harness when the command runs"
            )
            continue
        if version < aisdlc.STATE_VERSION:
            continue
        if not has_confirmation(journal, name, request.get("tool_use_id")):
            errors.append(
                f"{task_dir.name}: the phase '{name}' has the status 'approved' and the journal holds "
                f"no confirmation of the hook for the call '{request.get('tool_use_id')}'. "
                f"The rule: the hook writes the confirmation when the call that it asked about ran"
            )
    return errors


def check_task(task_dir):
    errors = []
    state_path = task_dir / "state.json"
    if not state_path.is_file():
        return [
            f"{task_dir.name}: the file state.json is missing. "
            f"The rule: every task holds a state.json"
        ]

    try:
        state = json.loads(state_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [
            f"{task_dir.name}: the file state.json is invalid JSON ({exc}). "
            f"The rule: the state holds valid JSON"
        ]

    errors.extend(check_against_the_schema(task_dir, state))

    for key in REQUIRED_KEYS:
        if key not in state:
            errors.append(
                f"{task_dir.name}: the key '{key}' is missing in state.json. "
                f"The rule: the state holds the keys {', '.join(REQUIRED_KEYS)}"
            )

    if state.get("task_id") != task_dir.name:
        errors.append(
            f"{task_dir.name}: the key 'task_id' does not match the directory name. "
            f"The rule: the key 'task_id' holds the name of the directory"
        )

    if state.get("status") not in aisdlc.TASK_STATUSES:
        errors.append(
            f"{task_dir.name}: the task status '{state.get('status')}' is unknown. "
            f"The rule: the status of the task is one of {', '.join(aisdlc.TASK_STATUSES)}"
        )

    current = state.get("current_phase")
    if current not in aisdlc.PHASES and current != aisdlc.ROUTE:
        errors.append(
            f"{task_dir.name}: the current phase '{current}' is unknown. "
            f"The rule: the current phase is one of {', '.join([aisdlc.ROUTE] + aisdlc.PHASES)}"
        )

    phases = state.get("phases", {})
    if not isinstance(phases, dict):
        errors.append(
            f"{task_dir.name}: the key 'phases' must be an object. "
            f"The rule: the key 'phases' maps every phase to its state"
        )
        return errors

    names = list(aisdlc.PHASES)
    if aisdlc.ROUTE in phases:
        names.append(aisdlc.ROUTE)
    elif not state.get("routing"):
        errors.append(
            f"{task_dir.name}: the phase 'route' is missing in state.json. "
            f"The rule: a task that waits for the router holds the phase 'route'"
        )

    for name in names:
        if name not in phases:
            errors.append(
                f"{task_dir.name}: the phase '{name}' is missing in state.json. "
                f"The rule: the key 'phases' holds every phase of the framework"
            )
            continue
        phase = phases[name]
        if not isinstance(phase, dict):
            errors.append(
                f"{task_dir.name}: the phase '{name}' must be an object. "
                f"The rule: the state of a phase is an object"
            )
            continue
        for key in PHASE_KEYS:
            if key not in phase:
                errors.append(
                    f"{task_dir.name}: the phase '{name}' lacks the key '{key}'. "
                    f"The rule: the state of a phase holds the keys {', '.join(PHASE_KEYS)}"
                )
        status = phase.get("status")
        if status not in aisdlc.STATUSES:
            errors.append(
                f"{task_dir.name}: the phase '{name}' has the unknown status '{status}'. "
                f"The rule: the status of a phase is one of {', '.join(aisdlc.STATUSES)}"
            )
        attempts = phase.get("attempts", 0)
        if not isinstance(attempts, int) or attempts < 0:
            errors.append(
                f"{task_dir.name}: the phase '{name}' has the wrong number of attempts. "
                f"The rule: the key 'attempts' holds a number that starts at 0"
            )
        if status == "approved" and not phase.get("approved_by"):
            errors.append(
                f"{task_dir.name}: the phase '{name}' has no approved_by. "
                f"The rule: an approved phase names the person who approved it"
            )

    if current in aisdlc.PHASES and isinstance(phases, dict):
        current_status = phases.get(current, {}).get("status")
        if current_status in ["blocked", "skipped"]:
            errors.append(
                f"{task_dir.name}: the current phase '{current}' has the status '{current_status}'. "
                f"The rule: the current phase is never blocked and never skipped"
            )

    routing = state.get("routing")
    if routing is not None:
        errors.extend(check_routing(task_dir, routing, phases))

    journal = state.get("journal", [])
    if not isinstance(journal, list):
        errors.append(
            f"{task_dir.name}: the key 'journal' must be a list. "
            f"The rule: the key 'journal' holds the transitions of the task"
        )
    else:
        for entry in journal:
            for key in ["timestamp", "phase", "from", "to", "actor"]:
                if key not in entry:
                    errors.append(
                        f"{task_dir.name}: a journal entry lacks the key '{key}'. "
                        f"The rule: a journal entry holds the keys timestamp, phase, from, to, and actor"
                    )
        errors.extend(check_approvals(task_dir, state, phases, journal))

    return errors


def check_all():
    """Check every task. Return the errors and the skipped checks."""
    errors = []
    skipped = []
    for task_dir in aisdlc.find_tasks():
        errors.extend(check_task(task_dir))
    return errors, skipped


def main():
    tasks = aisdlc.find_tasks()
    if not tasks:
        print("validate-state: no task found")
        return 0

    errors = []
    for task_dir in tasks:
        errors.extend(check_task(task_dir))

    for error in errors:
        print(f"ERROR: {error}")

    if errors:
        print(f"validate-state: FAILED ({len(errors)} errors)")
        return 1

    print(f"validate-state: OK ({len(tasks)} tasks)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
