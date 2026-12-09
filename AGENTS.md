# AGENTS.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

# AISDLC Framework — Repository Guide

This repository holds a reusable engineering workflow for coding agents. It defines phases, artifact contracts, agent permissions, and machine checks.

``` bash
claude --plugin-dir aisdlc
```

## The core rule

**No agent decides on its own that the work is good enough to move on.** The transition belongs to a deterministic script, an agent reviewer, or the user.

## The documents of the repository

| File | Content |
|---|---|
| `README.md` | the public description of the framework |
| `aisdlc/docs/architecture/` | the policy and the knowledge base of the framework |
| `docs/source/` | the material the framework grew from |
| `docs/audit/00-audit.md` | the audit of the framework and the known defects |
| `tests/` | the checks of the framework. The tests build their fixture in a temporary directory |
| `aisdlc/docs/tasks/<TASK-ID>/` | the state and the artifacts of a task. The repository of the framework holds no task |

The policy documents live in `aisdlc/docs/architecture/`.

| File | Content |
|---|---|
| `engineering-principles.md` | the rules the agents follow |
| `architecture-rules.md` | the rules ARCH-001 and ARCH-002 |
| `architecture-decisions.md` | the decisions of the framework |
| `domain-model.md` | the entities of the framework |
| `security-model.md` | the trust boundaries |
| `system-overview.md` | the picture of the system |

The rules for the protected paths point at `docs/architecture/`. That path is the layout of a target repository.

## The plugin

The framework ships as a plugin with the name `aisdlc`. The plugin namespaces its components, so the commands never collide with the personal skills of a user.

| Part | Path |
|---|---|
| The skills | `aisdlc/skills/` → `/aisdlc:task`, `/aisdlc:route`, `/aisdlc:enrich`, `/aisdlc:research`, `/aisdlc:design`, `/aisdlc:qa-plan`, `/aisdlc:plan`, `/aisdlc:implement`, `/aisdlc:verify` |
| The agents | `aisdlc/agents/` → `aisdlc:researcher`, `aisdlc:architect`, `aisdlc:arch-judge`, `aisdlc:qa-planner`, `aisdlc:planner`, `aisdlc:implementer`, `aisdlc:code-reviewer` |
| The hooks | `aisdlc/hooks/hooks.json`, the entry points `aisdlc/hooks/*.py`, and the wrappers `aisdlc/hooks/*.sh` |
| The scripts | `aisdlc/scripts/` |
| The router profiles | `aisdlc/profiles/` |
| The templates of the artifacts | `aisdlc/templates/` |
| The state schema | `aisdlc/schemas/state.schema.json` |
| The phase contract | `aisdlc/docs/phase-contract.md` |
| The rules of the roles | `aisdlc/docs/architecture/principles/` and `aisdlc/docs/architecture/principles-roles.json` |
| The manifest | `aisdlc/.claude-plugin/plugin.json` |

Load the framework with `claude --plugin-dir aisdlc`. Check it with `claude plugin validate aisdlc`.

The project keeps its own files: `AGENTS.md`, `.claude/settings.json`, `.claude/aisdlc-policy.json`, `tests/`, and `.github/workflows/`.

## Phase map

| # | Phase | Mechanism | Artifact | Gate |
|---|---|---|---|---|
| 0 | Route | skill `/aisdlc:route` | `state.json` | the user confirms the type and the size |
| 1 | Enrich | skill `/aisdlc:enrich` in the main window | `00-context.md`, `00-enrich.md` | user confirms |
| 2 | Research | skill launches the agent `aisdlc:researcher` | `01-questions.md`, `02-research.md` | the script checks each `path:line` |
| 3 | Design | skill `/aisdlc:design` in the main window, then the agent `aisdlc:arch-judge` | `03-design.md` | the script checks the draft, then the user approves 100% |
| 4 | QA plan | skill `/aisdlc:qa-plan` launches the agent `aisdlc:qa-planner` in its own context | `04-qa-plan.md` | the traceability matrix has no hole |
| 5 | Plan | skill `/aisdlc:plan` | `05-outline.md`, `06-plan.md`, `state.json` | the script checks the phase graph |
| 6 | Implement | skill `/aisdlc:implement <id>`, the agent `aisdlc:implementer` in the root working directory | `06-implement.md`, a commit slice | the hooks and the CI |
| 7 | Verify | skill `/aisdlc:verify`, the agents `aisdlc:arch-judge` and `aisdlc:code-reviewer` | `07-review.md` | the CI, the count of the open findings, the user by risk |

