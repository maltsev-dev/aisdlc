---
name: design
description: Write the technical design and the contracts. The user approves it.
disable-model-invocation: true
argument-hint: "<TASK-ID>"
---

# Design

This phase runs in the main window. The agent writes the draft. The user approves it.

## Purpose

Show how the feature fits the existing system. Show it before the code exists.

## The contract

Read `${CLAUDE_PLUGIN_ROOT}/docs/phase-contract.md`. It holds the task id, the gate, the red gate, and the reply format.

Read `${CLAUDE_PLUGIN_ROOT}/docs/architecture/principles/architect.md` for the rules of this phase.

## The contract

Read `${CLAUDE_PLUGIN_ROOT}/docs/phase-contract.md`. It holds the task id, the gate, the red gate, and the reply format.

Read `${CLAUDE_PLUGIN_ROOT}/docs/architecture/principles/architect.md` for the rules of this phase.

## Steps

1. Read `00-enrich.md` and `02-research.md`.
2. Write the draft of `03-design.md`. Keep it near 200 lines plus the diagrams.
3. Draw the diagrams as code. Use Mermaid or Structurizr DSL.
4. Launch the agent `aisdlc:arch-judge`. Give it the draft and the architecture rules.
5. Fix the findings that the user accepts.
6. Show the design to the user. Ask for the approval.
7. Move the task: `python ${CLAUDE_PLUGIN_ROOT}/scripts/advance-state.py <TASK-ID> design approved --approved-by <name>`.

## The artifact

The artifact holds the current state, the target state, the diagrams, the contracts, the decisions, and the open questions.

## Rules

- The user approves the design 100%.
- The agent never sets the `approved` status.
- The design holds no implementation code. It may hold interface signatures.
- Skip the phases that the routing marks as skipped.

## Reply

The contract in `docs/phase-contract.md` holds the format of the reply. The next phase is ``.
