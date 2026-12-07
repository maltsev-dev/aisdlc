# The preparation of the project

## Intent

The user must not remember any setup command. The plugin prepares the project at the start of the route phase.

Today the README asks the user to run `task.py init` once and to paste the block of the status line into `.claude/settings.json`. The map of the paths arrives as a silent copy of a generic template. The review routing reads that map, so the routing works on a map that describes no project.

After the change the route phase prepares the project. It reports what it created. It asks the user to confirm the classes of the paths. The gate holds the next phase while the map still carries the marker of the template.

## Goals

- The user runs no setup command.
- The route phase prepares the project. It checks the state of the project. It creates only what is missing.
- The map of the paths becomes a confirmed input of the route phase.
- The gate blocks the phase after the route while the map carries the marker of the template.

## Non-goals

- The plugin does not classify the paths without the user. The classification needs the knowledge of the project.
- The plugin does not write `.claude/settings.json`. The manifest of the plugin declares the status line.
- The phase order stays the same. The route phase stays phase 0.
- The artifact contract stays the same. The route phase keeps no artifact.

## Anti-goals

- A silent copy of the template into the repository of the user without a gate.
- A hook that writes into the repository of the user before the user starts the work.
- A second phase for the preparation. The route phase holds it.

## Constraints

- The paths of the plugin are protected. The user authorizes the change in the chat.
- The scripts use the standard library only. They run on Windows, macOS, and Linux.
- The gate messages follow STE100. One idea per sentence. The active voice. No semicolon.

## Approaches

| # | Approach | Trade-off |
|---|---|---|
| 1 | A hook at the start of the session | The plugin writes into the repository without a request. The user who only asks questions gets an empty `docs/tasks/` and a template map. |
| 2 | Lazy preparation at the creation of the first task | `task.py new` already calls `ensure_project_layout`. The change is small. The command answers no question about the map and holds no gate. |
| 3 | The preparation in the route phase and the map as an input of the gate | The route phase is the first phase and a human gate. The phase prepares the project, reports the result, and asks the user to confirm the map. The gate holds the next phase. |

Chosen: approach 3. The user picked the early preparation with a check that the command already ran, and the map as an input of the route gate.

## The decisions

### The preparation command

- The script `aisdlc/scripts/task.py` gains the subcommand `prepare-project`.
- The command calls `aisdlc.ensure_project_layout()`. It creates `docs/tasks/` and copies the map only when the file is missing. It never overwrites the map of the user.
- The command prints one line. The line names the created paths. The line says that the project holds the layout already when nothing was created.
- The command does not create the launcher of the status line. The launcher serves a project with its own status line. That case stays the job of the manual command `init`.
- The command `init` calls the same function. It keeps the launcher and the block of the settings.

The check of the user works through the behaviour of the command. The command creates only the missing paths. A second call creates nothing and says so.

### The marker of the template

- The file `aisdlc/docs/architecture/domain-map-template.md` starts with the line `<!-- aisdlc:domain-map-template -->`.
- The copy in the project keeps the line.
- The agent removes the line when it writes the map of the project.

### The gate

- The script `aisdlc/scripts/phase-gate.py` adds a blocker to `check_transition`.
- The blocker applies when the target phase is not `route`. The route phase must start, because the route phase holds the preparation.
- The blocker applies when the map of the project is missing. The blocker applies when the map carries the marker of the template.
- The message names the fix. The message names the file.

### The route skill

The skill `aisdlc/skills/route/SKILL.md` gains the steps in this order.

1. Run `python ${CLAUDE_PLUGIN_ROOT}/scripts/task.py prepare-project`. Report one line.
2. Read `docs/architecture/domain-map.md`. When the file carries the marker, the agent lists the paths of the project, proposes a class for each path, and asks the user to confirm. The agent writes the map and removes the marker. When the file holds no marker, the agent reports that the map describes the project.
3. Run the router. Ask the user to confirm the type and the size. The existing step stays.

The confirmation of the map and the confirmation of the routing go in one message. The message holds two blocks.

### The state

The schema `aisdlc/schemas/state.schema.json` stays the same. The route phase keeps `artifact: null`. The confirmation of the map lives in the file and in the journal of the route phase. The gate reads the file.

The hash of the map does not go into the state. The user edits the map at any time. A stored hash would block the later edits of the user.

### The repository of the framework

- The file `docs/architecture/domain-map.md` of this repository describes this repository. It drops the marker of the template. Otherwise the gate blocks every task of this repository.

### The tests

- The file `tests/test-phase-gate.py` gains a case where the map carries the marker. The gate must block. It gains a case where the map describes the project. The gate must pass.
- The file `tests/test-task-cli.py` gains a case for `prepare-project`. The command creates the layout. The second call creates nothing.
- The fixture `tests/fixture.py` gains the map of the project. The fixture must let a test write the map with the marker.

### The documentation

- The file `aisdlc/README.md` changes the section `The setup`. The plugin prepares the project at the start of the route phase. The command `init` stays as an optional command for a project with its own status line.
- The file `AGENTS.md` gains the command `prepare-project` in the list of the commands. The section `The router` gains the map.
- The file `aisdlc/docs/phase-contract.md` gains the map in the gate of the route phase.
- The file `aisdlc/docs/architecture/architecture-decisions.md` gains the decision record of this change.

## What the builder must do

| File | Change |
|---|---|
| `aisdlc/scripts/task.py` | Add the subcommand `prepare-project`. Call it from `init`. |
| `aisdlc/scripts/aisdlc.py` | Add the helper that reads the marker of the map. Add the constant with the marker. |
| `aisdlc/scripts/phase-gate.py` | Add the blocker for the map. |
| `aisdlc/docs/architecture/domain-map-template.md` | Add the marker line. |
| `aisdlc/skills/route/SKILL.md` | Add the steps for the preparation and the map. |
| `aisdlc/docs/phase-contract.md` | Add the map to the gate of the route phase. |
| `aisdlc/docs/architecture/architecture-decisions.md` | Add the decision record. |
| `aisdlc/README.md` | Change the setup section. |
| `AGENTS.md` | Change the commands and the router sections. |
| `docs/architecture/domain-map.md` | Describe this repository. Remove the marker. |
| `tests/fixture.py` | Add the map to the fixture. |
| `tests/test-task-cli.py` | Add the case for `prepare-project`. |
| `tests/test-phase-gate.py` | Add the cases for the gate. |

The builder runs the checks of the CI before the commit. The checks live in the file `.github/workflows/ci.yml`.