The phases 8 and 9 (deploy, end-to-end QA) belong to the CI pipeline. They do not run in the main window.

The agent starts the next phase. The skill `task` starts the phase `route`. The skill `route` starts the first phase of the routing. The skill `enrich` starts the phase `research`. The other phases wait for the user. The flag `disable-model-invocation` stays only on the skill `task`.

## The router

The phase `/aisdlc:route` runs before the first phase. It decides which phases the task needs.

The phase prepares the project first. The command `task.py prepare-project` creates `aisdlc/docs/tasks/` when it misses. It never overwrites a file of the project.

| Type | Phases | Note |
|---|---|---|
| feature | the full cycle | The design and the QA plan are required. |
| bugfix | without the design | The research runs blind. The first step writes the failing test. |
| refactor | with the design | The design fixes the target structure. |
| tests | with the QA plan only | The implementation writes the tests. |
| docs | without the design and the QA plan | The implementation changes the text only. |
| chore | without the design and the QA plan | The implementation changes the configuration. |
| spike | the research only | The artifact holds the comparison of the options. |

| Size | Minimum phases |
|---|---|
| trivial | implement, verify |
| small | enrich, plan, implement, verify |
| medium | enrich, research, plan, implement, verify |
| large | the full cycle |

The router proposes. The user confirms. The script stores the decision in `state.json` and marks the skipped phases with the status `skipped`.

The profiles live in `aisdlc/profiles/`. The script is `aisdlc/scripts/route-task.py`.

## The tasks and the sessions

A session works on one task. The binding lives in the file `.claude/aisdlc/sessions/<session-id>.json`. The folder never enters the git.

The plugin looks for the task of a session in this order:

| Order | Source |
|---|---|
| 1 | the binding of the session |
| 2 | the variable `AISDLC_TASK` |
| 3 | the pointer of the project `.claude/current-task` |
| 4 | the only active task of the repository |

The binding wins. The user changes it at runtime with the skill `/aisdlc:task`.

The session id comes from the variable `CLAUDE_CODE_SESSION_ID`. The status line reads the same id from the field `session_id` of its input.

| Part | Path |
|---|---|
| The script of the tasks | `aisdlc/scripts/task.py` |
| The store of the sessions | `aisdlc/scripts/session.py` |
| The lock and the atomic write | `aisdlc/scripts/store.py` |
| The skill of the picker | `aisdlc/skills/task/SKILL.md` |

The script `task.py` creates the tasks, lists them, binds a session, and opens a session on a task. The skill `/aisdlc:task` does the same from the chat.

The command of a phase carries the task id. The binding of the session is the fallback. The gate of the phases uses the same order.

## The branch of the task

The work happens in the root working directory on the branch of the task. The plugin creates no worktree. The user chooses the name of the branch.

| Command | What it does |
|---|---|
| `task.py current-branch` | Prints the branch of the root working directory. |
| `task.py branch <TASK-ID> --branch <NAME>` | Creates the branch, checks it out in the root, and records the branch and the base commit. |
| `task.py branch <TASK-ID> --current-branch` | Keeps the branch of the root working directory. |
| `task.py new "<the request>" --branch <NAME>` | Creates the task on the branch. The command creates the branch and checks it out in the root. |
| `task.py new "<the request>" --current-branch` | Creates the task on the branch of the root working directory. |

