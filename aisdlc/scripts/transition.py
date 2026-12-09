#!/usr/bin/env python3
"""Changes the status of a phase in the state of a task.

The module holds the rule of the approval and the rule of the transition. The
script `advance-state.py` calls the function that changes the status. Every
path that changes the status calls the same function, so another way to run
the script cannot skip the rule.

The module holds the check of a written state too. The function
`check_written_state` refuses a state that holds an approval without a request
that backs it. The function `write_state_atomic` of the module `store` calls
the check before the write.

It uses the standard library only.
"""

from datetime import datetime, timezone
from pathlib import Path

import aisdlc


class ApprovalError(Exception):
    """The rule of the approval refuses the state."""


def stamp():
    """Return the time of now in the format of the state."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def approval_reason(task_dir, phase, record):
    """Return the reason the rule refuses the status 'approved'.

    The function returns an empty string when the request of the approval backs
    the status. The reason names the rule that the request breaks.
    """
    request = record.get("approval_request") if isinstance(record, dict) else None
    if not request:
        return "the state holds no request of the approval"
    if request.get("consumed_at"):
        return "the request of the approval was already used"
    mode = request.get("permission_mode")
    if aisdlc.mode_leaves_no_user(mode):
        return f"the mode '{mode}' of the request leaves no user"
    path = aisdlc.artifact_of(task_dir, phase, record)
    if aisdlc.ARTIFACTS.get(phase) and path is None:
        return "the phase holds no artifact"
    current = aisdlc.content_hash(path) if path else None
    if request.get("artifact_hash") != current:
        return "the hash of the artifact in the request differs from the hash of the artifact now"
    if phase == "verify":
        count = aisdlc.open_findings(path)
        if count is None:
            return "the review artifact holds no count of the open findings"
        if count > 0:
            return f"the review artifact holds {count} open finding(s)"
    return ""


def check_written_state(state_path, state):
    """Return the list of the reasons the state breaks the rule of the approval.

    The function checks every phase that holds the status 'approved'. The phase
    must hold a request of the approval. The request must name a mode that
    leaves a user. The mode 'migrated' marks an approval that came before the
    request existed, so the function skips it. The hash of the request must
    match the hash that the phase recorded.

    The function checks the states of the version 2 and above. A state of the
    version 1 keeps the shape of the framework before the request.
    """
    reasons = []
    if aisdlc.schema_version(state) < aisdlc.STATE_VERSION:
        return reasons
    for name, record in (state.get("phases") or {}).items():
        if not isinstance(record, dict):
            continue
        if record.get("status") == "completed" and aisdlc.human_gate(name):
            reasons.append(
                f"the phase '{name}' holds the status 'completed' and needs the decision of the user"
            )
            continue
        if record.get("status") != "approved":
            continue
        request = record.get("approval_request")
        if not isinstance(request, dict):
            reasons.append(
                f"the phase '{name}' holds the status 'approved' and holds no request of the approval"
            )
            continue
        mode = request.get("permission_mode")
        if mode == aisdlc.MIGRATED_MODE:
            continue
        if aisdlc.mode_leaves_no_user(mode):
            reasons.append(
                f"the phase '{name}' holds the status 'approved' and its request names "
                f"the mode '{mode}' that leaves no user"
            )
            continue
        if request.get("artifact_hash") != record.get("content_hash"):
            reasons.append(
                f"the phase '{name}' holds the status 'approved' and the hash of its request "
                f"differs from the hash of its artifact"
            )
    return reasons


def apply_phase_status(state, task_dir, phase, status, actor="agent", notes="", approved_by=None, commit=None):
    """Change the status of the phase in the state.

    The function returns a pair. The first value is True when the status
    changed. The second value holds the reason of the refusal when the rule
    blocks the change.

    The function is the only path that changes the status of a phase. The rule
    of the approval lives here. A script that imports the module cannot skip
    the rule, because the rule sits in the function that writes the status.
    """
    phases = state.setdefault("phases", {})
    record = phases.get(phase)
    if not isinstance(record, dict):
        record = {"artifact": None, "inputs": [], "depends_on": []}
        phases[phase] = record

    if status == "approved":
        reason = approval_reason(task_dir, phase, record)
        if reason:
            return False, reason

    if status == "completed" and aisdlc.human_gate(phase):
        return False, (
            f"the phase '{phase}' needs the decision of the user. "
            f"The status 'completed' closes it without the user"
        )

    moment = stamp()
    previous = record.get("status", "pending")
    record["status"] = status
    attempts = int(record.get("attempts", 0) or 0)
    if status == "review_required":
        attempts += 1
    elif status == "in_progress":
        attempts = 0
    record["attempts"] = attempts
    if status in aisdlc.TERMINAL_STATUSES:
        path = aisdlc.artifact_of(task_dir, phase, record)
        if path:
            record["content_hash"] = aisdlc.content_hash(path)
    request = record.get("approval_request")
    if status == "approved" and isinstance(request, dict):
        request["consumed_at"] = moment
    if approved_by:
        record["approved_by"] = approved_by
        record["approved_at"] = moment
    if commit:
        record["commit"] = commit
    if notes:
        record["notes"] = notes

    state["current_phase"] = phase
    state["updated_at"] = moment[:10]

    order = aisdlc.active_phases(state)
    if status in ["approved", "completed"] and order and order[-1] == phase:
        state["status"] = "completed"

    state.setdefault("journal", []).append(
        {
            "timestamp": moment,
            "phase": phase,
            "from": previous,
            "to": status,
            "actor": actor,
            "reason": notes or "The phase moved.",
            "evidence": [],
        }
    )
    return True, ""


def arm_next_phase(state, task_dir, phase, actor):
    """Mark the phase after the phase as queued. Return the name of the armed phase.

    The function returns an empty string when the phase is the last one of the
    routing.
    """
    target = aisdlc.next_phase(phase, state)
    if not target:
        return ""
    apply_phase_status(
        state, task_dir, target, "queued", actor=actor, notes="The phase waits for its trigger."
    )
    return target


def write_state(state_path, state):
    """Write the state file. The write replaces the old file in one step.

    The function refuses a state that breaks the rule of the approval. The rule
    sits in the module, so a path that writes the state without the script
    `advance-state.py` cannot skip it.
    """
    reasons = check_written_state(Path(state_path), state)
    if reasons:
        raise ApprovalError("\n".join(f"- {reason}" for reason in reasons))
