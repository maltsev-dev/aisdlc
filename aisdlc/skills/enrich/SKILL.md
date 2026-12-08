---
name: enrich
description: Interview the user and write the task brief. Use it at the start of a non-trivial task.
disable-model-invocation: true
argument-hint: "[the raw task request]"
---

# Enrich

This phase runs in the main window. The user answers the questions here.

## Purpose

Capture what the code cannot tell: the intent, the acceptance criteria, the limits, and the decisions.

## The contract

Read `${CLAUDE_PLUGIN_ROOT}/docs/phase-contract.md`. It holds the task id, the gate, the red gate, and the reply format.

Read `${CLAUDE_PLUGIN_ROOT}/docs/architecture/principles/operator.md` for the rules of this phase.

## Steps

1. Read the raw request and the task context. The request is the title of the task. The contract holds the rule of the skipped phases.
2. Ask one question at a time. Give the recommended answer with every question.
3. Do not ask about the code. Read the code instead.
4. Write `docs/tasks/<TASK-ID>/00-enrich.md`. The file starts with the front-matter. The contract holds the header.
5. Show the summary. Ask the user to confirm it.
6. Close the phase: `python ${CLAUDE_PLUGIN_ROOT}/scripts/advance-state.py <TASK-ID> enrich approved --approved-by <name> --arm-next`. The flag arms the next phase.

## The artifact

The artifact holds these sections: `## Goal`, `## Constraints`, `## Out of scope`, `## Acceptance criteria`, `## Assumptions`, `## Open questions`.

Each acceptance criterion gets an id `REQ-001`. The id sits at the start of the line of the criterion. The validator reads the ids of the section `## Acceptance criteria`.

## Rules

- Do not propose a solution.
- Do not start the research phase before the confirmation.
- Mark every assumption as an assumption.
- Skip the phases that the routing marks as skipped.

## Reply

The contract in `docs/phase-contract.md` holds the format of the reply. Run `python ${CLAUDE_PLUGIN_ROOT}/scripts/reply.py <TASK-ID>` and paste the two lines of the output.
