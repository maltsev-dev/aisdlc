---
name: enrich
description: Interview the user and write the task brief. Use it at the start of a non-trivial task.
argument-hint: "[the raw task request]"
---

# Enrich

This phase runs in the main window. The user answers the questions here.

## Purpose

Capture what the code cannot tell: the intent, the acceptance criteria, the limits, and the decisions.

## The contract

Read `${CLAUDE_PLUGIN_ROOT}/docs/phase-contract.md`. It holds the task id, the gate, the red gate, and the reply format.

Read `${CLAUDE_PLUGIN_ROOT}/docs/architecture/principles/operator.md` for the rules of this phase.

## Steps

1. Ask the user for the context of the task. Call the tool `AskUserQuestion`. The header is `Context`. The question is `How do you give the description of the task?`
   - The first option is `Paste the description`. The user types the text in the chat.
   - The second option is `Name a file`. The user names the path of the file. The agent reads the file with the tool of the harness. The agent reads a link with the tool of the web, when the link points to a page.
   - The tool offers the option `Other`. The user gives the text there.
2. Write `aisdlc/docs/tasks/<TASK-ID>/00-context.md`. The file starts with the front-matter. The section `## Context` holds the text of the user. The section `## Source` holds the path of the file, or the word `chat`.
3. Prepare the questions from the context. Ask every question in one message. The tool `AskUserQuestion` holds four questions at most. Use the tool more than once when the questions do not fit. Give the recommended answer with every question.
4. Do not ask about the code. Read the code instead.
5. Write `aisdlc/docs/tasks/<TASK-ID>/00-enrich.md`. The file starts with the front-matter. The contract holds the header.
6. Show the summary. Ask the user to confirm it.
7. Close the phase: `python ${CLAUDE_PLUGIN_ROOT}/scripts/advance-state.py <TASK-ID> enrich approved --approved-by <name> --arm-next`. The flag arms the next phase.
8. Start the next phase: call the tool `Skill` with the skill of the next phase of the routing and the argument `<TASK-ID>`. The next phase comes from the routing. Read it from the line `Next` of the reply. The hook `skill-gate.py` checks the gate. The hook blocks the call when the gate fails. The user may call the phase by hand.

## The artifacts

The phase holds two files.

| File | Meaning |
|---|---|
| `00-context.md` | the context of the user. The sections are `## Context` and `## Source`. |
| `00-enrich.md` | the brief. The sections are `## Goal`, `## Constraints`, `## Out of scope`, `## Acceptance criteria`, `## Assumptions`, `## Open questions`. |

Give each acceptance criterion of the brief its own id. The ids run `REQ-001`, `REQ-002`, and so on. The id sits at the start of the line of the criterion. The validator reads the ids of the section `## Acceptance criteria`.

## Rules

- Do not propose a solution.
- Do not start the research phase before the confirmation.
- Mark every assumption as an assumption.
- Skip the phases that the routing marks as skipped.

## Reply

The contract in `docs/phase-contract.md` holds the format of the reply. Run `python ${CLAUDE_PLUGIN_ROOT}/scripts/reply.py <TASK-ID>` and paste the two lines of the output.
