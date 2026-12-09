# AGENTS.md

This file provides guidance to Claude Code when you work in this repository. It holds the map of the repository and the rules of its agents. The contract of the framework lives in `docs/ARCHITECTURE.md` and in the code of the plugin. Do not repeat it here.

## The core rule

**No agent decides on its own that the work is good enough to move on.** The transition belongs to a deterministic script, an agent reviewer, or the user.

## The documents of the repository

| File | Content |
|---|---|
| `README.md` | the public description of the framework |
| `docs/ARCHITECTURE.md` | the entry point into the documentation. The lifecycle, the gates, the responsibility |
| `aisdlc/docs/architecture/` | the policy and the knowledge base of the framework |
| `aisdlc/docs/gates.md` | the full matrix of the gates |
| `aisdlc/docs/phase-contract.md` | the mechanics that every phase shares |
| `docs/audit/` | the audits of the framework and the known defects |
| `docs/design/` | the design of every feature of the framework |
| `docs/source/` | the material the framework grew from |
| `tests/` | the checks of the framework. The tests build their fixture in a temporary directory |
| `aisdlc/docs/tasks/<TASK-ID>/` | the state and the artifacts of a task. The repository of the framework holds no task |

The rules for the protected paths point at `aisdlc/docs/architecture/`. That path is the layout of a target repository.

## The plugin

The framework ships as a plugin with the name `aisdlc`. The plugin namespaces its components, so the commands never collide with the personal skills of a user.

| Part | Path |
|---|---|
| The skills | `aisdlc/skills/` → `/aisdlc:task`, `/aisdlc:route`, `/aisdlc:enrich`, `/aisdlc:research`, `/aisdlc:design`, `/aisdlc:qa-plan`, `/aisdlc:plan`, `/aisdlc:implement`, `/aisdlc:verify` |
| The agents | `aisdlc/agents/` → `aisdlc:researcher`, `aisdlc:architect`, `aisdlc:arch-judge`, `aisdlc:qa-planner`, `aisdlc:planner`, `aisdlc:implementer`, `aisdlc:code-reviewer` |
| The hooks | `aisdlc/hooks/hooks.json`, the entry points `aisdlc/hooks/*.py`, the wrappers `aisdlc/hooks/*.sh` |
| The scripts | `aisdlc/scripts/` |
| The router profiles | `aisdlc/profiles/` |
| The templates of the artifacts | `aisdlc/templates/` |
| The state schema | `aisdlc/schemas/state.schema.json` |
| The rules of the roles | `aisdlc/docs/architecture/principles/` and `aisdlc/docs/architecture/principles-roles.json` |
| The manifest | `aisdlc/.claude-plugin/plugin.json` |

Load the framework with `claude --plugin-dir aisdlc`. Check it with `claude plugin validate aisdlc`.

The project keeps its own files: `AGENTS.md`, `.claude/settings.json`, `.claude/aisdlc-policy.json`, `tests/`, and `.github/workflows/`.

The phase map, the router, the lifecycle, and the matrix of the responsibility live in `docs/ARCHITECTURE.md`.

## The tasks and the sessions

A session works on one task. The binding lives in the file `.claude/aisdlc/sessions/<session-id>.json`. The folder never enters the git. The session id comes from the variable `CLAUDE_CODE_SESSION_ID`.

The plugin looks for the task of a session in this order: the binding of the session, the variable `AISDLC_TASK`, the pointer `.claude/current-task`, then the only active task of the repository. The binding wins. The user changes it with the skill `/aisdlc:task`.

| Part | Path |
|---|---|
| The script of the tasks | `aisdlc/scripts/task.py` |
| The store of the sessions | `aisdlc/scripts/session.py` |
| The lock and the atomic write | `aisdlc/scripts/store.py` |
| The skill of the picker | `aisdlc/skills/task/SKILL.md` |

## The branch of the task

The work happens in the root working directory on the branch of the task. The plugin creates no worktree. The user chooses the name of the branch.

| Command | What it does |
|---|---|
| `task.py current-branch` | Prints the branch of the root working directory. |
| `task.py branch <TASK-ID> --branch <NAME>` | Creates the branch, checks it out in the root, and records the branch and the base commit. |
| `task.py branch <TASK-ID> --current-branch` | Keeps the branch of the root working directory. |
| `task.py new "<the request>" --branch <NAME>` | Creates the task on the branch. The command creates the branch and checks it out in the root. |
| `task.py new "<the request>" --current-branch` | Creates the task on the branch of the root working directory. |