The command `task.py worktree` and the command `task.py ff` are gone. The script `aisdlc/scripts/create-worktree.sh` is gone. The module `aisdlc/scripts/worktree.py` keeps the helpers of the git.

The state file holds the fields `branch` and `base_commit`. The cleanup and the review compare the branch of the task against the base commit. The base commit is the commit the branch started from.

Two tasks of one repository cannot run at the same time. The root working directory holds one branch. The user needs a second clone for the second task.

## The templates of the artifacts

The command `task.py new` writes the directory of the task, the state file, and a template of every artifact. The templates live in `aisdlc/templates/`. One file per artifact. The file carries the same name as the artifact.

The template holds the front matter of the phase, the sections that the validator requires, and the marker `<!-- aisdlc:template -->`.

The marker tells the gate that the artifact holds no result yet. The gate of a phase reads the marker of the artifacts of the phases that ran before. A phase that holds a template blocks the phase that follows it. The helper `aisdlc.is_template(path)` reads the marker. The phase `route` removes the templates of the phases that the routing skips.

## The state file

`state.json` holds the status of the task. The schema sits in `aisdlc/schemas/state.schema.json`.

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

The state holds the key `schema_version`. The value 1 means the state before the request of the approval. The value 2 means the state that holds the request. The script `migrate-state.py <TASK-ID>` raises a task to the version 2.

The script `advance-state.py` writes the file. The hook of the protected paths writes the request of the approval into it. The file sits in the protected paths. The agent never writes it by hand.

## The identifiers and the traceability chain

The chain links the requirement, the criterion, and the scenario. The validators read the chain.

| Id | Lives in | Meaning |
|---|---|---|
| `REQ-001` | `00-enrich.md` | the requirement of the task |
| `AC-1` | `06-plan.md` | the criterion of a step |
| `TC-01` | `04-qa-plan.md` | the test scenario |
| `S1` | `06-plan.md` | the step of the plan |

The chain runs `REQ` → `AC` → `TC`. The script `validate-traceability.py` fails when a link is missing.

The step format of `06-plan.md`:

```text
### Step S1: <name>

- depends_on: []
- files: []
- check: `<the command that proves the step>`
- covers: AC-1
```

Every step holds a check command and one criterion. The dependency graph holds no cycle.

## Response contract

Every reply to the user holds three lines. Nothing else.

    <the result in one or two sentences>
    Phase: <phase> — <the status from state.json>
    Next: /<skill> <arguments>

Rules:

- The first line holds the result. It names what changed and the evidence.
- No process narration. No recap. No offer of more help.
- The artifacts hold the full text. The contract applies to the reply only.
- The agent reads `state.json` before it writes the phase line.
- The script `aisdlc/scripts/reply.py` prints the last two lines. The agent pastes the output. The agent never writes the two lines by hand.

The status `queued` means that the phase is armed. The agent starts the phase with the tool `Skill`. The user may call the phase by hand with the command in the line `Next`. The hook `skill-gate.py` checks the gate before the phase runs.

## Artifact contract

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

The value of the field `status` is `draft` or `approved`. The value of the field `approved_by` is the name of the person who approved. The value `null` means that nobody approved yet.

Rules:

- The next phase reads the artifact, not the chat history.
- Only the user sets the field `status` to `approved`.
- The script sets the phase status in `state.json`. The agent never does.

The parser `read_front_matter` in `aisdlc/scripts/aisdlc.py` reads the header line by line. It uses no YAML library.

- Every value sits on one line after a `key: ` prefix.
- A list uses the inline form `[a, b]`. The parser splits the value on commas.
- Nested maps and block lists break the parser. Do not write them.

The constant `REQUIRED_SECTIONS` names the level-two headings of each artifact. The script `validate-artifacts.py` checks them.

## The request of a task

The title of a task holds the request of the user. The field `title` of `state.json` holds it. The command of the phase `route` carries the same text after the task id.

The title equals the id of the task when the task holds no request. The phase `route` asks the user for the request then. The script `route-task.py` refuses an empty request and returns the code 2. The script stores the request as the title when the title holds no request.

