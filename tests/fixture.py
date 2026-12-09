#!/usr/bin/env python3
"""Builds the fixture task of the tests.

The module writes a task directory with a state file and the artifacts of
every phase. The task lives under `aisdlc/docs/tasks/` of the project. The
fixture passes the validators of the framework. The tests build the fixture
in a temporary directory. The tests never touch the tasks of the repository.
It uses the standard library only.
"""

import json
import sys
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parents[1] / "aisdlc"
sys.path.insert(0, str(PLUGIN_ROOT / "scripts"))
import aisdlc  # noqa: E402

TASK_ID = "TASK-001"
APPROVER = "demo-user"

TASKS_RELATIVE = "aisdlc/docs/tasks"

ARTIFACTS = [
    (
        "00-context.md",
        "enrich",
        [],
        "approved",
        APPROVER,
        """# Task context

## Context

The user asks for a fixture task that the validators of the framework accept.

## Source

chat
""",
    ),
    (
        "00-enrich.md",
        "enrich",
        ["00-context.md"],
        "approved",
        APPROVER,
        """# Enrich

## Goal

The fixture proves that the validators accept a complete task.

## Constraints

The fixture holds one requirement and one criterion.

## Out of scope

The fixture changes no file of the framework.

## Acceptance criteria

- REQ-001: the validators of the framework accept the fixture task.

## Assumptions

The test runs in a temporary directory.

## Open questions

None.
""",
    ),
    (
        "01-questions.md",
        "research",
        ["00-context.md", "00-enrich.md"],
        "approved",
        APPROVER,
        """# Questions

## Questions

- Which files hold the contract of the framework?
- Which script checks the artifacts of a task?
""",
    ),
    (
        "02-research.md",
        "research",
        ["00-context.md", "00-enrich.md"],
        "approved",
        APPROVER,
        """# Research

## Executive summary

The framework runs the phases of a task. The artifacts hold the decisions.

## Repository map

- `aisdlc/scripts/` holds the validators and the state machine.
- `aisdlc/skills/` holds the steps of every phase.
- `aisdlc/agents/` holds the roles of the phases.

## Conventions

- The scripts use the standard library only.
- A phase runs from the skill to the agent and then to the artifact.

## End-to-end trace

1. The skill reads the state of the task.
2. The validator checks the artifact (`aisdlc/scripts/validate-artifacts.py:28`).
3. The script moves the task to the next phase (`aisdlc/scripts/advance-state.py:86`).

## Facts

- The module `aisdlc.py` holds the phase order and the artifact contract (`aisdlc/scripts/aisdlc.py:4`).
- The README of the plugin holds the layout of the plugin: `README.md:1`.
- The scripts of the framework use the standard library only (`aisdlc/scripts/aisdlc.py:5`).

## Constraints

- The scripts find the root of the project at runtime.

## Risks

- The fixture depends on the layout of the repository.
""",
    ),
    (
        "03-design.md",
        "design",
        ["02-research.md"],
        "approved",
        APPROVER,
        """# Design

## Current state

The task directory holds the artifacts of the phases.

## Target state

The fixture satisfies every validator of the framework.

## Diagrams

```text
REQ-001 -> AC-1 -> TC-01
```

## Contracts

- The state file names the status of every phase.

## Decisions

- The fixture lives in the code of the tests.

## Open questions

None.
""",
    ),
    (
        "04-qa-plan.md",
        "qa-plan",
        ["03-design.md"],
        "approved",
        APPROVER,
        """# QA Plan

## Scenarios

- TC-01: the validators accept the fixture task.

## Traceability

| Criterion | Test scenarios | Note |
|---|---|---|
| AC-1 | TC-01 | The scenario covers the criterion. |

## Coverage target

Every criterion of the plan has one scenario.
""",
    ),
    (
        "05-outline.md",
        "plan",
        ["04-qa-plan.md"],
        "approved",
        APPROVER,
        """# Outline

## Phases

- The fixture builds the task and its artifacts.

## Checkpoints

- The validators accept the fixture.

## Dependencies

- The task directory holds the files of every phase.
""",
    ),
    (
        "06-plan.md",
        "plan",
        ["04-qa-plan.md", "05-outline.md"],
        "approved",
        APPROVER,
        """# Plan

## Steps

### Step S1: build the fixture

- depends_on: []
- files: [tests/fixture.py]
- check: `python tests/validate-plugin.py`
- covers: AC-1

## Cross-step acceptance criteria

| Criterion | Description | Requirements | Steps |
|---|---|---|---|
| AC-1 | The validators accept the fixture task. | REQ-001 | S1 |
""",
    ),
    (
        "06-implement.md",
        "implement",
        ["06-plan.md"],
        "draft",
        "null",
        """# Implement

## Steps

- S1: build the fixture.

## Commands and results

| Step | Command | Result |
|---|---|---|
| S1 | `python tests/validate-plugin.py` | OK |
""",
    ),
    (
        "07-review.md",
        "verify",
        ["06-implement.md"],
        "draft",
        "null",
        """# Review

## Commands and results

| Command | Result |
|---|---|
| `python tests/validate-plugin.py` | OK |

## Cleanup

The branch of the task holds no junk. The cleanup removes nothing.

## Findings

open-findings: 0

No finding.

## Requirement coverage

- REQ-001: covered by AC-1 and TC-01.

## Not covered

The fixture covers nothing but the contract of the artifacts.
""",
    ),
]

