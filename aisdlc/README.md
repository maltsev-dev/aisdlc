# AISDLC Framework

The plugin holds the workflow of the AISDLC framework. It defines the phases, the artifact contract, the agent permissions, and the machine checks that decide whether the work may move on.

**No agent decides on its own that the work is good enough to move on.** The transition belongs to a deterministic script, an agent reviewer, or the user.

## The install

In a Claude Code session:

```text
/plugin install aisdlc --marketplace maltsev-dev/aisdlc
```

In the shell:

```bash
claude plugin install aisdlc --marketplace maltsev-dev/aisdlc
```

The scope `user` gives the plugin in every project of the machine. The scope `project` gives it to everyone who works in the repository.

## The parts

| Part | Path | What it holds |
|---|---|---|
| The skills | `skills/` | The procedure of every phase. The commands hold the prefix `aisdlc:` |
| The agents | `agents/` | The specialised executors. The names hold the prefix `aisdlc:` |
| The hooks | `hooks/hooks.json` | The gate, the quick checks, the report of the session |
| The scripts | `scripts/` | The state machine, the validators, the router, the tasks, the sessions, the status line |
| The profiles | `profiles/` | The task types of the router |
| The state schema | `schemas/state.schema.json` | The contract of the state file |
| The policy | `docs/architecture/` | The rules of the agents and the knowledge base of the framework |

## The requirements

| Requirement | Note |
|---|---|
| Python 3.9 or later | The hooks find `python3` or `python`. The scripts use the standard library only |
| A POSIX shell | The hooks run with `sh` on macOS and Linux and with Git Bash on Windows |
| The folder `docs/tasks/` in the target project | The phase `route` creates the folder and the map of the paths |

## The setup

The phase `/aisdlc:route` prepares the project. The user runs no setup command before it.

The phase runs the command once in the project. The plugin writes its layout into the project of the user.

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/task.py" prepare-project
```

The command creates:

| Path | Content |
|---|---|
| `docs/tasks/` | The folder of the tasks. Every task holds its state and its artifacts |
| `docs/architecture/domain-map.md` | The class map of the paths of the project. The plugin holds a generic template |

The command creates a path only when the path misses. It never overwrites a file of the project.

The phase reads the map of the paths. The user confirms the class of each path. The agent writes the map of the project and removes the marker of the template.

The user commits the file `docs/architecture/domain-map.md`. A worktree holds the file only when the git tracks it.

The command `init` stays optional. It prepares the project and writes the launcher of the status line.

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/task.py" init
```

The command creates the launcher `.claude/aisdlc/statusline.sh`. The launcher finds the plugin on the machine at every start. The command prints the block of the status line. The user adds it to `.claude/settings.json` of the project.

The tasks and the artifacts stay in the project of the user. The folder of the plugin never holds a task.

## The commands

```text
/aisdlc:task                     the tasks of the session
/aisdlc:route TASK-001           the type and the size of the task
/aisdlc:enrich TASK-001          the brief of the task
/aisdlc:research TASK-001        the facts of the system
/aisdlc:design TASK-001          the target design
/aisdlc:qa-plan TASK-001         the test strategy
/aisdlc:plan TASK-001            the steps of the work
/aisdlc:implement TASK-001 S1    one step of the plan
/aisdlc:verify TASK-001          the review of the change
```

## The status line

The plugin provides the status line. The manifest declares it:

```json
"settings": {
  "statusLine": {
    "type": "command",
    "command": "bash \"${CLAUDE_PLUGIN_ROOT}/scripts/statusline.sh\"",
    "padding": 0,
    "refreshInterval": 1
  }
}
```

The status line turns on when the plugin is enabled. The settings of the project override the settings of the plugin. A user who wants another status line sets one in `.claude/settings.json` of the project.

The command `init` writes a launcher into the project. The launcher finds the plugin on the machine at every start, so it keeps working after an update of the plugin. The user points the setting of the project at the launcher:

```json
"statusLine": {
  "type": "command",
  "command": "bash \"$CLAUDE_PROJECT_DIR/.claude/aisdlc/statusline.sh\"",
  "padding": 0,
  "refreshInterval": 1
}
```

The status line reads the task of the session from the project.

## The policy

The list of the protected paths lives in the project. The plugin holds the default list.

```json
{
  "protected_paths": [
    ".claude/settings.json",
    ".github/workflows/",
    "docs/tasks/*/state.json"
  ]
}
```

The user edits the file `.claude/aisdlc-policy.json` of the project. The plugin holds the default list in `hooks/protect-paths.py`.

The file `.claude/aisdlc-dev-mode` opens the development mode. It unlocks the paths of the plugin for the user. The paths of the project stay locked in every mode.

## The documentation

The README of the repository holds the full description of the framework: `https://github.com/maltsev-dev/aisdlc`.
