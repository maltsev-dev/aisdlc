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

1. Read the approved `06-plan.md` when the phase `plan` ran. Read the step `STEP-ID`. The contract holds the rule of the skipped phases. When the task returns from the phase `verify`, read `07-review.md` and take the open findings of the section `## Findings`.
2. Check the gate: `python ${CLAUDE_PLUGIN_ROOT}/scripts/phase-gate.py check <TASK-ID> implement`.
3. Launch the agent `aisdlc:implementer` with the step and the open findings. Give the agent the command `python ${CLAUDE_PLUGIN_ROOT}/scripts/task.py prepare <TASK-ID>` as the first command. The command merges the branch of the task and the trunk into the worktree of the agent. The agent resolves a conflict in its own worktree. The conflict ends the step when it changes the meaning of the requirement.
4. Move the branch of the task to the branch of the agent: `python ${CLAUDE_PLUGIN_ROOT}/scripts/task.py ff <TASK-ID> worktree-agent-<id>`. The move must be a fast-forward. The branch of the task holds the step and the trunk. The agent names its branch in its reply. The agent writes that branch in the section `## Steps` of `06-implement.md`. Read the branch from the reply of the agent. Never guess the name.
5. Run the check command of the step. Record the result.
6. Write the result into `docs/tasks/<TASK-ID>/06-implement.md`. The section `## Steps` holds one row per step. The first cell holds the id of the step. A cell of the row holds the status. The status is `done` when the step passes. The script `task.py` reads the rows of that section to find the next step. The section `## Commands and results` holds one row per command. The script reads no row of that section.
7. Mark the phase after two failed attempts: `python ${CLAUDE_PLUGIN_ROOT}/scripts/advance-state.py <TASK-ID> implement review_required --actor <name> --notes "the step failed twice"`.
8. Close the phase when the last step of the task passes: `python ${CLAUDE_PLUGIN_ROOT}/scripts/advance-state.py <TASK-ID> implement completed --actor <name> --commit <sha> --notes "the steps of the task pass" --arm-next`. The flag arms the next phase. The commit is the tip of the branch of the task.

## Rules

- One step per agent run.
- The owner of the changed code accepts the design before the implementation starts.
- The agent must not change the QA plan, the gate configuration, and the thresholds.
- The agent must not merge the branch and must not push to a protected branch.
- The agent merges the branch of the task before the step. The command `prepare` does it. The agent never merges the trunk by hand.
- The agent resolves a conflict inside the step. The agent never discards a side of the conflict to make the merge succeed.
- The agent must not resolve a conflict that changes the meaning of the requirement. The phase moves to `review_required` and the user decides.
- Never report a success without the command result.
- Skip the phases that the routing marks as skipped.

## Reply

The contract in `docs/phase-contract.md` holds the format of the reply. Run `python ${CLAUDE_PLUGIN_ROOT}/scripts/reply.py <TASK-ID>` and paste the two lines of the output.