The skill `task` never asks for the title of a task. The id of a task follows the highest id of the project. The command `task.py new` takes the title as its argument.

## The context of the user

The phase `enrich` holds two artifacts. The file `00-context.md` holds the context of the user. The section `## Context` holds the text. The section `## Source` holds the path of the file, or the word `chat`. The file `00-enrich.md` holds the brief.

The phase `research` reads the context before the brief. The phase `enrich` asks the user for the context first. The agent prepares the questions from the context and asks them all in one message.

## The skipped phases

The routing skips some phases. The field `routing.skipped_phases` of `state.json` names them. The field `routing.phases` names the phases that run.

A phase reads only the artifacts of the phases that run. A phase that the routing skips leaves no artifact. The agent must not look for the file of a skipped phase. The agent must not ask the user for it.

The criteria of the plan come from the QA plan. When the phase `qa-plan` is skipped, the criteria come from the brief. Every criterion of the brief gets the id `AC-1`, `AC-2`, and so on.

## The contract lives in the code

`aisdlc/scripts/aisdlc.py` holds the contract. Every validator imports it.

| Constant | The meaning |
|---|---|
| `PHASES` | The order of the phases. The state machine uses it. |
| `STATUSES` | The status of a phase. The schema and the scripts use it. |
| `ARTIFACTS` | The files of each phase. |
| `REQUIRED_SECTIONS` | The level-two headings of each artifact. The validator checks them. |
| `TASKS_DIR` | The folder of the tasks of the project. It sits under `aisdlc/docs/tasks`. |
| `TEMPLATES_DIR` | The folder of the templates of the artifacts. It sits under `aisdlc/templates`. |
| `TEMPLATE_MARKER` | The marker of a template. It sits in every template. |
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

The skill of the phase points to the contract and to the file of the role. The agent reads the file of its role. The file of the role is generated from `aisdlc/docs/architecture/engineering-principles.md` and from `aisdlc/docs/architecture/principles-roles.json`.

The script `split-principles.py --write` regenerates the files of the roles. The CI regenerates them and fails when the diff shows a change. Change the canonical file or the mapping, then run the script.

## Gate types

| Gate | Owner | Checks |
|---|---|---|
| Deterministic | `aisdlc/scripts/` | the artifact structure, the links, the graph, the traceability, the templates |
| Agent reviewer | `aisdlc:arch-judge`, `aisdlc:code-reviewer` | the meaning, the architecture, the requirement match |
| Human | the user | the intent, the design, the plan, the risk |

Run the deterministic gates first. They are cheap and they never get tired.

A check that could not run never passes. Every validator returns the errors and the skipped checks. The gate of a phase blocks when a validator skipped the check of a phase that runs before it.

The status `approved` needs a request that a call confirmed. The hook of the protected paths writes the request into the state of the task and asks the user. The event `PostToolUse` confirms the request when the call that the hook asked about ran. The script that closes the phase refuses the status when the state holds no request, when the request was already used, when the hash of the artifact in the request differs, when the phase holds no artifact, or when the mode of the request leaves no user.

The rule of the request lives in the module `aisdlc/scripts/transition.py`. The function `apply_phase_status` is the only path that changes the status of a phase. The function `write_state_atomic` of the module `store` refuses a state that holds an approval that no request backs. The validator of the state checks that the journal of the phase `approved` holds the confirmation of the hook with the id of the call that the request holds. A direct write of the state file turns the check of the pipeline red.

## Context isolation

Each phase runs in its own context. The artifact carries the state between the phases.

- The `aisdlc:researcher` runs in a fresh context. It receives the questions, not the goal.
- The `aisdlc:qa-planner` runs in a forked context. It never reads the implementation.
- The `aisdlc:implementer` runs in the root working directory on the branch of the task.
- The main window runs the `enrich`, the `design`, and the `plan` phases, because the user answers there.
- Start a new main session at the boundary of the large stages. The context holds below 40% for a new user. The limit of 60% works for an experienced user.

