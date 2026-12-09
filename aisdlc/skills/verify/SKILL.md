---
name: verify
description: Clean the branch of the task. Check the change against the requirements and the approved design. Write the review report.
argument-hint: "<TASK-ID>"
---

# Verify

This phase runs in a clean context. The reviewers did not write the code.

## Purpose

Report the evidence. Check the requirements first and the code quality second.

## The contract

Read `${CLAUDE_PLUGIN_ROOT}/docs/phase-contract.md`. It holds the task id, the gate, the red gate, and the reply format.

## Steps

1. Read `00-enrich.md` when the phase `enrich` ran. Read the approved `03-design.md` when the phase `design` ran. Read `06-plan.md` when the phase `plan` ran. The contract holds the rule of the skipped phases.
2. Check the gate: `python ${CLAUDE_PLUGIN_ROOT}/scripts/phase-gate.py check <TASK-ID> verify`. When the gate reports that the branch of the task is behind the trunk, run `python ${CLAUDE_PLUGIN_ROOT}/scripts/task.py sync <TASK-ID>` and check the gate again. The command `task.py sync` returns the code 3 when the merge conflicts. Then launch the agent `aisdlc:implementer` to resolve the conflict in the root working directory. A conflict that changes the meaning of the requirement ends the step. Then record the attempt for the phase `implement` with the status `review_required`. The user decides.
3. Print the git state of the task: `python ${CLAUDE_PLUGIN_ROOT}/scripts/task.py git <TASK-ID>`. The branch must have no commit that the trunk lacks. The report names the state.
4. Run the cleanup: `python ${CLAUDE_PLUGIN_ROOT}/scripts/task.py cleanup <TASK-ID>`. The command runs the four steps. It runs the check commands of the plan twice. It removes the junk that the branch must not carry. It restores the removed files when a check command fails. The command returns the code 1 when a step fails. The report names the result of every step.
5. Run the checks. Record each command and its result.
6. Launch the agent `aisdlc:arch-judge`. Give it the diff `git diff <base_commit>...<the branch of the task>` in the root working directory, the design, and the architecture rules. The base commit is the commit the branch of the task started from. The state file holds it in the field `base_commit`.
7. Launch the agent `aisdlc:code-reviewer`. Give it the diff and the requirement coverage.
8. Write `aisdlc/docs/tasks/<TASK-ID>/07-review.md`. Cover the sections `## Commands and results`, `## Cleanup`, `## Findings`, `## Requirement coverage`, and `## Not covered`. The section `## Cleanup` holds the report of the script. The section `## Findings` starts with the line `open-findings: <count>`. The count holds the findings that the user has not accepted.
9. When the count is above zero, record the attempt and stop: `python ${CLAUDE_PLUGIN_ROOT}/scripts/advance-state.py <TASK-ID> verify review_required --actor <name> --notes "the review holds <count> open finding(s)"`. The task returns to the phase `implement`.
10. Close the phase when the count is zero: `python ${CLAUDE_PLUGIN_ROOT}/scripts/advance-state.py <TASK-ID> verify approved --approved-by <name> --commit <sha> --arm-next`. The flag arms the next phase. The task ends when the routing has no other phase.

## The artifact

The artifact holds these sections: `## Commands and results`, `## Cleanup`, `## Findings`, `## Requirement coverage`, `## Not covered`.

The section `## Findings` starts with the line `open-findings: <count>`. The count holds the findings that the user has not accepted.

## Rules

- The reviewers must not edit the implementation.
- The reviewers report the blocking findings and the suggestions in two groups. The parent writes every finding into the artifact.
- The count of the open findings blocks the approval. The script refuses the status `approved` while the count is above zero.
- A finding that the user accepts moves to the table of the accepted findings. The count drops by one.
- Report what the tests do not cover.
- A red gate blocks the merge of the branch of the task into the trunk. The user accepts the risk.
- The merge of the branch of the task into the trunk belongs to the user. The agent never merges and never pushes.
- The report names the commit of the branch of the task and the files of the diff.
- The gate of the phase `verify` blocks a branch that lags behind the trunk. The review never reads such a branch.
- The cleanup runs before the review. The reviewers read a branch without junk.
- The cleanup owns the root working directory. The root holds the branch of the task. The cleanup removes the junk of that branch.
- The cleanup never touches the branch of another task.
- The script writes the report of the cleanup. The agent writes the artifact.
- Skip the phases that the routing marks as skipped.

## Reply

The contract in `docs/phase-contract.md` holds the format of the reply. Run `python ${CLAUDE_PLUGIN_ROOT}/scripts/reply.py <TASK-ID>` and paste the two lines of the output.
