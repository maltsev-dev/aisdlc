# The Phase Contract

Every phase of the framework follows these rules. The skill of the phase holds the steps of the phase. This file holds the mechanics that every phase shares.

Read this file at the start of the phase. It replaces the repeated blocks of the skills.

## The task id

The command of the phase carries the task id. Without it, read the task of the session with `python ${CLAUDE_PLUGIN_ROOT}/scripts/task.py current`. Stop when no task exists.

## The phase route

The phase `route` runs before the other phases. It decides the phase list of the task.

The phase `route` prepares the project as its first step. The command `python ${CLAUDE_PLUGIN_ROOT}/scripts/task.py prepare-project` creates the folder `docs/tasks/` and the file `docs/architecture/domain-map.md` when they miss. It never overwrites a file of the project.

The phase reads `docs/architecture/domain-map.md`. When the file holds the marker of the template, the agent proposes a class for each path of the project. The user confirms the classes. The agent writes the map and removes the marker. The question about the classes and the question about the routing go in one message.

The task waits in the phase `route` until the router writes the decision. The field `routing` of the state file holds the decision. The gate blocks every other phase while the field `routing` is absent.

The phase `route` ends with the command `advance-state.py <TASK-ID> route approved --approved-by <name> --arm-next`. The flag arms the first phase of the routing.

## The gate

Check the gate before the work: `python ${CLAUDE_PLUGIN_ROOT}/scripts/phase-gate.py check <TASK-ID> <phase>`. Stop when the command fails. The blockers sit in the output of the command.

The gate blocks every phase except `route` while the map of the paths of the project misses or holds the marker of the template. The phase `route` prepares the project, so the gate lets that phase start.

A validator reports the checks that it skipped. Each skipped check names the phase of the check and the reason of the skip. The gate blocks the phase when a validator skipped the check of a phase that runs before it. The gate blocks the phase when the artifact of such a phase is missing.

## The approval

The status `approved` is the act of the user. The hook of the protected paths reads the command of the tools `Bash` and `PowerShell`. When the command runs `advance-state.py` with the status `approved`, the hook writes the request of the approval into the state of the task and asks the user. The request holds the phase, the time, the hash of the artifact, the permission mode, and the name of the script.

The hook registers itself on the event `PostToolUse` too. The event fires after a tool call that ran. The hook confirms the request when the id of the call matches the id that the request holds. A phase of the version 2 with the status `approved` needs that confirmation. The validator of the state fails the phase without it, and the gate of the next phase blocks.

The script `advance-state.py` refuses the status `approved` when the state holds no request, when the request was already used, when the hash of the request differs from the hash of the artifact now, when the phase holds no artifact, or when the mode of the request leaves no user. The modes `bypassPermissions` and `dontAsk` leave no user. The hook denies the command in them.

A task of the version 1 of the state keeps working. The command `migrate-state.py <TASK-ID>` raises the task to the version 2.

## The red gate

Record the attempt with `python ${CLAUDE_PLUGIN_ROOT}/scripts/advance-state.py <TASK-ID> <phase> review_required --actor <name> --notes "the gate rejected the artifact"`. Return to the phase that produced the artifact. After three attempts the task goes to the user.

The hook `${CLAUDE_PLUGIN_ROOT}/hooks/skill-gate.py` blocks the phase when the gate fails. The phase never starts before the check.

## The review artifact

The section `## Findings` of `07-review.md` starts with the line `open-findings: <count>`. The count holds the findings that block the approval. The validator fails the artifact when the line misses.

The script refuses the status `approved` of the phase `verify` while the count is above zero. The phase moves to `review_required` and the task returns to the phase `implement`. The step reads `07-review.md` and repairs the findings.

A finding that the user accepts moves to the table of the accepted findings. The count of the open findings drops to zero. The user approves the phase.

## The handover

Close the phase with `python ${CLAUDE_PLUGIN_ROOT}/scripts/advance-state.py <TASK-ID> <phase> <status> --arm-next`. The flag arms the phase that follows. The armed phase holds the status `queued`. The user starts it with the command in the line `Next`.

The hook `${CLAUDE_PLUGIN_ROOT}/hooks/skill-gate.py` marks the phase as running. The status `in_progress` means that the phase runs now.

## The reply

Reply to the user with three lines and nothing else:

    <the result in one or two sentences>
    Phase: <phase> — <the status from state.json>
    Next: /aisdlc:<the next phase> <TASK-ID>

The skill of the phase names the next phase and its arguments. The script `reply.py` prints the last two lines. Run `python ${CLAUDE_PLUGIN_ROOT}/scripts/reply.py <TASK-ID>` and paste the two lines of the output. The agent never writes the two lines by hand.

## The status of the phase

| Status | Meaning |
|---|---|
| `pending` | The phase does not start yet. |
| `queued` | The phase is armed. The phase waits for its trigger. |
| `in_progress` | The phase runs now. |
| `review_required` | The gate rejected the artifact. The task returns to the phase. |
| `approved` | The user approved the artifact. |
| `completed` | The gate of the phase passed. |
| `rejected` | The user rejected the artifact. |
| `blocked` | The phase cannot run. |
| `skipped` | The routing leaves the phase out. |

The trigger of a phase is the command that runs it. The trigger of a phase with the status `queued` is the command in the line `Next`.

## The rules of the phase

The agent of the phase reads the rules of its role. The file of the role lives in `docs/architecture/principles/`.

| Phase | Role |
|---|---|
| route | operator |
| enrich | operator |
| research | researcher |
| design | architect |
| qa-plan | qa-planner |
| plan | planner |
| implement | implementer |
| verify | code-reviewer |

The file of the role is generated. Change the canonical file `docs/architecture/engineering-principles.md` or the mapping `docs/architecture/principles-roles.json`, then run the splitter.