The state file holds the fields `branch` and `base_commit`. The base commit is the commit the branch started from. The cleanup and the review compare the branch of the task against the base commit.

Two tasks of one repository cannot run at the same time. The root working directory holds one branch. The user needs a second clone for the second task.

## The state file

`state.json` holds the status of the task. The schema sits in `aisdlc/schemas/state.schema.json`. The entities sit in `aisdlc/docs/architecture/domain-model.md`.

| Field | Meaning |
|---|---|
| `task_id` | the identifier of the task |
| `status` | `active`, `blocked`, `completed`, `cancelled` |
| `current_phase` | the phase that runs now |
| `branch` | the branch where the work happens. The field is optional |
| `base_commit` | the commit the branch started from. The field is optional |
| `phases` | the state of every phase of the routing |
| `routing` | the type, the size, the phase list, the skipped phases, the specialization |
| `journal` | the list of the transitions with the actor, the reason, and the evidence |

The entry of a phase holds the status, the artifact, the inputs, the dependencies, the approver, the content hash, the commit, the notes, the number of the attempts, and the request of the approval.

The key `schema_version` holds the value 1 before the request of the approval and the value 2 after it. The script `migrate-state.py <TASK-ID>` raises a task to the version 2.

The script `advance-state.py` writes the file. The hook of the protected paths writes the request of the approval into it. The file sits in the protected paths. The agent never writes it by hand.

The templates of the artifacts live in `aisdlc/templates/`. The command `task.py new` writes them. The marker `<!-- aisdlc:template -->` tells the gate that the artifact holds no result yet. A phase that holds a template blocks the phase that follows it. The agent writes the whole artifact. The validator of the artifacts fails the file of a phase that wrote its artifact while the marker stays inside.

## The identifiers and the traceability chain

The chain links the requirement, the criterion, and the scenario. The validators read the chain.

| Id | Lives in | Meaning |
|---|---|---|
| `REQ-001` | `00-enrich.md` | the requirement of the task |
| `AC-1` | `06-plan.md` | the criterion of a step |
| `TC-01` | `04-qa-plan.md` | the test scenario |
| `S1` | `06-plan.md` | the step of the plan |

The chain runs `REQ` → `AC` → `TC`. The script `validate-traceability.py` fails when a link is missing. The step format of `06-plan.md`:

```text
### Step S1: <name>

- depends_on: []
- files: []
- check: `<the command that proves the step>`
- covers: AC-1
```

Every step holds a check command and one criterion. The dependency graph holds no cycle.

## The response contract

Every reply to the user holds three lines. Nothing else.

    <the result in one or two sentences>
    Phase: <phase> — <the status from state.json>
    Next: /<skill> <arguments>

The first line holds the result. It names what changed and the evidence. No process narration. No recap. No offer of more help. The artifacts hold the full text.

The agent reads `state.json` before it writes the phase line. The script `aisdlc/scripts/reply.py` prints the last two lines. The agent pastes the output. The agent never writes the two lines by hand.

The status `queued` means that the phase is armed. The agent starts the phase with the tool `Skill`. The hook `skill-gate.py` checks the gate before the phase runs.

## The artifact contract

Every artifact starts with a front-matter header. The scripts read it.

```yaml
---
phase: design
task: TASK-001
inputs: [02-research.md]
status: draft
approved_by: null
---
```

The status of the header mirrors the status of the phase in `state.json`. The script `advance-state.py` writes the header when it records the transition. The agent never writes an approval: the hook blocks the content. The validator compares the header with the state, so a drift fails the checks.

Rules:

- The next phase reads the artifact, not the chat history.
- Only the user sets the field `status` to `approved`. The script sets the phase status in `state.json`.
- Every value sits on one line after a `key: ` prefix. A list uses the inline form `[a, b]`. Nested maps and block lists break the parser.
- The phase `enrich` holds two artifacts. The file `00-context.md` holds the context of the user. The section `## Source` holds the path of the file, or the word `chat`. The file `00-enrich.md` holds the brief.
- The title of a task holds the request of the user. The field `title` of `state.json` holds it. The skill `task` never asks for the title. The phase `route` asks for the request then.

## The contract lives in the code

`aisdlc/scripts/aisdlc.py` holds the contract. Every validator imports it.

