---
name: route
description: Determine the task type and the phase sequence. Run it before the first phase.
argument-hint: "<TASK-ID> [the request]"
---

# Route

This phase runs before the enrich phase. It decides which phases the task needs.

## Purpose

Give every task type its own phase sequence. A bug fix, a refactoring, and a feature need a different amount of work.

## The contract

Read `${CLAUDE_PLUGIN_ROOT}/docs/phase-contract.md`. It holds the task id, the gate, the red gate, and the reply format.

Read `${CLAUDE_PLUGIN_ROOT}/docs/architecture/principles/operator.md` for the rules of this phase.

## Steps

1. Run `python ${CLAUDE_PLUGIN_ROOT}/scripts/task.py prepare-project`. Report the result of the command. Report a failure of the command. The skill tells the user that the project is prepared only when the command succeeds.
2. Take the request text from the task. Read it from the field `title` of `aisdlc/docs/tasks/<TASK-ID>/state.json`. The title holds the request. The command of the phase carries the same text.
   - The title holds a real request → use it.
   - The title equals the id of the task, for example `TASK-001` → the task holds no request. Ask the user for the request text with the tool `AskUserQuestion`. Give the recommended answer.
   - Never run the router with an empty request. The router classifies the empty text as the type `feature` and the size `medium`. The answer is wrong.
3. Run `python ${CLAUDE_PLUGIN_ROOT}/scripts/route-task.py --text "<the request>" --task <TASK-ID>`. The script prints the type, the size, the phase list, and the notes. The script reads the request from the text and from the title of the task.
4. Read the type, the size, the phase list, and the notes.
5. Ask the user to confirm the type and the size. Give the recommended answer.
6. Run the router with `--write` and the same `--text`. The script stores the decision and marks the skipped phases. The script stores the request text as the title of the task when the title holds no request. The agent never writes the state file.
7. Close the phase: `python ${CLAUDE_PLUGIN_ROOT}/scripts/advance-state.py <TASK-ID> route approved --approved-by <name> --arm-next`. The flag arms the first phase of the routing.
8. Report the phase list and the next call.
9. Start the next phase: call the tool `Skill` with the skill of the first phase of the routing and the argument `<TASK-ID>`. The hook `skill-gate.py` checks the gate. The hook blocks the call when the gate fails. The user may call the phase by hand.

## The state

The phase `route` runs before the routing exists. The task holds the status `queued` in the phase `route` until this skill starts.

The gate blocks every other phase until the router writes the decision. The phase `route` has no artifact. The routing decision lives in the field `routing` of the state file.

## The task types

| Type | Phases | Note |
|---|---|---|
| feature | the design and the QA plan | The design and the QA plan are required. |
| bugfix | without the design | The research runs blind. The first step writes the failing test. |
| refactor | with the design and the QA plan | The design fixes the target structure. The QA plan proves the behaviour. |
| tests | with the QA plan | The implementation writes the tests. It changes no production code. |
| docs | without the design and the QA plan | The implementation changes the text only. |
| chore | without the design and the QA plan | The implementation changes the configuration or the dependency. |
| spike | the brief and the research | The artifact holds the comparison of the options. |

The phases of the type hold the phases that the type always needs and the phases that the type never runs. The size holds the minimum of the work.

## The sizes

| Size | Minimum |
|---|---|
| small | enrich, plan, implement, verify |
| medium | enrich, research, plan, implement, verify |
| large | the full cycle |

The size `trivial` has no row of its own. The router reads it as the size `small`, so that every task holds a brief and a plan.

## Rules

- The router proposes. The user confirms.
- A skipped phase keeps the status `skipped` in the state file. Its artifact stays absent.
- The notes of the profile override the default steps of the phase.

## Reply

The contract in `docs/phase-contract.md` holds the format of the reply. Run `python ${CLAUDE_PLUGIN_ROOT}/scripts/reply.py <TASK-ID>` and paste the two lines of the output.
