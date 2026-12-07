---
name: qa-plan
description: Write the test strategy from the approved design. The agent never sees the code.
argument-hint: "<TASK-ID>"
---

# QA Plan

This skill runs in the main window. The agent qa-planner writes the artifact in a clean context. The agent does not see the implementation.

## Purpose

Decide how to prove the correctness of the system. Do it before the code exists.

## The contract

Read `${CLAUDE_PLUGIN_ROOT}/docs/phase-contract.md`. It holds the task id, the gate, the red gate, and the reply format.

## The contract

Read `${CLAUDE_PLUGIN_ROOT}/docs/phase-contract.md`. It holds the task id, the gate, the red gate, and the reply format.

## Steps

1. Read `00-enrich.md` and the approved `03-design.md`. Read no code.
2. Launch the agent `aisdlc:qa-planner`. Give it the design, the criteria, and the constraints. Give it no implementation.
3. Read `04-qa-plan.md`. The agent writes the artifact in the task directory.
4. Run `python ${CLAUDE_PLUGIN_ROOT}/scripts/validate-traceability.py`. It checks the matrix.
5. Move the task: `python ${CLAUDE_PLUGIN_ROOT}/scripts/advance-state.py <TASK-ID> plan in_progress --actor <name>`.

## The artifact

The artifact holds the scenarios, the traceability table, and the coverage target.

## Rules

- The implementer must not change this artifact. The change needs the approval of the user.
- The agent writes the artifact in the task directory. A staged file holds no contract name. The validators need the name of the contract.
- Every criterion needs at least one scenario.
- Do not write test code.
- Skip the phases that the routing marks as skipped.

## Reply

The contract in `docs/phase-contract.md` holds the format of the reply. The next phase is ``.
