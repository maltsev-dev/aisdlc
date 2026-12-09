# Design: the branch of the task, the automatic advance, and the context of the user

**Date:** 2026-12-08
**Status:** draft, waiting for the approval of the user
**Scope:** the plugin of the framework. The task CLI, the worktree module, the cleanup, the phase gate, the state schema, the skills, the tests, the knowledge base.

## Intent

The user starts a task. The framework asks nothing about the branch. The task creates a branch `task/<TASK-ID>` and a worktree `.worktrees/<TASK-ID>`. The user never sees that decision. The session then waits for the user to type the next phase by hand.

The user wants three things.

1. The framework asks where the work happens. The user picks the current branch or names a new one. The agent checks the new branch out. The plugin creates no worktree.
2. The framework moves on by itself. The task runs the route phase, the route phase runs the enrich phase, the enrich phase runs the research phase. The user types no command.
3. The user gives the whole description at the enrich phase. The agent reads the text or the file, and prepares the questions from it.

## Goals

- G1. The user chooses the branch of the task. The choice asks a question and offers the current branch.
- G2. The work happens in the root working directory on the branch of the task. The plugin creates no worktree.
- G3. The task directory holds the documents of the task. The artifacts exist as templates before the phase runs.
- G4. The agent starts the next phase. The user types no command to move the task forward.
- G5. The enrich phase holds the context of the user. The agent reads the context and prepares the questions from it.
- G6. The state, the schema, the validators, the gate, and the tests agree with the new model.

## Non-goals

- The plugin does not rename the branches of the user. The framework only asks and creates.
- The plugin does not merge a branch. The user merges the branch of the task into the trunk.
- The plugin does not push. The plugin never touches the remote.
- The phases do not lose their gates. The automatic advance starts a phase. It never approves one.
- The plugin does not keep a second copy of the task directory. One directory holds the documents.

## Anti-goals

- A worktree that the framework creates next to the root. The user asked for a checkout in the root.
- A phase that starts without the check of the gate. The hook `skill-gate.py` still decides.
- An artifact that counts as written because a template exists. The gate still blocks the phase that follows.
- A state file with a field that the schema forbids. The schema and the script change together.

## Constraints

- The scripts use the standard library only. They run on Windows, macOS, and Linux.
- A public contract changes only with an ADR. The rule ARCH-003 holds. The branch of the task, the location of the documents, the trigger of a phase, and the artifacts of the enrich phase are public contracts.
- The paths of the plugin are protected. The user opens the file `.claude/aisdlc-dev-mode` before the implementation. The file sits in the protected list. The agent never creates it.
- The policy of the project names the protected paths. The user changes the file `.claude/aisdlc-policy.json` after this change. The agent never writes it.
- The scripts never open a network connection. The rule ADR-0004 holds. The agent reads a file of the user with the tool of the harness.
- The messages of the scripts follow STE100. One idea per sentence. The active voice. No semicolon.

## Approaches

### The branch of the task

| Approach | What it gives | What it costs |
|---|---|---|
| A1. The user picks the branch. The agent checks it out in the root. The plugin keeps no worktree. | The work happens where the user looks. The user sees the commits. The branch of the task carries the name that the user chose. | The plugin loses the isolation of the worktree. Two tasks of one repository cannot run at the same time. The cleanup owns the root working directory. |
| A2. The plugin keeps the worktree. The user picks the name of the branch only. | The isolation stays. The parallel work stays. | The user never sees the branch. The root stays clean. The worktree holds the files, not the root. The user asked for the opposite. |
| A3. The plugin keeps the worktree and the agent checks the branch out in the root as well. | The user sees the branch. | Two checkouts of one branch. The git refuses it. The rule breaks. |

The choice is A1. The user picked it in the question of 2026-12-08.

### The trigger of the next phase