## The principles of the workflow

The framework follows the CRISPY pattern of HumanLayer.

| Principle | Where the framework applies it |
|---|---|
| Use the control flow for the control flow. | The state machine and the scripts decide the transitions. |
| Keep the prompt under 40 instructions. | Each skill holds 8 to 12 instructions. |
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

The full list lives in `aisdlc/docs/architecture/engineering-principles.md`.

The agents read the policy from that file. The `AGENTS.md` of the repository does not reach them. When you change the principles, change the file in `aisdlc/docs/architecture/`.

## Task layout

```text
aisdlc/docs/tasks/<TASK-ID>/
  state.json          # the state machine, the source of truth for the status
  traceability.md     # the generated matrix. Do not edit it by hand.
  00-context.md
  00-enrich.md
  01-questions.md
  02-research.md
  03-design.md
  04-qa-plan.md
  05-outline.md
  06-plan.md
  06-implement.md
  07-review.md
```

`state.json` holds the status. The Markdown files hold the technical decisions.

Every artifact exists as a template from the start. The command `task.py new` writes the templates. The marker `<!-- aisdlc:template -->` tells the gate that the artifact holds no result yet.

The binding of the sessions lives outside the tasks:

```text
.claude/aisdlc/sessions/<session-id>.json   # the task of the session
.claude/aisdlc/locks/<task-id>.lock         # the lock of the state
```

The folder never enters the git.

The journal lives in the field `journal` of `state.json`. The repository holds no `journal.jsonl` file.

The script `validate-traceability.py --write` regenerates `traceability.md`. The CI regenerates the file and fails when the Git diff shows a change. Change `04-qa-plan.md` instead. Then run the script.

## Phase order and sizes

| Phase | Order |
|---|---|
| enrich | 1 |
| research | 2 |
| design | 3 |
| qa-plan | 4 |
| plan | 5 |
| implement | 6 |
| verify | 7 |

Not every task needs every phase.

| Size | Process |
|---|---|
| Trivial | The normal CI gates. No task directory. |
| Small | A short plan with the user approval. Then the implementation. |
| Medium | Research, plan, implement. |
| Large or a core task | The full cycle. |

## Review routing

The user reviews every pull request of the repository of the framework.

The user always reviews the changes to the authentication, the payments, the personal data, the data migrations, the public API, the infrastructure as code, and the gate configuration.

## Commands

The CI runs these checks. Run them all before you commit.

```bash
python tests/validate-plugin.py                  # the manifest and the components
python aisdlc/scripts/validate-state.py         # the state schema and the transitions
python aisdlc/scripts/validate-artifacts.py     # the front-matter and the required sections
python aisdlc/scripts/validate-traceability.py  # requirement, design, test
python aisdlc/scripts/validate-phase-graph.py   # the dependency graph
python tests/split-principles.py                # the rules of the roles
python tests/test-router.py                     # the task types and the sizes
python tests/test-phase-gate.py                 # the gate and the return
python tests/test-task-cli.py                   # the tasks, the sessions, the lock
python tests/test-reply.py                      # the handover and the footer of the reply
python tests/test-traceability.py               # the traceability of a task without a QA plan
python tests/test-cleanup.py                    # the cleanup of the branch of a task
python tests/test-approval-bypass.py         # the paths that grant an approval without the user
```

The four validators read every task under `aisdlc/docs/tasks/`. They take no task argument. The script `validate-plugin.py` checks the plugin only. The test scripts run every case. They have no flag for one case. The tests build their fixture in a temporary directory. The repository holds no task.

The other commands of the workflow:

```bash
bash aisdlc/hooks/phase-gate.sh check TASK-001 design  # may the task enter the phase?
bash aisdlc/hooks/phase-gate.sh report                # the state of every task
python aisdlc/scripts/phase-gate.py report             # the same report for the CI
python aisdlc/scripts/route-task.py --text "<the request>" --task TASK-001 --write
python aisdlc/scripts/advance-state.py TASK-001 design approved --actor <name> --approved-by <name> --arm-next
python aisdlc/scripts/migrate-state.py TASK-001         # raise the state of the task to the version 2
python aisdlc/scripts/reply.py TASK-001                # the two lines of the footer
python aisdlc/scripts/task.py list                    # the tasks and their sessions
python aisdlc/scripts/task.py prepare-project        # create the missing paths of the project: the folder of the tasks
python aisdlc/scripts/task.py init                    # prepare the project and write the launcher of the status line
python aisdlc/scripts/task.py current                 # the task of this session
python aisdlc/scripts/task.py status                  # one line about the task of this session
python aisdlc/scripts/task.py use TASK-001            # bind this session to the task
python aisdlc/scripts/task.py unuse                  # remove the binding of this session
python aisdlc/scripts/task.py sessions                # the sessions of the project
python aisdlc/scripts/task.py new "<the request>"     # create the task, the state, and the templates
python aisdlc/scripts/task.py new "<the request>" --branch <NAME>  # create the task and check the branch out in the root
python aisdlc/scripts/task.py new "<the request>" --current-branch # create the task on the branch of the root
python aisdlc/scripts/task.py current-branch          # print the branch of the root working directory
python aisdlc/scripts/task.py branch TASK-001 --branch <NAME>      # record the branch and the base commit of the task
python aisdlc/scripts/task.py branch TASK-001 --current-branch     # keep the branch of the root working directory
python aisdlc/scripts/task.py sync TASK-001            # merge the trunk into the branch of the task
python aisdlc/scripts/task.py git TASK-001             # the state of the branch of the task
python aisdlc/scripts/task.py prepare TASK-001         # merge the trunk into the branch of the task before a step
python aisdlc/scripts/task.py cleanup TASK-001        # remove the junk that the branch must not carry
python aisdlc/scripts/task.py open TASK-001           # start a session on the task
```

The script `tests/pre-commit.sh` runs the validators, the tests, and the whitespace check of the diff. Use it before a commit.

The validators write the file `traceability.md` only with the flag `--write`. The CI runs that flag on the tasks of the project and then runs `git diff --exit-code -- aisdlc/docs/tasks`. The CI fails when the file drifts.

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

The pipeline `.github/workflows/ci.yml` has two jobs.

| Job | The steps |
|---|---|
| `validate` | the ten checks of the list above, then the report of the phase gate, then the drift check of the rules of the roles |
| `shell` | the syntax check `bash -n` for every file in `aisdlc/hooks/*.sh`, `aisdlc/scripts/*.sh`, and `tests/*.sh` |

The pipeline runs on every pull request and on every push to `main` or `master`. It uses Python 3.12. The scripts use the standard library only.

## The platform

The scripts run under Python. They run on Windows, macOS, and Linux.

The shell wrappers (`phase-gate.sh`, `skill-gate.sh`, `post-edit.sh`) need Bash. On Windows they run under Git Bash.

The harness calls the hooks through `aisdlc/hooks/run-hook.sh`. The script finds `python3` or `python` and runs the entry point of the hook. It stays POSIX. The harness runs it with `sh` on macOS and Linux and with Git Bash on Windows.

The hooks read the tool input as JSON on stdin. They exit with the code 2 when they block the action.

## The status line

The plugin provides the status line. The manifest holds the key `settings` with the property `statusLine`. The settings of the project override the settings of the plugin. The command `init` writes a launcher into the project for a user who wants another status line.

The terminal shows three rows under the Claude Code prompt. Every block stays on one row.

| Row | Content |
|---|---|
| 1 | The task id, the routing, the current phase, the timer, the marker of the human gate, and the command of the next phase. |
| 2 | The phases of the task with their colors. |
| 3 | The model, the context bar, the reasoning effort, the tokens of the last call, and the repository link. |

The tokens of the last call:

