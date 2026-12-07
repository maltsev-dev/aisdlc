---
name: task
description: Show the tasks, pick the task of this session, or create a new task. Use it to switch the session to another task.
disable-model-invocation: true
argument-hint: "[TASK-ID | new_task [title]]"
---

# Task

This skill binds the session to a task. The status line and the gate follow the binding.

## Purpose

Give every session its own task. Keep the parallel work apart.

## The arguments

| Argument | What it does |
|---|---|
| nothing | the picker shows the tasks and the option `Create a new task` |
| `<TASK-ID>` | binds that task. No question |
| `new_task <title>` | creates a task with the title and binds it |
| `new_task` | creates a task with the default title. The default title is the id of the task, for example `TASK-003` |

## The contract

Read `${CLAUDE_PLUGIN_ROOT}/docs/phase-contract.md`. It holds the task id, the gate, the red gate, and the reply format.

## The contract

Read `${CLAUDE_PLUGIN_ROOT}/docs/phase-contract.md`. It holds the task id, the gate, the red gate, and the reply format.

## Steps

1. Run `python "${CLAUDE_PLUGIN_ROOT}/scripts/task.py" list --json`.
2. If the command fails, run `python aisdlc/scripts/task.py list --json` from the root of the project.
3. Read the list. Every task holds an id, a title, a status, a phase, and the sessions that work on it.
4. Print the table of the tasks in the chat. The table holds the id, the title, the status, and the phase.
5. Read the argument of the command. The argument decides the path:
   - `new_task` or `new_task <title>` → go to the step 7.
   - a task id → bind that task with `task.py use <TASK-ID>`. Go to the step 9. Never create a task on this path.
   - nothing → go to the step 6.
6. Show the picker:
   - Call the tool `AskUserQuestion`.
   - The header is `Task`.
   - The question is `Which task does this session work on?`
   - One option per task. The label is the task id. The description holds the title and the phase.
   - The last option is `Create a new task`. Its description says that the title of the new task is the next task id.
   - The tool offers the option `Other`. The user types the id of a task there, or the text `new_task <title>` to create a task with a title.
   - The picker holds four options. Show the active tasks first. The other tasks stay in the table of the step 4.
   - If the tool `AskUserQuestion` is not available, ask the user in the chat. Give the id of every task, the letter of the choice, and the text `new_task <title>`.
   - Read the answer of the user:
     - a task id → bind that task with `task.py use <TASK-ID>`. Go to the step 9.
     - `new_task <title>` → go to the step 7 with that title.
     - `new_task` or `Create a new task` → go to the step 7 without a title.
7. Create the task:
   - With a title: `python "${CLAUDE_PLUGIN_ROOT}/scripts/task.py" new "<the title>"`.
   - Without a title: `python "${CLAUDE_PLUGIN_ROOT}/scripts/task.py" new`.
   - Take the id of the new task from the output of the command.
8. Bind the new task with `python "${CLAUDE_PLUGIN_ROOT}/scripts/task.py" use <TASK-ID>`.
9. Report the task, the phase, and the next command. Take the next command from the output of the command `task.py use`. Do not build it from the phase.

## Rules

- The binding belongs to the session. It never changes the binding of another session.
- The user opens a session with `task.py open <TASK-ID>`. The session starts on that task.
- The command of a phase carries the task id. The command wins over the binding.
- The session works on one task at a time. The user switches the task with this skill.
- The agent must not create a task without the word of the user. The command `new_task` and the option `Create a new task` are that word.
- The agent must not change the state of a task. The skill only binds the session.

## Reply

The contract in `docs/phase-contract.md` holds the format of the reply. The next phase is ``.