| Approach | What it gives | What it costs |
|---|---|---|
| B1. The flag `disable-model-invocation` comes off every phase skill. The skill calls the Skill tool for the next armed phase. | The agent moves the task forward. The user types no command. The gate still decides whether the phase may start. | The skills of the phases enter the context of the model. The model may call a phase out of order. The hook `skill-gate.py` blocks the call. |
| B2. The flag stays. The agent starts the next phase with the command `claude -p "/aisdlc:enrich TASK-001"`. | The skills stay hidden from the model. | The command starts a new session. The context of the user is lost. The gate of the phase reads the state of the task on the disk, so the state survives, but the conversation does not. |
| B3. The flag stays. The phase waits for the user. | Nothing changes. | The user types every command. The request says otherwise. |

The choice is B1. The user picked it in the question of 2026-12-08.

### The location of the documents

| Approach | What it gives | What it costs |
|---|---|---|
| C1. The documents live in `aisdlc/docs/tasks/<TASK-ID>/` of the project root. | The project keeps its own `docs/` for its own documents. The folder of the framework stays in one place. The path matches the layout of the plugin, so the path of the plugin and the path of the project read the same. | The plugin and the project share the name `aisdlc` for two different things. The layout of the plugin folder in the development repository holds the tasks of the repository as well. |
| C2. The documents stay in `docs/tasks/<TASK-ID>/`. | Nothing moves. | The framework writes into the `docs/` of the user. The user asked for a separate directory. |
| C3. The documents live in `.aisdlc/tasks/<TASK-ID>/`. | The folder stays hidden. | The path breaks the convention of the framework. Every rule that names a path changes. |

The choice is C1. The user picked it in the question of 2026-12-08.

### The context of the user

| Approach | What it gives | What it costs |
|---|---|---|
| D1. The file `00-context.md` holds the context. The enrich phase reads it and writes the brief. | The research phase reads the context first. The chain REQ to AC to TC stays. The schema of the state stays. | The enrich phase writes two files. The rule ADR-0001 needs an amendment. |
| D2. The field `context` lives in the state. | One file less. | The root of the schema sets `additionalProperties: false`. The field needs a change of the schema. The context of the user enters the diff and the journal. The context can hold a secret. |
| D3. The section `## Context` lives in the brief. | One file. | The brief holds the input and the result of the interview. The validator of the sections requires the section in every task. |

The choice is D1. The user picked it in the question of 2026-12-08.

## The decisions

### 1. The branch of the task

The state of the task holds two new fields at the root.

| Field | Type | Meaning |
|---|---|---|
| `branch` | string | The branch where the work happens. The name comes from the user. |
| `base_commit` | string | The commit the branch started from. The review and the cleanup compare against it. |

The schema `aisdlc/schemas/state.schema.json` gains both fields. The fields are optional. A state of the version 2 without them stays valid. The version of the state stays 2.

The command `task.py new` gains two flags.

```text
python ${CLAUDE_PLUGIN_ROOT}/scripts/task.py new "<the title>" --branch <NAME>
python ${CLAUDE_PLUGIN_ROOT}/scripts/task.py new "<the title>" --current-branch
```

The flag `--branch <NAME>` creates the branch from the current commit and checks it out in the root. The flag `--current-branch` keeps the branch of the root. The command without a flag keeps the current branch. The command records the name of the branch and the commit of the head in the state.

The command `task.py current-branch` prints the branch of the root. The skill of the task reads it before it asks the question.

The skill of the task asks the question with the tool `AskUserQuestion`. The tool holds two questions.

| Question | Options |
|---|---|
| Where does the work happen? | `Stay on <the branch of the root>`. `Create a new branch`. |
| What is the name of the new branch? | `task/<TASK-ID>`. `feature/<the slug of the title>`. The tool offers `Other` for a name of the user. |

The skill passes the answer to the command. The command never asks a question. The command never guesses a name.

### 2. The root working directory holds the work

The plugin creates no worktree. The command `task.py worktree` goes away. The script `aisdlc/scripts/create-worktree.sh` goes away. The module `aisdlc/scripts/worktree.py` keeps the git helpers and loses the functions that create a worktree of a task.

The commands of the git change their target. The command runs in the root working directory now.

