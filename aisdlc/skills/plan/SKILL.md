---
name: plan
description: Split the approved design into atomic steps. The user approves the plan.
argument-hint: "<TASK-ID>"
---

# Plan

This phase runs in the main window.

## Purpose

Turn the design into atomic steps. Each step ends in a commit slice that a reviewer can read.

## The contract

Read `${CLAUDE_PLUGIN_ROOT}/docs/phase-contract.md`. It holds the task id, the gate, the red gate, and the reply format.

Read `${CLAUDE_PLUGIN_ROOT}/docs/architecture/principles/planner.md` for the rules of this phase.

## Steps

1. Read the approved `03-design.md` when the phase `design` ran. Read `04-qa-plan.md` when the phase `qa-plan` ran. The contract holds the rule of the skipped phases.
2. Write `aisdlc/docs/tasks/<TASK-ID>/05-outline.md`. Keep it to one or two pages. The user reads this file.
3. Write `aisdlc/docs/tasks/<TASK-ID>/06-plan.md`. Give one step per phase of the work.
4. Use vertical slices. Do not plan the whole database first.
5. Run `python ${CLAUDE_PLUGIN_ROOT}/scripts/validate-phase-graph.py`. It checks the graph.
6. Run `python ${CLAUDE_PLUGIN_ROOT}/scripts/validate-traceability.py --write`. It writes the matrix `traceability.md` of the task. The matrix holds the chain `REQ` to `AC` to `TC` to the step.
7. Show the outline to the user. Ask for the approval.
8. Close the phase: `python ${CLAUDE_PLUGIN_ROOT}/scripts/advance-state.py <TASK-ID> plan approved --approved-by <name> --arm-next`. The flag arms the next phase.

## The step format

```text
### Step S1: <name>

- depends_on: []
- files: []
- check: `<the command that proves the step>`
- covers: AC-1
```

## The artifact

The artifact `05-outline.md` holds these sections: `## Phases`, `## Checkpoints`, `## Dependencies`.

The artifact `06-plan.md` holds these sections: `## Steps`, `## Cross-step acceptance criteria`.

## The criteria table

The section `## Cross-step acceptance criteria` holds a table with four columns. The first
cell holds the id of the criterion alone. The second cell holds the statement of the
criterion. The third cell holds the requirements of the criterion. The fourth cell holds the
steps that cover the criterion.

```text
| Criterion | Statement | Requirements | Step |
|---|---|---|---|
| AC-1 | The phase `route` prepares the project. | REQ-001 | S3 |
```

The ids of the criteria come from the QA plan. The validator reads the first cell and the
third cell. A cell that holds more text than the id breaks the chain of the traceability.

When the phase `qa-plan` is skipped, the QA plan holds no ids. Take the ids from the brief
then. Every acceptance criterion of the brief gets one criterion. The ids run `AC-1`,
`AC-2`, and so on. The third cell holds the id of the requirement of the brief.

## Rules

- The plan holds no implementation code. It may hold interface signatures.
- Every step has a check command and an acceptance criterion.
- The first cell of the table of the criteria holds the id alone.
- The graph must have no cycle.
- Keep one step between 200 and 400 changed lines.
- Skip the phases that the routing marks as skipped.

## Reply

The contract in `docs/phase-contract.md` holds the format of the reply. Run `python ${CLAUDE_PLUGIN_ROOT}/scripts/reply.py <TASK-ID>` and paste the two lines of the output.
