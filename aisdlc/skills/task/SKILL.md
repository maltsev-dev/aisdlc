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
| `new_task` | creates a task. The title of the task is the id of the task |

## The contract

Read `${CLAUDE_PLUGIN_ROOT}/docs/phase-contract.md`. It holds the task id, the gate, the red gate, and the reply format.

## Steps

1. Run `python "${CLAUDE_PLUGIN_ROOT}/scripts/task.py" list --json`.
2. If the command fails, read the tasks of the project under `aisdlc/docs/tasks/`. The script needs Python.
3. Read the list. Every task holds an id, a title, a status, a phase, and the sessions that work on it.
4. Print the table of the tasks in the chat. The table holds the id, the title, the status, and the phase.
   - The list is empty → print the table with no row. Report that the project holds no task. Go to the step 6.
5. Read the argument of the command. The argument decides the path:
   - `new_task` or `new_task <title>` → go to the step 7.
   - a task id → bind that task with `task.py use <TASK-ID>`. Go to the step 10. Never create a task on this path.
   - nothing → go to the step 6.
6. Show the picker:
   - The project holds no task → skip the picker. Go to the step 7.
   - The project holds tasks → call the tool `AskUserQuestion`.
   - The header is `Task`.
   - The question is `Which task does this session work on?`
   - One option per task. The label is the task id. The description holds the title and the phase.
   - The last option is `Create a new task`. Its description says that the plugin creates a task and asks where the work happens.
   - The tool offers the option `Other`. The user types the id of a task there, or the text `new_task <title>` to create a task with a title.
   - The picker holds one option per task, plus the option `Create a new task`. The tool holds four options at most. Show the active tasks first. The other tasks stay in the table of the step 4.
   - If the tool `AskUserQuestion` is not available, ask the user in the chat. Give the id of every task, the letter of the choice, and the text `new_task <title>`.
   - Read the answer of the user:
     - a task id → bind that task with `task.py use <TASK-ID>`. Go to the step 10.
     - `new_task <title>` → go to the step 7.
     - `new_task` or `Create a new task` → go to the step 7.
7. Create the task:
   - With a title: `python "${CLAUDE_PLUGIN_ROOT}/scripts/task.py" new "<the title>"`.
   - Without a title: `python "${CLAUDE_PLUGIN_ROOT}/scripts/task.py" new`. The title of the task becomes the id of the task. The number of the new task is one greater than the highest number of the project. Never ask the user for the id of a task. Never ask the user for the title of a task. The phase `route` asks the user for the request of the task.
   - The command creates the directory of the task, the state file, and the template of every artifact. The documents of the task live in `aisdlc/docs/tasks/<TASK-ID>/`.
   - Take the id of the new task from the output of the command.
8. Ask where the work happens:
   - Run `python "${CLAUDE_PLUGIN_ROOT}/scripts/task.py" current-branch`. The command prints the branch of the root working directory.
   - Call the tool `AskUserQuestion`. The header is `Branch`. The question is `Where does the work happen?`
   - The first option is `Stay on <the branch of the root>`. Its description says that the work stays on that branch.
   - The second option is `Create a new branch`. Its description says that the plugin creates the branch and checks it out in the root working directory.
   - The tool offers the option `Other`. The user types the name of the branch there.
   - The answer `Stay on <the branch of the root>` → run `python "${CLAUDE_PLUGIN_ROOT}/scripts/task.py" branch <TASK-ID> --current-branch`.
   - The answer `Create a new branch` → ask the name of the branch with the tool `AskUserQuestion`. The first option is `task/<TASK-ID>`. The second option is `feature/<the slug of the title>`. The tool offers the option `Other` for the name of the branch. Then run `python "${CLAUDE_PLUGIN_ROOT}/scripts/task.py" branch <TASK-ID> --branch "<NAME>"`.
   - The command creates the branch from the head commit and checks it out in the root working directory. The command records the branch and the base commit in the state of the task. The plugin creates no worktree.
   - If the tool `AskUserQuestion` is not available, ask the user in the chat. Give the branch of the root, the letter of the choice, and the name of the branch.
9. Bind the new task with `python "${CLAUDE_PLUGIN_ROOT}/scripts/task.py" use <TASK-ID>`.
10. Report the task, the branch, and the next command. Take the next command from the output of the command `task.py use`. Do not build it from the phase.
11. Start the phase `route` of a new task: call the tool `Skill` with the skill `aisdlc:route` and the argument `<TASK-ID>`. The hook `skill-gate.py` checks the gate. The hook blocks the call when the gate fails. The user may call the phase by hand.

## Rules

- The binding belongs to the session. It never changes the binding of another session.
- The user opens a session with `task.py open <TASK-ID>`. The session starts on that task.
- The command of a phase carries the task id. The command wins over the binding.
- The session works on one task at a time. The user switches the task with this skill.
- The agent must not create a task without the word of the user. The command `new_task` and the option `Create a new task` are that word.
- The agent must not change the state of a task. The skill only binds the session.
- The plugin creates no worktree. The work happens in the root working directory.

## Reply

The contract in `docs/phase-contract.md` holds the format of the reply. Run `python ${CLAUDE_PLUGIN_ROOT}/scripts/reply.py <TASK-ID>` and paste the two lines of the output.
