# AISDLC Framework

A reusable engineering workflow for coding agents. The framework defines the phases, the artifact contract, the agent permissions, and the machine checks that decide whether the work may move on.

> **No agent decides on its own that the work is good enough to move on.** The transition belongs to a deterministic script, an agent reviewer, or the user.

[![release](https://img.shields.io/github/tag/maltsev-dev/aisdlc?sort=semver&label=release&style=flat-square)](https://github.com/maltsev-dev/aisdlc/tags) [![CI](https://img.shields.io/github/actions/workflow/status/maltsev-dev/aisdlc/ci.yml?label=CI&style=flat-square)](https://github.com/maltsev-dev/aisdlc/actions/workflows/ci.yml) [![license](https://img.shields.io/github/license/maltsev-dev/aisdlc?style=flat-square)](https://github.com/maltsev-dev/aisdlc/blob/main/LICENSE) [![Claude Code](https://img.shields.io/badge/Claude_Code-D4A27F?style=flat-square&logo=claude&logoColor=white)](https://claude.com/claude-code) [![python](https://img.shields.io/badge/python-3.12%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)

## The quick start

The plugin needs no dependency beyond the standard library of Python. It runs on Python 3.12.

```bash
/plugin install aisdlc --marketplace maltsev-dev/aisdlc
```

The first task of a session:

```text
/aisdlc:task
```

The skill asks where the work happens. The user stays on the branch of the root working directory or names a new branch. The skill creates the task and starts the phase `route`. The user types no other command.

## The flow

```mermaid
%%{init: {"theme":"base","themeVariables":{"background":"#f6f8fa","fontFamily":"Inter, Segoe UI, Helvetica, Arial, sans-serif","fontSize":"14px","edgeLabelBackground":"#f6f8fa","primaryTextColor":"#0f172a"}}}%%
flowchart LR
  subgraph Col1[" "]
    direction TB
    U(["User request"]) -->|"a new task"| R("0 Route<br/>the type and the size")
    R -->|"HITL: confirm"| E("1 Enrich<br/>00-context.md · 00-enrich.md · REQ")
    E -->|"HITL: confirm"| S("2 Research<br/>02-research.md · the facts")
    S -->|"script: every link"| D("3 Design<br/>03-design.md")
  end
  subgraph Col2[" "]
    direction TB
    Q("4 QA plan<br/>04-qa-plan.md · TC") -->|"script: the traceability"| P("5 Plan<br/>06-plan.md · AC and the steps")
    P -->|"script: the phase graph"| I("6 Implement<br/>one step on the branch of the task")
    I -->|"the hooks and the CI"| V("7 Verify<br/>07-review.md")
    V -->|"an agent reviewer and the CI"| M(["The user merges the branch"])
  end
  Col1 -->|"HITL: approve"| Col2

  classDef start fill:#e0f2fe,stroke:#0ea5e9,stroke-width:2px,color:#0f172a
  classDef phase fill:#ffffff,stroke:#cbd5e1,stroke-width:1.5px,color:#0f172a
  classDef merge fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#0f172a
  class U start
  class R,E,S,D,Q,P,I,V phase
  class M merge

  style Col1 fill:#eef2f7,stroke:#dde3ea,stroke-width:1px,color:#64748b
  style Col2 fill:#eef2f7,stroke:#dde3ea,stroke-width:1px,color:#64748b

  linkStyle 0 stroke:#94a3b8,stroke-width:2px
  linkStyle 1,2 stroke:#f59e0b,stroke-width:3px
  linkStyle 3 stroke:#60a5fa,stroke-width:2px
  linkStyle 4 stroke:#60a5fa,stroke-width:2px
  linkStyle 5 stroke:#60a5fa,stroke-width:2px
  linkStyle 6 stroke:#2dd4bf,stroke-width:2px
  linkStyle 7 stroke:#a78bfa,stroke-width:2px
  linkStyle 8 stroke:#f59e0b,stroke-width:3px
```

The color of a link names the owner of the check: orange is the user (HITL), blue is a deterministic script, teal is the hooks and the CI, violet is an agent reviewer. The user answers in the main window. The other phases run in their own context.

## The journey

### The install

The plugin sits in the marketplace of this repository. The command of the quick start installs it. The scope of the install decides the reach. The scope `user` gives the plugin in every project on the machine. The scope `project` gives it to everyone who works in the repository.

The phase `/aisdlc:route` prepares the target project. The user runs no setup command before it. The phase runs `python aisdlc/scripts/task.py prepare-project`. The command creates `aisdlc/docs/tasks/` when it misses. It never overwrites a file of the target project.

The command `init` stays optional. It prepares the project and writes the launcher of the status line. The status line is a project setting. Copy the block of the section "The status line" into the settings of the target repository and point it at the `scripts/statusline.sh` of the plugin.

### The first task

The reader runs the skill `/aisdlc:task`. The skill asks where the work happens. The user stays on the branch of the root working directory or names a new branch. The agent checks the new branch out in the root working directory. The plugin creates no worktree.

The skill creates the task. The command `python aisdlc/scripts/task.py new "<the request>"` writes the directory of the task, the state file, and a template of every artifact. The id of the task follows the highest id of the project. The skill never asks for the title of the task. The phase `route` asks for the request.

The skill starts the phase `route`. The router proposes the type and the size of the task. The user confirms the decision.

### The documents of a task

The documents of a task live in `aisdlc/docs/tasks/<TASK-ID>/` of the target project. Every task holds its state and its artifacts.

| File | Meaning |
|---|---|
| `state.json` | The state machine. The scripts write it. |
| `00-context.md` | The description of the user. The phase `enrich` writes it. |
| `00-enrich.md` | The brief. The phase `enrich` writes it. |
| `01-questions.md`, `02-research.md` | The questions and the facts of the system. |
| `03-design.md` | The design. |
| `04-qa-plan.md` | The test scenarios. |
| `05-outline.md`, `06-plan.md` | The steps of the work. |
| `06-implement.md` | The log of the implementation. |
| `07-review.md` | The review of the change. |

Every artifact exists as a template from the start. The template holds the marker `<!-- aisdlc:template -->`. The gate blocks the phase that follows when the artifact of the predecessor holds a template.

### The phase commands

The commands run in the order of the phases.

| Command | What it does |
|---|---|
| `/aisdlc:task` | The skill shows the tasks of the session. It creates a task. It asks where the work happens. It starts the phase `route`. |
| `/aisdlc:route` | The router proposes the type and the size of the task. The user confirms. The skill starts the first phase of the routing. |
| `/aisdlc:enrich` | The skill writes the context and the brief of the task. The user confirms it. The skill starts the phase `research`. |
| `/aisdlc:research` | The agent answers the questions of the research. The script checks every link. |
| `/aisdlc:design` | The skill writes the design. The user approves it. |
| `/aisdlc:qa-plan` | The agent writes the test scenarios. The traceability matrix holds no hole. |
| `/aisdlc:plan` | The skill writes the outline and the plan. The script checks the phase graph. |
| `/aisdlc:implement` | The skill runs one step of the plan on the branch of the task. The hooks and the CI check the change. |
| `/aisdlc:verify` | The script cleans the branch. The agents review the change. The CI runs the checks. |

The agent starts the phase `route`, the first phase of the routing, and the phase `research`. The other phases wait for the user. The user may call any phase by hand.

### The forks

```mermaid
%%{init: {"theme":"base","themeVariables":{"background":"#f6f8fa","fontFamily":"Inter, Segoe UI, Helvetica, Arial, sans-serif","fontSize":"14px","edgeLabelBackground":"#f6f8fa","primaryTextColor":"#0f172a"}}}%%
flowchart TB
  subgraph Routing[" "]
    direction LR
    R{"The router"} -->|"feature, refactor"| F("The full cycle")
    R -->|"bugfix"| B("No design")
    R -->|"tests"| T("The QA plan only")
    R -->|"docs, chore"| D("No design, no QA plan")
    R -->|"spike"| S("The research only")
  end
  subgraph Return[" "]
    direction LR
    G("A red gate") -->|"the task returns to"| P("The phase that made the artifact")
    P -->|"the phase fixes the artifact"| G
    G -->|"after 3 attempts"| U(["The user decides"])
  end
  Routing ~~~ Return

  classDef pick fill:#ffffff,stroke:#cbd5e1,stroke-width:1.5px,color:#0f172a
  classDef route fill:#ede9fe,stroke:#a78bfa,stroke-width:2px,color:#0f172a
  classDef fail fill:#fee2e2,stroke:#ef4444,stroke-width:2px,color:#0f172a
  classDef fix fill:#e0f2fe,stroke:#0ea5e9,stroke-width:2px,color:#0f172a
  classDef user fill:#fef3c7,stroke:#f59e0b,stroke-width:2px,color:#0f172a
  class F,B,T,D,S pick
  class R route
  class G fail
  class P fix
  class U user

  style Routing fill:#eef2f7,stroke:#dde3ea,stroke-width:1px,color:#64748b
  style Return fill:#eef2f7,stroke:#dde3ea,stroke-width:1px,color:#64748b

  linkStyle 0,1,2,3,4 stroke:#a78bfa,stroke-width:2px
  linkStyle 5 stroke:#ef4444,stroke-width:2px
  linkStyle 6 stroke:#0ea5e9,stroke-width:2px
  linkStyle 7 stroke:#f59e0b,stroke-width:2px
```

The router is violet. The red gate returns the task to the blue phase. The orange path ends at the user.

## The phases

| # | Phase | Mechanism | Artifact |
|---|---|---|---|
| 0 | Route | skill `/aisdlc:route` | `state.json` |
| 1 | Enrich | skill `/aisdlc:enrich` | `00-context.md`, `00-enrich.md` |
| 2 | Research | agent `aisdlc:researcher` | `01-questions.md`, `02-research.md` |
| 3 | Design | skill `/aisdlc:design`, agent `aisdlc:arch-judge` | `03-design.md` |
| 4 | QA plan | skill `/aisdlc:qa-plan`, agent `aisdlc:qa-planner` | `04-qa-plan.md` |
| 5 | Plan | skill `/aisdlc:plan` | `05-outline.md`, `06-plan.md` |
| 6 | Implement | skill `/aisdlc:implement`, agent `aisdlc:implementer` | `06-implement.md` |
| 7 | Verify | skill `/aisdlc:verify`, agents `aisdlc:arch-judge`, `aisdlc:code-reviewer` | `07-review.md` |

The deploy and the end-to-end QA run in the pipeline.

The file `GATES.md` holds the full matrix of the gates. It names the gate of every transition, the validators, the hooks, the approval, and the limits.

## The router

The phase `/aisdlc:route` decides which phases the task needs. The profiles live in `aisdlc/profiles/`.

| Type | Phases | Note |
|---|---|---|
| feature | the full cycle | The design and the QA plan are required. |
| bugfix | without the design | The research runs blind. The QA plan holds the regression scenarios. |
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

## The tasks and the sessions

A session works on one task. The binding lives in the file `.claude/aisdlc/sessions/<session-id>.json`. Every session reads its own binding. Two sessions on two tasks show two different status lines.

## The branch of the task

The work happens in the root working directory on the branch of the task. The plugin creates no worktree. The user chooses the name of the branch.

| Command | What it does |
|---|---|
| `task.py current-branch` | Prints the branch of the root working directory. |
| `task.py branch <TASK-ID> --branch <NAME>` | Creates the branch, checks it out in the root, and records the branch and the base commit. |
| `task.py branch <TASK-ID> --current-branch` | Keeps the branch of the root working directory. |
| `task.py prepare <TASK-ID>` | Merges the trunk into the branch of the task before a step. |
| `task.py sync <TASK-ID>` | Merges the trunk into the branch of the task before the review. |
| `task.py git <TASK-ID>` | Prints the state of the branch of the task. |
| `task.py cleanup <TASK-ID>` | Removes the junk of the branch of the task. |

The state file holds the fields `branch` and `base_commit`. The cleanup and the review compare the branch of the task against the base commit. The user merges the branch of the task into the trunk. The agent never merges and never pushes.

## The status line

The terminal shows the flow of the phases of the active task and the state of the session.

```text
☕︎   TASK-001 feature/medium │ now: plan awaiting you │ next: /aisdlc:implement TASK-001 S1
⌘   ✔ enrich   ✔ research   ✔ design   ✔ qa-plan   ⠹ plan   ○ implement   ○ verify
☁   model MiniMax-M3.1-Flash │ ctx ████░░░░░░░░░░░░░░░░ 24% │ effort high │ ▼ 12.3k ▲ 1.2k ◕ 30.5k │ repo owner/name
```

The task id is a clickable link to the file `state.json` of the task. Every block stays on one row. The variable `AISDLC_WIDTH=76` wraps the long blocks.

## The response contract

Every reply to the user holds three lines. Nothing else.

    <the result in one or two sentences>
    Phase: <phase> — <the status from state.json>
    Next: /<skill> <arguments>

The artifacts hold the full text. The contract applies to the reply only.

## The protection

The hooks hold the protection. The harness calls them on every event. The agent cannot skip them. The file `GATES.md` holds the table of the hooks and what each one blocks.

The harness calls the entry points with `python`. The shell wrappers `phase-gate.sh`, `skill-gate.sh`, and `post-edit.sh` serve the manual use.

The list of the protected paths lives in the project: `.claude/aisdlc-policy.json`. The plugin holds the default list. The user edits that file.

```json
{
  "protected_paths": [
    ".claude/settings.json",
    ".github/workflows/",
    "aisdlc/docs/tasks/*/state.json",
    "aisdlc/docs/tasks/*/04-qa-plan.md"
  ]
}
```

## The return

When the gate is red, the task returns to the phase that produced the artifact. The mechanism is machine checked. The file `GATES.md` holds the steps of the return and the limit of the attempts.

## The known gaps

- The architecture judge has no calibration set. Its accuracy is unmeasured.
- The rule that invalidates the dependent phases after a change of an approved artifact stays open.
- The framework adds no deterministic architecture test. The rules ARCH-001 and ARCH-002 rest on the judge.
- The plugin root holds no instruction file. The plugin loads no context of the repository. The policy reaches the agents through `aisdlc/docs/architecture/engineering-principles.md`.
- Two tasks of one repository cannot run at the same time. The root working directory holds one branch.
