---
name: verify
description: Check the change against the requirements and the approved design. Write the review report.
argument-hint: "<TASK-ID>"
---

# Verify

This phase runs in a clean context. The reviewers did not write the code.

## Purpose

Report the evidence. Check the requirements first and the code quality second.

## The contract

Read `${CLAUDE_PLUGIN_ROOT}/docs/phase-contract.md`. It holds the task id, the gate, the red gate, and the reply format.

## Steps

1. Read `00-enrich.md`, the approved `03-design.md`, and `06-plan.md`.
2. Run the checks. Record each command and its result.
3. Launch the agent `aisdlc:arch-judge`. Give it the diff, the design, and the architecture rules.
4. Launch the agent `aisdlc:code-reviewer`. Give it the diff and the requirement coverage.
5. Write `07-review.md`. Cover the commands, the findings, the requirement coverage, and the gaps.
6. Close the phase: `python ${CLAUDE_PLUGIN_ROOT}/scripts/advance-state.py <TASK-ID> verify approved --approved-by <name> --arm-next`. The flag arms the next phase. The task ends when the routing has no other phase.

## Rules

- The reviewers must not edit the implementation.
- Report what the tests do not cover.
- A red gate blocks the release. The user accepts the risk.
- Skip the phases that the routing marks as skipped.

## Reply

The contract in `docs/phase-contract.md` holds the format of the reply. Run `python ${CLAUDE_PLUGIN_ROOT}/scripts/reply.py <TASK-ID>` and paste the two lines of the output.