| Command | Before | After |
|---|---|---|
| `task.py prepare <TASK-ID>` | merges the branch of the task and the trunk into the worktree of the agent | merges the trunk into the branch of the task in the root |
| `task.py sync <TASK-ID>` | merges the trunk into the branch of the task in the worktree | merges the trunk into the branch of the task in the root |
| `task.py ff <TASK-ID> <SOURCE>` | moves the branch of the task to the branch of the agent | the command goes away. The agent commits on the branch of the task. |
| `task.py git <TASK-ID>` | reads the state of the worktree | reads the state of the branch of the task in the root |
| `task.py cleanup <TASK-ID>` | cleans the branch and the worktree | cleans the branch and the root working directory |

The agent `aisdlc:implementer` loses the line `isolation: worktree`. The agent works in the root working directory on the branch of the task. The agent commits on the branch of the task. The command `task.py ff` goes away with it.

The rule "the cleanup never touches the root working directory" goes away with it. The root working directory holds the branch of the task now. The cleanup owns the root working directory the way it owned the worktree of the task before.

The comparison of the cleanup changes. The cleanup compares the branch of the task against the trunk today. The cleanup compares the branch of the task against `base_commit` now. The base of the comparison is the commit the branch started from. The diff holds the work of the task only. The trunk moves and the diff of the task stays the same.

The gate of the phase `verify` keeps the check that the branch of the task holds the trunk. The command `task.py sync` brings the trunk into the branch. The check names the branch of the task from the state.

### 3. The location of the documents

The constant `TASKS_DIR` in `aisdlc/scripts/aisdlc.py` moves.

```text
before: <project root>/docs/tasks
after:  <project root>/aisdlc/docs/tasks
```

The function `find_project_root` looks for the folder `aisdlc/docs/tasks` beside the folder `.git`. The function `ensure_project_layout` creates `aisdlc/docs/tasks/`. The hook `protect-paths.py` reads the same folder when it finds the task of a path. The scripts that name the path in a message use the same name.

The policy of the project names the protected paths of the tasks. The file `.claude/aisdlc-policy.json` of this repository needs the new names. The user changes the file. The agent never writes it.

```json
{
  "protected_paths": [
    ".claude/settings.json",
    ".claude/aisdlc-policy.json",
    ".github/workflows/",
    "aisdlc/docs/tasks/*/04-qa-plan.md",
    "aisdlc/docs/tasks/*/state.json",
    "aisdlc/docs/tasks/*/traceability.md"
  ]
}
```

The ignore list of this repository loses the line `docs/tasks/` and gains the line `aisdlc/docs/tasks/`. The three tasks of this repository move from `docs/tasks/` to `aisdlc/docs/tasks/`.

### 4. The documents of the task exist from the start

The command `task.py new` writes the directory of the task, the state file, and a template of every artifact of the framework. The template holds the front matter of the phase and the sections that the validator requires. The template holds the marker `<!-- aisdlc:template -->` under the front matter.

The plugin holds the templates in the folder `aisdlc/templates/`. One file per artifact. The files carry the same names as the artifacts.

The marker tells the gate that the artifact holds no result yet. The gate of a phase reads the marker of the artifacts of the phases that ran before. A phase that holds a template blocks the phase that follows. The gate reads the marker through the helper `aisdlc.is_template(path)`.

The route phase removes the templates of the phases that the routing skips. The script `route-task.py --write` knows the phase list. The script removes the files that the template created and that no phase owns.

The validator of the artifacts reads a template as a draft. The header holds the status `draft` and the approver `null`. The sections of the template are the sections that the validator requires. The validator passes the template.

### 5. The agent starts the next phase

The flag `disable-model-invocation: true` comes off every phase skill. The flag stays on the skill `task`. The user opens that skill by hand. The model never opens the picker of the tasks by itself.

The skill of the task ends with the call of the phase `route`. The skill of the route phase ends with the call of the phase `enrich`. The skill of the enrich phase ends with the call of the phase `research`. The phases after the research keep the trigger of the user. The phase `design` waits for the user. The rule "the user approves the design 100%" holds.

The call of the next phase uses the tool `Skill`. The name of the skill holds the prefix `aisdlc:`. The argument holds the task id and the request of the phase.

