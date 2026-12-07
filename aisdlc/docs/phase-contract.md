# The Phase Contract

Every phase of the framework follows these rules. The skill of the phase holds the steps of the phase. This file holds the mechanics that every phase shares.

Read this file at the start of the phase. It replaces the repeated blocks of the skills.

## The task id

The command of the phase carries the task id. Without it, read the task of the session with `python ${CLAUDE_PLUGIN_ROOT}/scripts/task.py current`. Stop when no task exists.

## The gate

Check the gate before the work: `python ${CLAUDE_PLUGIN_ROOT}/scripts/phase-gate.py check <TASK-ID> <phase>`. Stop when the command fails. The blockers sit in the output of the command.

## The red gate

Record the attempt with `python ${CLAUDE_PLUGIN_ROOT}/scripts/advance-state.py <TASK-ID> <phase> review_required --actor <name> --notes "the gate rejected the artifact"`. Return to the phase that produced the artifact. After three attempts the task goes to the user.

The hook `${CLAUDE_PLUGIN_ROOT}/hooks/skill-gate.py` blocks the phase when the gate fails. The phase never starts before the check.

## The reply

Reply to the user with three lines and nothing else:

    <the result in one or two sentences>
    Phase: <phase> — <the status from state.json>
    Next: /aisdlc:<the next phase> <TASK-ID>

The skill of the phase names the next phase and its arguments.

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
