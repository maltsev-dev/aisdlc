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
2. Sync the branch of the task with the trunk: `python ${CLAUDE_PLUGIN_ROOT}/scripts/task.py sync <TASK-ID>`. The review reads the branch after the sync. A conflict goes back to the phase `implement`.
3. Print the git state of the task: `python ${CLAUDE_PLUGIN_ROOT}/scripts/task.py git <TASK-ID>`. The branch must have no commit that the trunk lacks. The report names the state.
4. Run the checks. Record each command and its result.
5. Launch the agent `aisdlc:arch-judge`. Give it the diff `git -C .worktrees/<TASK-ID> diff <trunk>...task/<TASK-ID>`, the design, and the architecture rules.
6. Launch the agent `aisdlc:code-reviewer`. Give it the diff and the requirement coverage.
7. Write `07-review.md`. Cover the commands, the findings, the requirement coverage, and the gaps.
8. Close the phase: `python ${CLAUDE_PLUGIN_ROOT}/scripts/advance-state.py <TASK-ID> verify approved --approved-by <name> --commit <sha> --arm-next`. The flag arms the next phase. The task ends when the routing has no other phase.

## Rules

- The reviewers must not edit the implementation.
- Report what the tests do not cover.
- A red gate blocks the release. The user accepts the risk.
- The merge of the branch of the task into the trunk belongs to the user. The agent never merges and never pushes.
- The report names the commit of the branch of the task and the files of the diff.
- Skip the phases that the routing marks as skipped.

## Reply

The contract in `docs/phase-contract.md` holds the format of the reply. Run `python ${CLAUDE_PLUGIN_ROOT}/scripts/reply.py <TASK-ID>` and paste the two lines of the output.