PHASE_PLAN = [
    ("enrich", "00-enrich.md", "approved", [], []),
    ("research", "02-research.md", "approved", ["00-context.md", "00-enrich.md"], ["enrich"]),
    ("design", "03-design.md", "approved", ["02-research.md"], ["research"]),
    ("qa-plan", "04-qa-plan.md", "approved", ["03-design.md"], ["design"]),
    ("plan", "06-plan.md", "approved", ["04-qa-plan.md", "05-outline.md"], ["qa-plan"]),
    ("implement", "06-implement.md", "in_progress", ["06-plan.md"], ["plan"]),
    ("verify", "07-review.md", "pending", ["06-implement.md"], ["implement"]),
]

PHASE_ARTIFACTS = {
    "enrich": ["00-context.md", "00-enrich.md"],
    "research": ["01-questions.md", "02-research.md"],
    "design": ["03-design.md"],
    "qa-plan": ["04-qa-plan.md"],
    "plan": ["05-outline.md", "06-plan.md"],
    "implement": ["06-implement.md"],
    "verify": ["07-review.md"],
}

ROUTING_PHASES = [
    "enrich",
    "research",
    "design",
    "qa-plan",
    "plan",
    "implement",
    "verify",
]


def build_header(phase, task, inputs, status, approver):
    """Return the front matter of an artifact of the fixture."""
    lines = [
        "---",
        f"phase: {phase}",
        f"task: {task}",
        f"inputs: [{', '.join(inputs)}]",
        f"status: {status}",
        f"approved_by: {approver}",
        "---",
        "",
    ]
    return "\n".join(lines)