| Constant | The meaning |
|---|---|
| `PHASES` | The order of the phases. The state machine uses it. |
| `STATUSES` | The status of a phase. The schema and the scripts use it. |
| `ARTIFACTS` | The files of each phase. |
| `REQUIRED_SECTIONS` | The level-two headings of each artifact. The validator checks them. |
| `TASKS_DIR` | The folder of the tasks of the project. It sits under `aisdlc/docs/tasks`. |
| `TEMPLATES_DIR` | The folder of the templates of the artifacts. It sits in `aisdlc/templates`. |
| `TEMPLATE_MARKER` | The marker of a template. It sits in every template. |
| `WRITTEN_STATUSES` | The statuses of the phases that wrote their artifact. The validator of the artifacts fails the file that kept the marker of the template. |
| `allowed_transition` | The rule for a move between the phases. |

Change the contract in that file. Do not repeat it in the Markdown. The other validators import the value.

The scripts find the project root at runtime. They read `CLAUDE_PROJECT_DIR` first. Then they look at the current directory and its parents for `.git` or `aisdlc/docs/tasks`. The current directory wins over the folder of the plugin, so the tasks and the artifacts stay in the project of the user. The scripts work from any directory.

The rule for a transition is strict. The task moves to the next phase of the routing only. The phases with the status `skipped` leave the list. The router needs an existing `state.json`. The flag `--write` stores the decision. The flag also marks the skipped phases.

## The context of a phase

The context of a phase comes from four places. Each place holds one thing.

| Place | What it holds | Who reads it |
|---|---|---|
| The skill of the phase | the steps of the phase | the phase |
| `aisdlc/docs/phase-contract.md` | the task id, the gate, the red gate, the reply format | the phase |
| `aisdlc/docs/architecture/principles/<role>.md` | the rules of the role | the agent of the phase |
| The validators | the rules that a machine can check | the machine |

The file of the role is generated from `aisdlc/docs/architecture/engineering-principles.md` and from `aisdlc/docs/architecture/principles-roles.json`. The script `split-principles.py --write` regenerates it. The CI regenerates the files and fails when the diff shows a change. Change the canonical file or the mapping, then run the script.

## The gates

The full matrix lives in `aisdlc/docs/gates.md`. The rule of the phases lives in `aisdlc/docs/phase-contract.md`.

| Gate | Owner | Checks |
|---|---|---|
| Deterministic | `aisdlc/scripts/` | the artifact structure, the links, the graph, the traceability, the templates |
| Agent reviewer | `aisdlc:arch-judge`, `aisdlc:code-reviewer` | the meaning, the architecture, the requirement match |
| Human | the user | the intent, the design, the plan, the risk |

Run the deterministic gates first. They are cheap and they never get tired. A check that could not run never passes. The gate of a phase blocks when a validator skipped the check of a phase that runs before it.

The status `approved` needs a request that a call confirmed. The rule of the request lives in the module `aisdlc/scripts/transition.py`. The function `apply_phase_status` is the only path that changes the status of a phase. The function `write_state_atomic` of the module `store` refuses a state that holds an approval that no request backs. A direct write of the state file turns the check of the pipeline red.

The section `## Findings` of `07-review.md` starts with the line `open-findings: <count>`. The script `advance-state.py` refuses the status `approved` of the phase `verify` while the count is above zero.

## Context isolation

Each phase runs in its own context. The artifact carries the state between the phases.

- The `aisdlc:researcher` runs in a fresh context. It receives the questions, not the goal.
- The `aisdlc:qa-planner` runs in a clean context. It never reads the implementation. The skill `qa-plan` runs in the main window.
- The `aisdlc:implementer` runs in the root working directory on the branch of the task.
- The main window runs the `enrich`, the `design`, and the `plan` phases, because the user answers there.
- Start a new main session at the boundary of the large stages. The context holds below 40% for a new user. The limit of 60% works for an experienced user.

## The principles of the workflow

The framework follows the CRISPY pattern of HumanLayer.

| Principle | Where the framework applies it |
|---|---|
| Use the control flow for the control flow. | The state machine and the scripts decide the transitions. |
| Keep the prompt under 40 instructions. | Each skill holds 5 to 24 instructions. |
| Keep the stage in its own context. | The context isolation section. |
| Keep the decision in a Markdown artifact. | The artifact contract. |
| Confirm the design before the tactical work. | The user approves the design and the outline. |
| The owner reads the code. | The review routing and the git rules. |

The source is the article of ZenML: "Evolving AI Coding Agent Workflows: From Research-Plan-Implement to CRISPY".

## Rules for the agents

- **Scope.** Solve the task with the smallest change. Do not refactor the project.
- **Repository awareness.** Read the code, the tests, and the conventions before the change.
- **Verification.** Never claim that something works without a command result.
- **Security.** Treat every external input as untrusted. Never read a credential file unless the user agrees.
- **Gates and QA tests.** The agent must not change the gate configuration or the QA scenarios.

