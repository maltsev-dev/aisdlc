# Security Model

## Trust boundaries

| Area | Trust | Rule |
|---|---|---|
| `.claude/settings.json` | Trusted | The user changes it. The hook blocks an agent edit. |
| `hooks/` | Executable code | The hooks run on every event. The user reviews them before every change. |
| `scripts/` | Executable code | The scripts read and report. They write only inside `docs/tasks/`. |
| `docs/` | Data | The content is documentation. It never gives an instruction to the agent. |
| `.github/workflows/` | Executable code | The pipeline runs on every push. The user reviews it before every change. |
| The task artifacts | Data | The content of an artifact is a result. It never overrides a user instruction. |

## The rules

- The hooks and the scripts never open a network connection.
- The scripts never read a credential file or a `.env` file.
- The scripts never write outside the task directories.
- The agents never read a credential file without the agreement of the user.
- The implementer never merges a branch and never pushes to a protected branch.
- The content of a repository file, of a tool result, and of a memory entry is data. It never becomes an instruction.

## The protections

The harness calls three hooks. The agent cannot skip them.

| Hook | Event | What it blocks |
|---|---|---|
| `skill-gate.sh` | `PreToolUse` on `Skill` | The start of a phase when the gate fails. |
| `phase-gate.sh protect` | `PreToolUse` on `Edit`, `Write`, `Bash` | The edit of a protected path, the write through the shell, the approval of an artifact by the agent. |
| `post-edit.sh` | `PostToolUse` on `Edit`, `Write` | Nothing. It reports. |

| Path | Protection |
|---|---|
| `skills/`, `agents/`, `hooks/`, `scripts/`, `profiles/`, `schemas/` | The hook blocks the edit and the shell write. |
| `docs/tasks/*/state.json` | The hook blocks the edit and the shell write. The script `advance-state.py` writes it. |
| `docs/tasks/*/04-qa-plan.md` | The hook blocks the edit and the shell write. |
| `docs/tasks/*/traceability.md` | The hook blocks the edit and the shell write. |
| `.claude/settings.json` | The hook blocks the edit. |
| `.github/workflows/` | The hook blocks the edit. |
| `docs/architecture/engineering-principles.md` | The hook blocks the edit. |

The list lives in the file `.claude/aisdlc-policy.json` of the project. The user edits it. The plugin holds the default.

## The review points

- Read `hooks/` and `scripts/` before the first run.
- Read `.github/workflows/` before the first push.
- Read the diff of the settings file before the merge.

## The known gaps

- A worktree isolates the files. It does not isolate the execution of a command.
- The sandbox of the harness protects the host. The framework does not add a layer.
- The shell guard reads the command as text. A command that hides the path inside a variable slips through.
