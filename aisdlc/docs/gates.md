# The gates of the framework

A gate decides whether a task may move to the next phase. No agent decides on its own that the work is good enough. The script, the reviewer, or the user decides.

This file holds the full matrix. It describes the gates of the current plugin and the open findings gate.

## The three gate owners

| Owner | What it checks | Example |
|---|---|---|
| The deterministic script | The structure, the links, the graph, the traceability | `validate-traceability.py` |
| The agent reviewer | The meaning, the architecture, the requirement match | `aisdlc:arch-judge` |
| The user | The intent, the design, the plan, the risk | The approval of a phase |

Run the deterministic gates first. They are cheap and they never get tired.

## The gates between the phases

The command `python aisdlc/scripts/phase-gate.py check <TASK-ID> <phase>` checks the entry of a phase. The hook `aisdlc/hooks/skill-gate.py` runs the same command before the skill starts.

| Transition | The gate blocks the entry when | Owner |
|---|---|---|
| → `route` | Nothing. The phase prepares the project | The user |
| `route` → `enrich` | The field `routing` misses. The artifact of the phase `route` misses or holds the template marker | The user |
| `enrich` → `research` | The phase `enrich` is not approved. Its artifact misses. A validator skipped its check | The script |
| `research` → `design` | The phase `research` is not completed. Its artifacts miss. A validator skipped its check | The script |
| `design` → `qa-plan` | The phase `design` is not approved. Its artifact misses. A validator skipped its check | The script |
| `qa-plan` → `plan` | The phase `qa-plan` is not completed. Its artifact misses. A validator skipped the chain `AC → TC` | The script |
| `plan` → `implement` | The phase `plan` is not approved. Its artifacts miss. A validator skipped the graph of the steps | The script |
| `implement` → `verify` | The phase `implement` is not completed. Its artifact misses. A validator skipped its check | The script |
| `verify` → the end | The phase `verify` is not approved. The branch of the task lags behind the trunk. The review holds open findings | The script, then the user |

Every transition also shares these rules:

| Rule | Effect |
|---|---|
| The order of the routing | The task moves to the next phase of the routing only |
| The artifact of the target | The target must not hold an approved artifact already |
| The artifacts of the earlier phases | Each earlier phase of the routing must hold its artifact |
| The branch of the task | The branch `task/<TASK-ID>` must exist |
| The validators | They read every task of the repository. A broken task blocks every phase |

## The gate of the approval

The status `approved` is the act of the user. The plugin checks this act with a script.

| Step | What happens | Who |
|---|---|---|
| 1 | The agent runs `advance-state.py <TASK-ID> <phase> approved` | The agent |
| 2 | The hook `protect-paths` writes the request into the state of the task. The harness asks the user | The harness |
| 3 | The user answers the prompt of the harness | The user |
| 4 | The hook `protect-paths` records the answer when the call runs | The harness |
| 5 | The script `advance-state.py` writes the status `approved` | The script |
| 6 | The validator `validate-state.py` compares the approval with the journal | The script |

The request holds the phase, the time, the hash of the artifact, and the permission mode. It also holds the id of the tool call and the hash of the command.

The script `advance-state.py` refuses the status `approved` when:

- The state holds no request of the approval.
- The request was already used.
- The hash of the request differs from the hash of the artifact now.
- The phase holds no artifact.
- The mode of the request leaves no user.

The modes `bypassPermissions` and `dontAsk` leave no user. The hook denies the command in these modes.

The state holds the key `schema_version`. The value 1 means the state before the request of the approval. The value 2 means the state that holds the request. The command `migrate-state.py <TASK-ID>` raises a task to the value 2.

## The validators

The command `phase-gate.py` runs all four validators before every phase.

