---
name: route
description: Determine the task type and the phase sequence. Run it before the first phase.
disable-model-invocation: true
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
2. Read `docs/architecture/domain-map.md`. When any line of the file holds the marker `<!-- aisdlc:domain-map-template -->`, the agent proposes a class for each path of the project. The agent asks the user to confirm the classes. The agent writes the map and removes the marker. When the file holds no marker, the agent reports that the map describes the project. The agent asks no question about the classes.
3. Run `python ${CLAUDE_PLUGIN_ROOT}/scripts/route-task.py --text "<the request>" --task <TASK-ID>`.
4. Read the type, the size, the phase list, and the notes.
5. Ask the user to confirm the type and the size. Give the recommended answer.
6. Run the router with `--write`. The script stores the decision and marks the skipped phases.
7. Close the phase: `python ${CLAUDE_PLUGIN_ROOT}/scripts/advance-state.py <TASK-ID> route approved --approved-by <name> --arm-next`. The flag arms the first phase of the routing.
8. Report the phase list and the next call.

The question about the map and the question about the routing go in one message when the map holds the marker.

## The state

The phase `route` runs before the routing exists. The task holds the status `queued` in the phase `route` until this skill starts.

The gate blocks every other phase until the router writes the decision. The phase `route` has no artifact. The routing decision lives in the field `routing` of the state file.

## The task types

| Type | Phases | Note |
|---|---|---|
| feature | the full cycle | The design and the QA plan are required. |
| bugfix | without the design | The research runs blind. The first step writes the failing test. |
| refactor | with the design | The design fixes the target structure. The QA plan proves the behaviour. |
| tests | with the QA plan only | The implementation writes the tests. It changes no production code. |
| docs | without the design and the QA plan | The implementation changes the text only. |
| chore | without the design and the QA plan | The implementation changes the configuration or the dependency. |
| spike | the research only | The artifact holds the comparison of the options. |

## The sizes

| Size | Minimum |
|---|---|
| trivial | implement, verify |
| small | enrich, plan, implement, verify |
| medium | enrich, research, plan, implement, verify |
| large | the full cycle |

## Rules

- The router proposes. The user confirms.
- A skipped phase keeps the status `skipped` in the state file. Its artifact stays absent.
- The notes of the profile override the default steps of the phase.

## Reply

The contract in `docs/phase-contract.md` holds the format of the reply. Run `python ${CLAUDE_PLUGIN_ROOT}/scripts/reply.py <TASK-ID>` and paste the two lines of the output.
