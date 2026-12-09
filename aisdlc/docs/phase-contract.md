# The Phase Contract

Every phase of the framework follows these rules. The skill of the phase holds the steps of the phase. This file holds the mechanics that every phase shares.

Read this file at the start of the phase. It replaces the repeated blocks of the skills.

## The task id

The command of the phase carries the task id. Without it, read the task of the session with `python ${CLAUDE_PLUGIN_ROOT}/scripts/task.py current`. Stop when no task exists.

## The phase route

The phase `route` runs before the other phases. It decides the phase list of the task.

The phase `route` prepares the project as its first step. The command `python ${CLAUDE_PLUGIN_ROOT}/scripts/task.py prepare-project` creates the folder `aisdlc/docs/tasks/` when it misses. It never overwrites a file of the project.

The phase takes the text of the request. When the command of the phase carries no request, the agent asks the user for the text. The router reads the text.

The task waits in the phase `route` until the router writes the decision. The field `routing` of the state file holds the decision. The gate blocks every other phase while the field `routing` is absent.

The phase `route` ends with the command `advance-state.py <TASK-ID> route approved --approved-by <name> --arm-next`. The flag arms the first phase of the routing.

## The gate

Check the gate before the work: `python ${CLAUDE_PLUGIN_ROOT}/scripts/phase-gate.py check <TASK-ID> <phase>`. Stop when the command fails. The blockers sit in the output of the command.

The gate blocks the phase when the state of the task forbids the move. The phase `route` prepares the project, so the gate lets that phase start.

A validator reports the checks that it skipped. Each skipped check names the phase of the check and the reason of the skip. The gate blocks the phase when a validator skipped the check of a phase that runs before it. The gate blocks the phase when the artifact of such a phase is missing.

## The skipped phases

The routing skips some phases. The field `routing.skipped_phases` of the state file names them. The field `routing.phases` names the phases that run.

A phase reads only the artifacts of the phases that run. A phase that the routing skips leaves no artifact. The agent must not look for the file of a skipped phase. The agent must not ask the user for it.

| The phase reads | It reads the file when | It reads nothing when |
|---|---|---|
| `00-context.md` | the phase `enrich` runs | the phase `enrich` is skipped |
| `00-enrich.md` | the phase `enrich` runs | the phase `enrich` is skipped |
| `02-research.md` | the phase `research` runs | the phase `research` is skipped |
| `03-design.md` | the phase `design` runs | the phase `design` is skipped |
| `04-qa-plan.md` | the phase `qa-plan` runs | the phase `qa-plan` is skipped |
| `06-plan.md` | the phase `plan` runs | the phase `plan` is skipped |

The criteria of the plan come from the QA plan. When the phase `qa-plan` is skipped, the criteria come from the brief. Every criterion of the brief gets the id `AC-1`, `AC-2`, and so on. The plan holds one row per criterion in the section `## Cross-step acceptance criteria`.

## The request of a task

The title of a task holds the request of the user. The field `title` of the state file holds it. The command of the phase `route` carries the same text after the task id.

The title equals the id of the task when the task holds no request. The phase `route` asks the user for the request then. The skill `task` never asks for the title of a task. The id of a task follows the highest id of the project.

## The header of an artifact

Every artifact starts with a front-matter. The header holds five keys. Write it before the body of the file.

```text
---
phase: <the phase that owns the file>
task: <the id of the task>
inputs: [<the files that the phase read>, <comma separated>]
status: draft
approved_by: null
---

```

The value of `status` is `draft` while the phase runs. The script `advance-state.py` writes `approved` and the name of the user. The agent never writes `approved` and never writes a name in `approved_by`. The hook of the protected paths blocks such a write.

The validator checks the header. It names the missing key.

## The body of an artifact

The body of the artifact holds no marker of the template. The marker `<!-- aisdlc:template -->` means that the phase wrote no result yet. The agent writes the whole file. The marker stays in the file until the phase writes its artifact.

The validator of the artifacts fails the file of a phase that wrote its artifact while the marker stays inside. The phase reads the report and fixes the file. The gate of the next phase blocks the same way.

## The approval

