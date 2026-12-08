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

## Steps

1. Read `00-enrich.md` when the phase `enrich` ran. Read `02-research.md` when the phase `research` ran. The contract holds the rule of the skipped phases.
2. Write the draft of `docs/tasks/<TASK-ID>/03-design.md`. Keep it near 200 lines plus the diagrams.
3. Draw the diagrams as code. Use Mermaid or Structurizr DSL.
4. Run `python ${CLAUDE_PLUGIN_ROOT}/scripts/validate-artifacts.py`. It checks the header and the sections of the draft. Fix every error that names `03-design.md`.
5. Launch the agent `aisdlc:arch-judge`. Give it the draft and the architecture rules. Give it the path `docs/tasks/<TASK-ID>/03-design.md`.
6. Fix the findings that the user accepts.
7. Show the design to the user. Ask for the approval.
8. Close the phase: `python ${CLAUDE_PLUGIN_ROOT}/scripts/advance-state.py <TASK-ID> design approved --approved-by <name> --notes "the arch judge found <count> blocking finding(s)" --arm-next`. The flag arms the next phase.

## The artifact

The artifact holds these sections: `## Current state`, `## Target state`, `## Diagrams`, `## Contracts`, `## Decisions`, `## Open questions`.

## Rules

- The user approves the design 100%.
- The agent never sets the `approved` status.
- The deterministic check runs before the judge. The judge never reads a draft that fails the validator.
- The count of the blocking findings of the judge sits in the notes of the phase.
- The design holds no implementation code. It may hold interface signatures.
- Skip the phases that the routing marks as skipped.

## Reply

The contract in `docs/phase-contract.md` holds the format of the reply. Run `python ${CLAUDE_PLUGIN_ROOT}/scripts/reply.py <TASK-ID>` and paste the two lines of the output.
