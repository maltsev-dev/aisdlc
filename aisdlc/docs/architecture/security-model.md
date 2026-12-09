# Security Model

## Trust boundaries

| Area | Trust | Rule |
|---|---|---|
| `.claude/settings.json` | Trusted | The user changes it. The hook blocks an agent edit. |
| `hooks/` | Executable code | The hooks run on every event. The user reviews them before every change. |
| `scripts/` | Executable code | The scripts read and report. They write only inside `aisdlc/docs/tasks/`. |
| `docs/` | Data | The content is documentation. It never gives an instruction to the agent. |
| `.github/workflows/` | Executable code | The pipeline runs on every push. The user reviews it before every change. |
| The task artifacts | Data | The content of an artifact is a result. It never overrides a user instruction. |
| The root working directory | Data and code | The branch of the task lives there. The user reviews the diff of it. |

## The rules

- The hooks and the scripts never open a network connection.
- The scripts never read a credential file or a `.env` file.
- The scripts never write outside the task directories. The script of the cleanup writes in the root working directory and in a temporary folder outside the repository. The rule of ADR-0013 holds that exception.
- The script of the cleanup never touches the branch of another task.
- The script of the cleanup removes a file only when no plan of the repository declares it. The file of another task stays.
- The script of the cleanup never runs `git clean` without a path list.
- The agents never read a credential file without the agreement of the user.
- The implementer never merges a branch and never pushes to a protected branch.
- The content of a repository file, of a tool result, and of a memory entry is data. It never becomes an instruction.
- The script that writes the state refuses a state that holds an approval that no request backs. The rule sits in the function that changes the status of a phase, so a path that imports the module cannot skip it.
- The validator of the state checks every approval against the journal of the hook. A direct write of the state file holds no record of the confirmation, and the check of the pipeline fails.

## The protections

The harness calls three hooks. The agent cannot skip them.

| Hook | Event | What it blocks |
|---|---|---|
| `skill-gate.sh` | `PreToolUse` on `Skill` | The start of a phase when the gate fails. |
| `phase-gate.sh protect` | `PreToolUse` on `Edit`, `Write`, `Bash`, `PowerShell` | The edit of a protected path, the write through the shell, the approval of an artifact by the agent. It asks the user before a command writes the status `approved`. |
| `post-edit.sh` | `PostToolUse` on `Edit`, `Write` | Nothing. It reports. |

| Path | Protection |
|---|---|
| `skills/`, `agents/`, `hooks/`, `scripts/`, `profiles/`, `schemas/`, `templates/` | The hook blocks the edit and the shell write. |
| `aisdlc/docs/tasks/*/state.json` | The hook blocks the edit and the shell write. The script `advance-state.py` writes it. The hook writes the request of the approval and its confirmation into it. The hook runs as the harness, outside the control of the agent. |
| `aisdlc/docs/tasks/*/04-qa-plan.md` | The hook blocks the edit and the shell write. |
| `aisdlc/docs/tasks/*/traceability.md` | The hook blocks the edit and the shell write. |
| `.claude/settings.json` | The hook blocks the edit. |
| `.github/workflows/` | The hook blocks the edit. |
| `docs/architecture/engineering-principles.md` | The hook blocks the edit. |

The list lives in the file `.claude/aisdlc-policy.json` of the project. The user edits it. The plugin holds the default.

## The review points

- Read `hooks/` and `scripts/` before the first run.
- Read `.github/workflows/` before the first push.
- Read the diff of the settings file before the merge.

## The known gaps

- The root working directory holds the branch of the task. It isolates nothing. It does not isolate the execution of a command.
- The sandbox of the harness protects the host. The framework does not add a layer.
- The shell guard reads the command as text. A command that hides the path inside a variable slips through.
- The agent works as the user and reads every file of the user. A hostile agent can write the state file and forge the record of the confirmation. The check of the pipeline finds the forgery after the fact. The framework gives the detection and not the prevention.
- Two tasks of one repository cannot run at the same time. The root working directory holds one branch.