| Validator | What fails the check | What the validator skips |
|---|---|---|
| `validate-state.py` | The schema, the statuses, the order of the routing, the approver, the journal, the approvals without a confirmation | Nothing |
| `validate-artifacts.py` | The front-matter against the state, the required sections, the proposals in the facts, the dead `path:line` links, the marker of the template, the missing count of the open findings | A missing artifact of the phase |
| `validate-traceability.py` | The chain `REQ → AC → step`, the chain `AC → TC`, a scenario that covers no criterion | A missing `06-plan.md` or `00-enrich.md` |
| `validate-phase-graph.py` | A step without a check or a criterion, a repeated step id, an unknown dependency, a cycle | The phase `plan` did not start |

A check that could not run never passes. The gate of a phase blocks when a validator skipped the check of a phase that runs before it.

## The gates inside the phases

| Phase | The gate on the exit | Owner |
|---|---|---|
| `route` | The user approves the type and the size | The user |
| `enrich` | The user approves `00-enrich.md` | The user |
| `research` | The script checks that every fact carries a `path:line` link to a live file | The script |
| `design` | The script checks the draft of `03-design.md`. Then the agent `aisdlc:arch-judge` checks the design against the architecture rules. The user approves it | The script, then the agent, then the user |
| `qa-plan` | The script checks the traceability matrix | The script |
| `plan` | The script checks the graph of the steps. The user approves the outline | The script, then the user |
| `implement` | The check command of the step proves the step. The branch of the task holds the commit of the step | The script |
| `verify` | The script removes the junk and runs the check commands twice. The agents `aisdlc:arch-judge` and `aisdlc:code-reviewer` read the diff. The count of the open findings must be zero | The script, then the agents |

The script `advance-state.py` refuses to close the phase `verify` while the branch of the task holds junk. The command `task.py cleanup <TASK-ID>` removes it.

## The gate of the open findings

The section `## Findings` of `07-review.md` starts with the line `open-findings: <count>`. The count holds the findings that block the approval.

| Step | What happens |
|---|---|
| 1 | The reviewers report the blocking findings apart from the suggestions. The parent writes them into `07-review.md` |
| 2 | The validator `validate-artifacts.py` fails the artifact when the line misses |
| 3 | The script `advance-state.py` refuses the status `approved` of the phase `verify` while the count is above zero |
| 4 | The phase moves to `review_required`. The task returns to the phase `implement` |
| 5 | The agent `aisdlc:implementer` repairs the findings and records the repair in `06-implement.md` |
| 6 | A finding that the user accepts moves to the table of the accepted findings. The count drops to zero |

## The hooks

| Hook | Event | What it blocks |
|---|---|---|
| `skill-gate.py` | `PreToolUse` on `Skill` | The start of a phase when the gate fails |
| `protect-paths.py` | `PreToolUse` on `Edit`, `Write`, `Bash`, `PowerShell` | The write to a protected path. The approval of an artifact by the agent. It asks the user before a command writes the status `approved` |
| `protect-paths.py` | `PostToolUse` on `Bash`, `PowerShell` | Nothing. It records the answer of the approval request |
| `post-edit.py` | `PostToolUse` on `Edit`, `Write` | Nothing. It reports the quick checks |
| `task-status.py` | `Stop` | Nothing. It prints the task of the session |

## The red gate

| Step | Action |
|---|---|
| 1 | The phase records the attempt: `advance-state.py <TASK-ID> <PHASE> review_required --actor <name> --notes "the gate rejected the artifact"` |
| 2 | The gate of the next phase names the phase to return to and the number of the attempt |
| 3 | The hook `skill-gate.py` blocks the start of the next phase and prints the same reason |
| 4 | After three attempts the script refuses the record. The user decides |

The user resets the counter with `advance-state.py <TASK-ID> <PHASE> in_progress --actor <name>`. The command sets the counter back to zero. The hook `protect-paths.py` asks the user before the command runs. The mode that leaves no user denies the command.

## The limits

- The gate of a phase checks the phases that run before it. The gate that checks the phase itself is not built yet.
- The plugin detects a forged approval after the fact. It does not prevent the agent from writing the state file.
- The shell guard reads the command as text. A command that hides the path inside a variable passes the guard.