| Glyph | Meaning |
|---|---|
| ▼ | The input tokens of the last call. |
| ▲ | The output tokens of the last call. |
| ◕ | The tokens that the call read from the cache. |

The variable `AISDLC_WIDTH` sets the width of the rows. The value 0 keeps one row. The value 76 wraps the long blocks.

| Row | Glyph |
|---|---|
| 1 | ☕︎ the task |
| 2 | ⌘ the flow of the phases |
| 3 | ☁ the session |

The glyph of a row and three spaces stand before the text. The text of every row starts in the same column.

The task id links to the file `state.json` of the task. The link uses the scheme `file`. The terminal opens the file on a click. The name of the repository links to the remote, when the repository has one.

The fields of the header:

| Field | Meaning |
|---|---|
| `now` | The current phase. |
| `timer` | The time since the phase started. It comes from the journal. |
| `awaiting you` | The current phase is a human gate and it waits for the decision. |
| `next` | The command of the next phase. The step follows the command of the implementation. |

The task id and the repository name are clickable links. The escape sequence OSC 8 makes them clickable in a terminal that supports the hyperlinks.

The colors of the flow:

| Status | Color | Glyph |
|---|---|---|
| `approved`, `completed` | green | ✔ |
| `in_progress` | cyan | spinner |
| `queued` | yellow | ▷ |
| `review_required` | yellow | ◐ |
| `pending`, `blocked` | gray | ○ |
| `skipped` | dim | ⊘ |
| `rejected` | red | ✖ |

The bar of the context turns yellow at 40% and red at 60%. The 40% and 60% marks are the limits of the notes.

The script is `aisdlc/scripts/statusline.sh`. It calls `aisdlc/scripts/statusline.py`. The setting lives in `.claude/settings.json`.

## The return

When the gate is red, the task returns to the phase that produced the artifact. The mechanism is machine checked.

| Step | Action |
|---|---|
| 1 | The phase records the attempt: `python aisdlc/scripts/advance-state.py <TASK-ID> <PHASE> review_required --actor <name> --notes "the gate rejected the artifact"`. The counter of the phase grows. |
| 2 | The gate of the next phase names the phase to return to and the number of the attempt. |
| 3 | The hook `skill-gate.sh` blocks the start of the next phase and prints the same reason. |
| 4 | After three attempts the script refuses the record and the gate says that the user must decide. |

The user resets the counter with `advance-state.py <TASK-ID> <PHASE> in_progress --actor <name>` after the decision.

The task moves back when the gate of the current phase is red. The rule of the transition allows a move to an earlier phase of the routing when the current phase holds the status `review_required`. The red phase gives the work back to the phase that must change.

## The gate of the open findings

The section `## Findings` of `07-review.md` starts with the line `open-findings: <count>`. The count holds the findings that block the approval.

The script `advance-state.py` refuses the status `approved` of the phase `verify` while the count is above zero. The phase moves to `review_required` and the task returns to the phase `implement`. The step reads `07-review.md` and repairs the findings.

The file `GATES.md` holds the full matrix of the gates.

## The development mode

The enforcement of the plugin is protected. The user develops the framework itself with the file `.claude/aisdlc-dev-mode`. The hook reads the file. The file sits in no protected list today. The agent must not create it.

The mode unlocks the paths of the plugin only. The paths of the project stay locked in every mode.

Every component of the plugin stays locked in every mode. The user opens the mode to develop the framework itself.

## The protected paths

Four hooks run on the events of the agent. The harness calls them. The agent cannot skip them.

| Hook | Event | What it blocks |
|---|---|---|
| `hooks/skill-gate.py` | `PreToolUse` on `Skill` | The start of a phase when the gate fails. The hook fires for the model only. Every phase skill checks the gate itself. |
| `hooks/protect-paths.py` | `PreToolUse` on `Edit`, `Write`, `Bash`, `PowerShell` | The edit of a protected path, the write of a protected path through the shell, and the approval of an artifact by the agent. |
| `hooks/post-edit.py` | `PostToolUse` on `Edit`, `Write` | Nothing. It reports the quick checks. |
| `hooks/task-status.py` | `Stop` | Nothing. It prints the task of the session. |