def build_state(task_id):
    """Return the state of the fixture task."""
    phases = {
        "route": {
            "status": "approved",
            "artifact": None,
            "inputs": [],
            "depends_on": [],
            "approved_by": APPROVER,
            "approved_at": "2026-01-01",
            "content_hash": None,
            "commit": None,
            "notes": "",
            "attempts": 0,
        }
    }
    for name, artifact, status, inputs, depends in PHASE_PLAN:
        phases[name] = {
            "status": status,
            "artifact": artifact,
            "artifacts": list(PHASE_ARTIFACTS.get(name, [])),
            "inputs": list(inputs),
            "depends_on": list(depends),
            "approved_by": APPROVER if status == "approved" else None,
            "approved_at": "2026-01-01" if status == "approved" else None,
            "content_hash": None,
            "commit": None,
            "notes": "",
            "attempts": 0,
        }

    journal = []
    for name in ["route", "enrich", "research", "design", "qa-plan", "plan"]:
        journal.append(
            {
                "timestamp": "2026-01-01T00:00:00Z",
                "phase": name,
                "from": "pending",
                "to": "approved",
                "actor": APPROVER,
                "reason": "The user approved the phase.",
                "evidence": [],
            }
        )
    journal.append(
        {
            "timestamp": "2026-01-01T00:00:00Z",
            "phase": "implement",
            "from": "pending",
            "to": "in_progress",
            "actor": "implementer",
            "reason": "The implementation of the step S1 starts.",
            "evidence": [],
        }
    )

    return {
        "schema_version": aisdlc.STATE_VERSION,
        "task_id": task_id,
        "title": "The fixture of the tests",
        "status": "active",
        "current_phase": "implement",
        "created_at": "2026-01-01",
        "updated_at": "2026-01-01",
        "branch": f"task/{task_id}",
        "base_commit": "",
        "phases": phases,
        "routing": {
            "type": "feature",
            "label": "New feature",
            "size": "medium",
            "phases": list(ROUTING_PHASES),
            "skipped_phases": [],
            "specialization": "",
            "phase_notes": {},
            "scores": {},
            "decided_at": "2026-01-01T00:00:00Z",
        },
        "journal": journal,
    }


def migrated_requests(state, task_dir, skip=None):
    """Give every approved phase of the state a request of the migration.

    The function mirrors the script `migrate-state.py`. The phases of the list
    `skip` hold no request. The function changes the state and returns it.
    """
    stamp = "2026-01-01T00:00:00Z"
    for name, phase in (state.get("phases") or {}).items():
        if not isinstance(phase, dict):
            continue
        if phase.get("status") != "approved":
            continue
        if name in (skip or []):
            continue
        artifact = aisdlc.artifact_of(Path(task_dir), name, phase)
        phase["approval_request"] = {
            "requested_at": stamp,
            "phase": name,
            "artifact_hash": aisdlc.content_hash(artifact) if artifact else None,
            "permission_mode": aisdlc.MIGRATED_MODE,
            "script": "migrate-state.py",
            "tool_use_id": "",
            "command_hash": "",
            "confirmed_at": stamp,
            "consumed_at": "",
        }
    return state


def raise_to_version_two(task_dir, skip=None):
    """Raise the state of the fixture task to the version 2.

    The function gives every approved phase a request of the migration. The
    phases of the list `skip` hold no request. The function writes the state
    file.
    """
    path = Path(task_dir) / "state.json"
    state = json.loads(path.read_text(encoding="utf-8"))
    state["schema_version"] = aisdlc.STATE_VERSION
    migrated_requests(state, task_dir, skip)
    path.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return state


def task_dir_of(root, task_id=TASK_ID):
    """Return the path of the task directory of the project under the root."""
    return Path(root) / "aisdlc" / "docs" / "tasks" / task_id


def build(root, task_id=TASK_ID):
    """Write the fixture task under the root. Return the path of the task directory."""
    task_dir = task_dir_of(root, task_id)
    task_dir.mkdir(parents=True, exist_ok=True)

    (Path(root) / "README.md").write_text(
        "# Fixture\n\nThe fixture of the tests.\n", encoding="utf-8"
    )

    for file_name, phase, inputs, status, approver, body in ARTIFACTS:
        header = build_header(phase, task_id, inputs, status, approver)
        (task_dir / file_name).write_text(header + body, encoding="utf-8")

    state = build_state(task_id)
    for name, phase in (state.get("phases") or {}).items():
        if not isinstance(phase, dict) or phase.get("status") != "approved":
            continue
        artifact = aisdlc.artifact_of(task_dir, name, phase)
        phase["content_hash"] = aisdlc.content_hash(artifact) if artifact else None
    migrated_requests(state, task_dir)
    (task_dir / "state.json").write_text(
        json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    return task_dir
