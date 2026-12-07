---
name: implement
description: Implement one approved step in an isolated worktree. Run the gates.
argument-hint: "<TASK-ID> <STEP-ID>"
---

# Implement

This phase runs in the worktree of the task. The agent implements one step.

## Purpose

Turn one step of the plan into a commit slice that passes the gates.

## The contract

Read `${CLAUDE_PLUGIN_ROOT}/docs/phase-contract.md`. It holds the task id, the gate, the red gate, and the reply format.

## Steps

1. Read the approved `06-plan.md` and the step `STEP-ID`.
2. Check the gate: `python ${CLAUDE_PLUGIN_ROOT}/scripts/phase-gate.py check <TASK-ID> implement`.
3. Launch the agent `aisdlc:implementer` with the step. The agent runs in an isolated worktree. The agent writes the tests first.
4. Run the check command of the step. Record the result.
5. Write the result into `06-implement.md`.
6. Mark the phase after two failed attempts: `python ${CLAUDE_PLUGIN_ROOT}/scripts/advance-state.py <TASK-ID> implement review_required --actor <name> --notes "the step failed twice"`.
7. Close the phase when the last step of the task passes: `python ${CLAUDE_PLUGIN_ROOT}/scripts/advance-state.py <TASK-ID> implement completed --actor <name> --notes "the steps of the task pass" --arm-next`. The flag arms the next phase.

## Rules

- One step per agent run.
- The owner of the Core code accepts the design before the implementation starts.
- The agent must not change the QA plan, the gate configuration, and the thresholds.
- The agent must not merge the branch and must not push to a protected branch.
- Never report a success without the command result.
- Skip the phases that the routing marks as skipped.

## Reply

The contract in `docs/phase-contract.md` holds the format of the reply. Run `python ${CLAUDE_PLUGIN_ROOT}/scripts/reply.py <TASK-ID>` and paste the two lines of the output.