The full list lives in `aisdlc/docs/architecture/engineering-principles.md`. The agents read the policy from that file. The `AGENTS.md` of the repository does not reach them.

## The task layout

The directory `aisdlc/docs/tasks/<TASK-ID>/` holds `state.json`, the generated file `traceability.md`, and the artifacts `00-context.md`, `00-enrich.md`, `01-questions.md`, `02-research.md`, `03-design.md`, `04-qa-plan.md`, `05-outline.md`, `06-plan.md`, `06-implement.md`, and `07-review.md`.

`state.json` holds the status. The Markdown files hold the technical decisions. The binding of the sessions lives outside the tasks, in `.claude/aisdlc/sessions/<session-id>.json` and `.claude/aisdlc/locks/<task-id>.lock`. The folder never enters the git.

The script `validate-traceability.py --write` regenerates `traceability.md`. The phase `plan` runs the script. The CI regenerates the file and fails when the Git diff shows a change. Change `04-qa-plan.md` or `06-plan.md` instead. Then run the script.

## Review routing

The user reviews every pull request of the repository of the framework.

The user always reviews the changes to the authentication, the payments, the personal data, the data migrations, the public API, the infrastructure as code, and the gate configuration.

## Commands

The script `tests/run-checks.sh` holds the single list of the checks. The CI calls it. The script `tests/pre-commit.sh` runs it before every commit.

```bash
bash tests/run-checks.sh                     # the validators and the test suites
bash tests/run-checks.sh --validators        # the validators only
bash tests/pre-commit.sh                     # the checks and the whitespace of the diff
bash tests/mutation/run-mutation.sh          # the mutation testing of the plugin (the tool of the audits)
python aisdlc/scripts/phase-gate.py report   # the state of every task
```

The four validators read every task under `aisdlc/docs/tasks/`. They take no task argument. The test scripts run every case. The tests build their fixture in a temporary directory. The repository holds no task. The script of the checks fixes the root of the project, so a run from another folder checks the same project.

| Command | What it does |
|---|---|
| `task.py list` | the tasks and their sessions |
| `task.py current`, `task.py status` | the task of this session |
| `task.py use <TASK-ID>`, `task.py unuse` | the binding of this session |
| `task.py new "<the request>"` | the task, the state, and the templates |
| `task.py prepare-project`, `task.py init` | the layout of the project, the launcher of the status line |
| `task.py branch <TASK-ID> --branch <NAME>` | the branch of the task and the base commit |
| `task.py prepare <TASK-ID>`, `task.py sync <TASK-ID>` | the trunk into the branch of the task |
| `task.py git <TASK-ID>`, `task.py cleanup <TASK-ID>` | the state of the branch, the removal of the junk |
| `route-task.py --text "<the request>" --task <TASK-ID> --write` | the decision of the router |
| `advance-state.py <TASK-ID> <phase> <status>` | the transition of a phase |
| `migrate-state.py <TASK-ID>` | the state of the version 2 |
| `reply.py <TASK-ID>` | the two lines of the footer |

## The environment variables

| Variable | Meaning |
|---|---|
| `CLAUDE_PROJECT_DIR` | The root of the project. The scripts read it first. |
| `CLAUDE_PLUGIN_ROOT` | The root of the plugin. The hooks read it. |
| `CLAUDE_CODE_SESSION_ID` | The id of the session. It names the binding file. |
| `AISDLC_TASK` | The task of the session. It overrides the binding. |
| `AISDLC_WIDTH` | The width of the status line. The value 0 keeps one row. |
| `AISDLC_ASCII` | The value 1 replaces the glyphs with the ASCII ones. |

## The CI

The pipeline `.github/workflows/ci.yml` has two jobs. The job `validate` runs `bash tests/run-checks.sh`, then the report of the phase gate, then the drift check of the rules of the roles, then the drift check of the traceability. The job `shell` runs the syntax check `bash -n` for every file in `aisdlc/hooks/*.sh`, `aisdlc/scripts/*.sh`, `tests/*.sh`, and `tests/mutation/*.sh`.

The pipeline runs on every pull request and on every push to `main` or `master`. It uses Python 3.12. The scripts use the standard library only.

## The mutation testing

The harness lives under `tests/mutation/`. It changes one place of the source at a time and runs the checks of the repository against the change. A change that no check sees is a surviving mutant. The surviving mutant names a weak place of the coverage.