The harness calls the entry points with `python`. The shell wrappers `phase-gate.sh`, `skill-gate.sh`, and `post-edit.sh` serve the manual use.

The policy names these protected paths:

- The components of the plugin: `aisdlc/skills/`, `aisdlc/agents/`, `aisdlc/hooks/`, `aisdlc/scripts/`, `aisdlc/profiles/`, `aisdlc/schemas/`, `aisdlc/templates/`.
- The state of a task: `aisdlc/docs/tasks/*/state.json` and `aisdlc/docs/tasks/*/traceability.md`.
- The settings of the project, the CI, the QA plan, and the engineering principles.

The list lives in the file `.claude/aisdlc-policy.json` of the project. The user edits that file. The plugin holds the default list.

The script `protect-paths.py` holds two lists. The constant `DEFAULT_PROJECT_PATHS` holds the default of the project. The constant `PLUGIN_PROTECTED` holds the paths of the plugin. The script reads the policy of the project first. The policy replaces the default list when the file exists.

The constant `PLUGIN_PROTECTED` covers every component of the plugin: the skills, the agents, the hooks, the scripts, the profiles, the schemas, and the templates. The case `TC-05` of `test-phase-gate.py` checks that the guard blocks the skills. That case passes now.

The guard blocks two kinds of write. It rejects a write to a protected path. It rejects a write whose content carries an approval. The second rule matches any line that starts with `status:` and holds `approved`. It also matches any line that starts with `approved_by:` and holds a value other than `null`. The rule applies to every file. It does not check the file name.

The path of the file is resolved against the root of the project. A relative path names the same file as an absolute path, and the guard sees both.

The phase that owns an artifact may write that artifact. The guard reads the owner from `ARTIFACTS` and the current phase from the state of the task. The implementer may not write the QA plan.

The shell check looks at the target of the write. It catches `>`, `>>`, `tee`, `sed -i`, `cp`, `mv`, `rm`, `install`, `dd`, `truncate`, `patch`, `Add-Content`, `Set-Content`, `Out-File`, `open(`, `write_text(`, `writeFile(`, and `Path(`. A command that reads a protected file and writes another file stays allowed.

- The user authorizes a change of a protected path in the chat.
- The agent writes the file with a shell command after the authorization.
- The user reviews the diff of a protected path before the merge.

The agent never writes an approval into an artifact. Only the user approves. The hook blocks the content.

## Git rules

- Read-only git is always allowed.
- The plugin creates no worktree. The work happens in the root working directory on the branch of the task.
- The skill `task` asks where the work happens. The user stays on the branch of the root working directory or names a new branch. The agent checks the new branch out in the root working directory.
- The command `task.py branch <TASK-ID> --branch <NAME>` creates the branch from the head commit and checks it out in the root. The command records the branch and the base commit in the state file.
- The implementer agent works in the root working directory. It brings the branch of the task up to date before the step: `task.py prepare <TASK-ID>`. The command merges the trunk into the branch of the task. The conflict stays there, so the agent resolves it where it works.
- The implementer agent commits on the branch of the task. The agent names the commit in its reply.
- The command `task.py sync <TASK-ID>` merges the trunk into the branch of the task. It runs before the review.
- The gate of the phase `verify` blocks a branch that lags behind the trunk. The review never reads such a branch.
- The cleanup compares the branch of the task against the base commit. The diff holds the work of the task only.
- The agent resolves a conflict inside the step. It records the file, the two sides, and the choice. It never discards a side to make the merge succeed.
- A conflict that changes the meaning of the requirement stops the step. The user decides.
- The agent never merges a branch and never pushes to a protected branch.
- The user merges the branch of the task into the trunk. The user reads the diff. The agent does not write the commit message for the user.