```text
Skill(skill="aisdlc:route", args="TASK-001 <the request>")
```

The hook `skill-gate.py` reads the call. The hook checks the gate of the phase. The hook marks the phase as running when the gate passes. The hook blocks the call when the gate fails. The agent never approves a phase. The rule of the framework holds: "No agent decides on its own that the work is good enough to move on."

The line `Next:` of the reply keeps its meaning. The line names the phase that the agent starts next. The user reads the line and knows what runs.

The rule ADR-0011 changes. The armed phase waits for its trigger. The trigger is the call of the agent now. The user may still call the phase by hand. The hook marks the phase as running in both cases.

### 6. The enrich phase holds the context of the user

The artifacts of the phase `enrich` hold two files.

| File | Meaning |
|---|---|
| `00-context.md` | The context of the user. The text that the user pasted, or the text of the file that the user named. The path of the file sits in the section `## Source`. |
| `00-enrich.md` | The brief. The sections of the contract. |

The validator of the artifacts gains the sections of the context.

```text
00-context.md: ["## Context", "## Source"]
```

The state of the task names both files. The phase `research` reads the context before the brief.

The skill of the enrich phase asks the user for the context before the first question. The question offers two choices.

| Choice | The action of the agent |
|---|---|
| The user pastes the description | The agent reads the text of the chat. |
| The user names a file | The agent reads the file with the tool of the harness. The agent reads a link with the tool of the web, when the link points to a page. |

The agent writes the context into `00-context.md`. The section `## Context` holds the text. The section `## Source` holds the path of the file, or the word `chat`.

The agent prepares the questions from the context. The agent asks all the questions in one message. The agent gives a recommended answer with every question. The rule "ask one question at a time" of the current skill goes away. The user answers in one message.

The agent does not ask about the code. The agent reads the code. The rule of the current skill holds.

### 7. The state and the schema

The schema `aisdlc/schemas/state.schema.json` gains two optional fields at the root.

```json
"branch": { "type": "string" },
"base_commit": { "type": "string" }
```

The schema gains the property `00-context.md` in the contract of the artifacts. The constant `ARTIFACTS` in `aisdlc/scripts/aisdlc.py` gains the file `00-context.md` in the list of the phase `enrich`. The file comes first. The main artifact of the phase stays `00-enrich.md`.

The function `artifact_of` prefers the artifact that the state names. The state names `00-enrich.md`. The hash of the approval covers the brief.

The state of the phase `research` names the files that it reads. The list gains `00-context.md`.

The version of the state stays 2. The fields are optional. The migration of the version 1 touches nothing.

### 8. The rules of the roles

The file `aisdlc/docs/architecture/principles/operator.md` holds the rules of the phase `route`, the phase `enrich`, and the phase `implement`. The file comes from `aisdlc/docs/architecture/engineering-principles.md`. The change of the principles changes the file of the role. The splitter writes the file.

The rule of the branch changes there. The rule of the trigger changes there. The rule of the context changes there.

## The contract of the CLI

The commands of the task change.

| Command | Change |
|---|---|
| `new "<title>" [--branch <NAME>] [--current-branch]` | The flags select the branch. The command creates the directory, the state, and the templates. The command records the branch and the base commit. |
| `current-branch` | The command is new. It prints the branch of the root. |
| `worktree <TASK-ID>` | The command goes away. |
| `prepare <TASK-ID>` | The command merges the trunk into the branch of the task in the root. |
| `sync <TASK-ID>` | The command merges the trunk into the branch of the task in the root. |
| `ff <TASK-ID> <SOURCE>` | The command goes away. |
| `git <TASK-ID>` | The command reads the branch of the task in the root. |
| `cleanup <TASK-ID>` | The command cleans the branch of the task and the root working directory. The base of the comparison is `base_commit`. |

The script `aisdlc/scripts/create-worktree.sh` goes away. The file `aisdlc/scripts/worktree.py` keeps the module name. It keeps the helpers of the git. It loses the functions that create a worktree of a task. It gains the function that creates a branch and checks it out.