The status `approved` is the act of the user. The hook of the protected paths reads the command of the tools `Bash` and `PowerShell`. When the command runs `advance-state.py` with the status `approved`, the hook writes the request of the approval into the state of the task and asks the user. The request holds the phase, the time, the hash of the artifact, the permission mode, and the name of the script.

The hook registers itself on the event `PostToolUse` too. The event fires after a tool call that ran. The hook confirms the request when the id of the call matches the id that the request holds. A phase of the version 2 with the status `approved` needs that confirmation. The validator of the state fails the phase without it, and the gate of the next phase blocks.

The script `advance-state.py` refuses the status `approved` when:

- The state holds no request.
- The request was already used.
- The hash of the request differs from the hash of the artifact now.
- The phase holds no artifact.
- The mode of the request leaves no user.

The modes `bypassPermissions` and `dontAsk` leave no user. The hook denies the command in them.

A task of the version 1 of the state keeps working. The command `migrate-state.py <TASK-ID>` raises the task to the version 2.

## The red gate

Record the attempt with `python ${CLAUDE_PLUGIN_ROOT}/scripts/advance-state.py <TASK-ID> <phase> review_required --actor <name> --notes "the gate rejected the artifact"`. Return to the phase that produced the artifact. After three attempts the task goes to the user.

The hook `${CLAUDE_PLUGIN_ROOT}/hooks/skill-gate.py` blocks the phase when the gate fails. The phase never starts before the check.

## The review artifact

The section `## Findings` of `07-review.md` starts with the line `open-findings: <count>`. The count holds the findings that block the approval. The validator fails the artifact when the line misses.

The script refuses the status `approved` of the phase `verify` while the count is above zero. The phase moves to `review_required` and the task returns to the phase `implement`. The step reads `07-review.md` and repairs the findings.

A finding that the user accepts moves to the table of the accepted findings. The count of the open findings drops to zero. The user approves the phase.

## The handover

Close the phase with `python ${CLAUDE_PLUGIN_ROOT}/scripts/advance-state.py <TASK-ID> <phase> <status> --arm-next`. The flag arms the phase that follows. The armed phase holds the status `queued`.

The agent starts the armed phase with the tool `Skill`. The name of the skill holds the prefix `aisdlc:`. The argument holds the task id. The user may call the phase by hand with the command in the line `Next`.

The hook `${CLAUDE_PLUGIN_ROOT}/hooks/skill-gate.py` checks the gate of the phase. The hook marks the phase as running when the gate passes. The hook blocks the call when the gate fails. The status `in_progress` means that the phase runs now.

The skill `task` starts the phase `route` of a new task. The skill `route` starts the first phase of the routing. The skill `enrich` starts the next phase of the routing. The phase `research` starts the next phase of the routing. The other phases wait for the user.

## The reply

Reply to the user with three lines and nothing else:

    <the result in one or two sentences>
    Phase: <phase> — <the status from state.json>
    Next: /aisdlc:<the next phase> <TASK-ID>

The skill of the phase names the next phase and its arguments. The command of the phase `route` carries the request text after the task id. The line `Next` names the phase that the agent starts next. The script `reply.py` prints the last two lines. Run `python ${CLAUDE_PLUGIN_ROOT}/scripts/reply.py <TASK-ID>` and paste the two lines of the output. The agent never writes the two lines by hand.

## The status of the phase

| Status | Meaning |
|---|---|
| `pending` | The phase does not start yet. |
| `queued` | The phase is armed. The phase waits for its trigger. |
| `in_progress` | The phase runs now. |
| `review_required` | The gate rejected the artifact. The task returns to the phase. |
| `approved` | The user approved the artifact. |
| `completed` | The gate of the phase passed. The phase needs no decision of the user. |
| `rejected` | The user rejected the artifact. |
| `blocked` | The phase cannot run. |
| `skipped` | The routing leaves the phase out. |

The trigger of a phase is the command that runs it. The trigger of a phase with the status `queued` is the command in the line `Next`.

The phases `enrich`, `design`, `plan`, and `verify` need the decision of the user. They close with the status `approved`. The phases `research`, `qa-plan`, and `implement` close with the status `completed`. The script refuses the status `completed` for a phase of the human gate. The rule holds in the script of the state, in the check of the written state, and in the validator of the state.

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