The harness measures the lines that every check executes. It keeps only the mutants that stand on a covered line. It gives every mutant the checks that ran its line. The run holds two passes. The first pass gives every mutant its cheapest check. The second pass gives every check that ran the line to every mutant that survived.

The harness is a tool of the audits. The pipeline does not run it. The run holds 1524 mutants over the core of the plugin and runs the checks of the repository 1524 times. The run takes hours. The developer runs the harness when the coverage of the checks needs a new look.

The report of the run of the 2026-12-09 sits in `docs/audit/2026-12-09-mutation-audit.md`.

## The platform

The scripts run under Python. They run on Windows, macOS, and Linux. The shell wrappers (`phase-gate.sh`, `skill-gate.sh`, `post-edit.sh`) need Bash. On Windows they run under Git Bash.

The harness calls the hooks through `aisdlc/hooks/run-hook.sh`. The script finds `python3` or `python` and runs the entry point of the hook. It stays POSIX. The hooks read the tool input as JSON on stdin. They exit with the code 2 when they block the action.

The plugin provides the status line. The script is `aisdlc/scripts/statusline.sh`. It holds the description of the three rows. The variable `AISDLC_WIDTH` sets the width of the rows.

## The return

When the gate is red, the task returns to the phase that produced the artifact. The phase records the attempt with `advance-state.py <TASK-ID> <PHASE> review_required --actor <name> --notes "the gate rejected the artifact"`. The hook `skill-gate.sh` blocks the start of the next phase and prints the reason. After three attempts the script refuses the record and the gate says that the user must decide. The user resets the counter with `advance-state.py <TASK-ID> <PHASE> in_progress --actor <name>`. The file `aisdlc/docs/gates.md` holds the full description.

## The development mode

The enforcement of the plugin is protected. The user develops the framework itself with the file `.claude/aisdlc-dev-mode`. The hook reads the file. The file sits in no protected list today. The agent must not create it.

The mode unlocks the paths of the plugin only. The paths of the project stay locked in every mode.

## The protected paths

Four hooks run on the events of the agent. The harness calls them. The agent cannot skip them.

| Hook | Event | What it blocks |
|---|---|---|
| `aisdlc/hooks/skill-gate.py` | `PreToolUse` on `Skill` | The start of a phase when the gate fails. The hook fires for the model only. Every phase skill checks the gate itself. |
| `aisdlc/hooks/protect-paths.py` | `PreToolUse` on `Edit`, `Write`, `Bash`, `PowerShell` | The edit of a protected path, the write of a protected path through the shell, and the approval of an artifact by the agent. |
| `aisdlc/hooks/post-edit.py` | `PostToolUse` on `Edit`, `Write` | Nothing. It reports the quick checks. |
| `aisdlc/hooks/task-status.py` | `Stop` | Nothing. It prints the task of the session. |

The policy names the components of the plugin, the state of a task, the settings of the project, the CI, the QA plan, and the engineering principles. The list lives in the file `.claude/aisdlc-policy.json` of the project. The user edits that file. The plugin holds the default list in `aisdlc/hooks/protect-paths.py`. The policy replaces the default list when the file exists.

The guard blocks a write to a protected path. It blocks a write whose content carries an approval. The phase that owns an artifact may write that artifact. The implementer may not write the QA plan.

The user authorizes a change of a protected path in the chat. The agent writes the file with a shell command after the authorization. The user reviews the diff of a protected path before the merge. The agent never writes an approval into an artifact. Only the user approves.

The full text lives in `aisdlc/docs/architecture/security-model.md`.

## Git rules

- Read-only git is always allowed.
- The plugin creates no worktree. The work happens in the root working directory on the branch of the task.
- The skill `task` asks where the work happens. The user stays on the branch of the root working directory or names a new branch. The agent checks the new branch out in the root working directory.
- The implementer agent works in the root working directory. It brings the branch of the task up to date before the step: `task.py prepare <TASK-ID>`. The conflict stays there, so the agent resolves it where it works.
- The implementer agent commits on the branch of the task. The agent names the commit in its reply.
- The command `task.py sync <TASK-ID>` merges the trunk into the branch of the task. It runs before the review. The gate of the phase `verify` blocks a branch that lags behind the trunk.
- The cleanup compares the branch of the task against the base commit. The diff holds the work of the task only.
- The agent resolves a conflict inside the step. It records the file, the two sides, and the choice. It never discards a side to make the merge succeed.
- A conflict that changes the meaning of the requirement stops the step. The user decides.
- The agent never merges a branch and never pushes to a protected branch.
- The user merges the branch of the task into the trunk. The user reads the diff. The agent does not write the commit message for the user.