## The contract of the skills

| Skill | Change |
|---|---|
| `task` | The skill asks the question of the branch. The skill passes the answer to the command. The skill calls the phase `route` at the end. The flag `disable-model-invocation` stays. |
| `route` | The skill calls the phase `enrich` at the end. |
| `enrich` | The skill asks for the context. The skill writes `00-context.md`. The skill asks all the questions in one message. The skill calls the phase `research` at the end. |
| `research` | The skill reads `00-context.md` before `00-enrich.md`. |
| `implement` | The skill loses the worktree of the agent. The agent commits on the branch of the task. The command `task.py ff` goes away. |
| `verify` | The skill reads the branch of the task in the root. The diff uses `base_commit`. |
| `design`, `qa-plan`, `plan` | The flag `disable-model-invocation` comes off. The trigger stays with the user. |

## The tests

| File | Change |
|---|---|
| `tests/fixture.py` | The fixture builds the task under `aisdlc/docs/tasks/`. The fixture holds the file `00-context.md`. The state holds the fields `branch` and `base_commit`. |
| `tests/test-task-cli.py` | The cases of the branch. The command `new --branch` creates the branch and checks it out. The command `new --current-branch` keeps the branch. The command `current-branch` prints the branch. The command `worktree` is gone. The command `ff` is gone. |
| `tests/test-phase-gate.py` | The case of the template. The gate blocks a phase whose predecessor holds a template. The gate passes when the predecessor wrote the artifact. |
| `tests/test-cleanup.py` | The cases run in the root working directory. The base of the comparison is `base_commit`. The cleanup no longer removes the worktree of a task. |
| `tests/test-approval-bypass.py` | The path of the tasks moves. The case of the worktree goes away. |
| `tests/test-reply.py` | The path of the tasks moves. The case of the line `Next:` stays. |
| `tests/test-traceability.py` | The path of the tasks moves. |
| `tests/validate-plugin.py` | The validator checks the templates. Every artifact has a template. The template holds the sections of the contract. |

## The knowledge base

| File | Change |
|---|---|
| `aisdlc/docs/architecture/architecture-decisions.md` | ADR-0001 gains the context file. ADR-0009 goes away. ADR-0011 changes the trigger. ADR-0012 changes the target of the commands. ADR-0013 changes the scope of the cleanup. Three new records cover the branch, the trigger, and the context. |
| `aisdlc/docs/architecture/architecture-rules.md` | ARCH-004 names the root working directory. ARCH-008 names the base commit. A rule covers the template of an artifact. |
| `aisdlc/docs/architecture/domain-model.md` | The task holds the fields `branch` and `base_commit`. The artifact of the enrich phase holds two files. |
| `aisdlc/docs/architecture/security-model.md` | The trust boundary of the root working directory changes. The cleanup writes in the root now. |
| `aisdlc/docs/architecture/system-overview.md` | The table of the phases changes. The worktree leaves the table. |
| `aisdlc/docs/phase-contract.md` | The handover names the call of the agent. The line `Next:` stays. |
| `aisdlc/README.md` | The commands change. The path of the documents changes. |
| `AGENTS.md` | The commands change. The layout changes. The rule of the git changes. |
| `README.md` | The layout of the plugin changes. |

## The known gaps

- Two tasks of one repository cannot run at the same time. The root working directory holds one branch. The user needs a second clone for the second task.
- The plugin asks for the branch of the task. The user names it. The plugin never checks that the name fits the convention of the repository.
- The base of the review is the commit the branch started from. A commit of another task that lands on the trunk after that commit stays out of the diff. The review reads the work of the task.
- The user types no command to move the task forward. The gate still blocks every phase that the state forbids. The user sees the block in the chat.
- The skill of the phase calls the tool `Skill`. The harness asks the user for the permission of the call, unless the project allows the skill. The file `.claude/settings.json` of the project may allow the skills of the plugin.
- The templates of the artifacts hold the sections of the contract. The contract changes. The templates change with it. The script `tests/validate-plugin.py` checks that they match.
