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

## Steps

1. Read `00-enrich.md`. Read the approved `03-design.md` when the phase `design` ran. Read no code. The contract holds the rule of the skipped phases.
2. Launch the agent `aisdlc:qa-planner`. Give it the design, the criteria, and the constraints. Give it the path `aisdlc/docs/tasks/<TASK-ID>/04-qa-plan.md`. Give it no implementation.
3. Read `04-qa-plan.md`. The agent writes the artifact in the task directory.
4. Run `python ${CLAUDE_PLUGIN_ROOT}/scripts/validate-traceability.py`. It checks the matrix.
5. Close the phase: `python ${CLAUDE_PLUGIN_ROOT}/scripts/advance-state.py <TASK-ID> qa-plan completed --actor <name> --arm-next`. The flag arms the next phase.

## The artifact

The artifact holds these sections: `## Scenarios`, `## Traceability`, `## Coverage target`.

Give each criterion of the brief its own id. The ids run `AC-1`, `AC-2`, and so on. The criterion `AC-1` covers the
requirement `REQ-001` of the brief. The criterion `AC-2` covers the requirement `REQ-002`.

The table of the section `## Traceability` holds two columns. The first cell holds the id
of the criterion alone. The second cell holds the ids of the scenarios.

```text
| Criterion | Scenarios |
|---|---|
| AC-1 | TC-01, TC-02 |
```

The validator reads the first cell. A cell that holds more text than the id breaks the
chain of the traceability. The plan of the phase `plan` reuses the same ids.

## Rules

- The implementer must not change this artifact. The change needs the approval of the user.
- The agent writes the artifact in the task directory. A staged file holds no contract name. The validators need the name of the contract.
- Every criterion needs at least one scenario.
- The first cell of the table of the criteria holds the id alone.
- Do not write test code.
- Skip the phases that the routing marks as skipped.

## Reply

The contract in `docs/phase-contract.md` holds the format of the reply. Run `python ${CLAUDE_PLUGIN_ROOT}/scripts/reply.py <TASK-ID>` and paste the two lines of the output.
