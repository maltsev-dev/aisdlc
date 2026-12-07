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

## The branches

| Branch | Holds | Owner |
|---|---|---|
| `task/<TASK-ID>` | the steps of the task | the parent |
| `worktree-agent-<id>` | one step | the agent |

The parent moves the branch of the task after every step. The agent never merges the trunk.

## Steps

1. Read the approved `06-plan.md` and the step `STEP-ID`.
2. Check the gate: `python ${CLAUDE_PLUGIN_ROOT}/scripts/phase-gate.py check <TASK-ID> implement`.
3. Sync the branch of the task with the trunk: `python ${CLAUDE_PLUGIN_ROOT}/scripts/task.py sync <TASK-ID>`. The command merges the trunk into `task/<TASK-ID>` inside the worktree `.worktrees/<TASK-ID>`. The command returns the code 3 when the merge conflicts.
4. Resolve a conflict when the command returns the code 3. Launch the agent `aisdlc:implementer` with the conflict and the step. The agent resolves the conflict in the worktree of the task and records the resolution. The conflict ends the step when it changes the meaning of the requirement.
5. Launch the agent `aisdlc:implementer` with the step. Give the agent the command `git merge --ff-only task/<TASK-ID>` as the first command of the step. The agent runs in an isolated worktree. The agent writes the tests first.
6. Move the branch of the task to the branch of the agent: `python ${CLAUDE_PLUGIN_ROOT}/scripts/task.py ff <TASK-ID> worktree-agent-<id>`. The move must be a fast-forward. The branch of the task holds the step.
7. Run the check command of the step. Record the result.
8. Write the result into `06-implement.md`.
9. Mark the phase after two failed attempts: `python ${CLAUDE_PLUGIN_ROOT}/scripts/advance-state.py <TASK-ID> implement review_required --actor <name> --notes "the step failed twice"`.
10. Close the phase when the last step of the task passes: `python ${CLAUDE_PLUGIN_ROOT}/scripts/advance-state.py <TASK-ID> implement completed --actor <name> --commit <sha> --notes "the steps of the task pass" --arm-next`. The flag arms the next phase. The commit is the tip of the branch of the task.

## Rules

- One step per agent run.
- The owner of the Core code accepts the design before the implementation starts.
- The agent must not change the QA plan, the gate configuration, and the thresholds.
- The agent must not merge the branch and must not push to a protected branch.
- The agent merges the branch of the task before the step. The agent never merges the trunk.
- The agent resolves a conflict inside the step. The agent never discards a side of the conflict to make the merge succeed.
- The agent must not resolve a conflict that changes the meaning of the requirement. The phase moves to `review_required` and the user decides.
- Never report a success without the command result.
- Skip the phases that the routing marks as skipped.

## Reply

The contract in `docs/phase-contract.md` holds the format of the reply. Run `python ${CLAUDE_PLUGIN_ROOT}/scripts/reply.py <TASK-ID>` and paste the two lines of the output.
