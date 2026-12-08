# AISDLC Framework

A reusable engineering workflow for coding agents. The framework defines the phases, the artifact contract, the agent permissions, and the machine checks that decide whether the work may move on.

> **No agent decides on its own that the work is good enough to move on.** The transition belongs to a deterministic script, an agent reviewer, or the user.

[![release](https://img.shields.io/github/tag/maltsev-dev/aisdlc?sort=semver&label=release&style=flat-square)](https://github.com/maltsev-dev/aisdlc/tags) [![CI](https://img.shields.io/github/actions/workflow/status/maltsev-dev/aisdlc/ci.yml?label=CI&style=flat-square)](https://github.com/maltsev-dev/aisdlc/actions/workflows/ci.yml) [![license](https://img.shields.io/github/license/maltsev-dev/aisdlc?style=flat-square)](https://github.com/maltsev-dev/aisdlc/blob/main/LICENSE) [![Claude Code](https://img.shields.io/badge/Claude_Code-D4A27F?style=flat-square&logo=claude&logoColor=white)](https://claude.com/claude-code) [![python](https://img.shields.io/badge/python-3.12%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/) [![phases](https://img.shields.io/badge/8_phases-0F172A?style=flat-square)](aisdlc/docs/architecture/system-overview.md)

## The quick start

The plugin needs no dependency beyond the standard library of Python. It runs on Python 3.12.

```bash
/plugin install aisdlc --marketplace maltsev-dev/aisdlc
```

The first task of a session:

```bash
python aisdlc/scripts/task.py new "<the request>"
/aisdlc:route TASK-001
```

## The flow

```mermaid
%%{init: {"theme":"base","themeVariables":{"background":"#f6f8fa","fontFamily":"Inter, Segoe UI, Helvetica, Arial, sans-serif","fontSize":"14px","edgeLabelBackground":"#f6f8fa","primaryTextColor":"#0f172a"}}}%%
flowchart LR
  subgraph Col1[" "]
    direction TB
    U(["User request"]) -->|"a new task"| R("0 Route<br/>the type and the size")
    R -->|"HITL: confirm"| E("1 Enrich<br/>00-enrich.md · REQ")
    E -->|"HITL: confirm"| S("2 Research<br/>02-research.md · the facts")
    S -->|"script: every link"| D("3 Design<br/>03-design.md")
  end
  subgraph Col2[" "]
    direction TB
    Q("4 QA plan<br/>04-qa-plan.md · TC") -->|"script: the traceability"| P("5 Plan<br/>06-plan.md · AC and the steps")
    P -->|"script: the phase graph"| I("6 Implement<br/>one step in a worktree")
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

The phase `/aisdlc:route` prepares the target project. The user runs no setup command before it. The phase runs `python aisdlc/scripts/task.py prepare-project`. The command creates `docs/tasks/` and `docs/architecture/domain-map.md` when they miss. It never overwrites a file of the target project. The user confirms the class of each path of the map. The plugin ships a generic template of the map.

The command `init` stays optional. It prepares the project and writes the launcher of the status line. The status line is a project setting. Copy the block of the section "The status line" into the settings of the target repository and point it at the `scripts/statusline.sh` of the plugin.

### The first task

The reader creates a task with the script `python aisdlc/scripts/task.py new "<the request>"`. The router proposes the type and the size of the task. The user confirms the decision. Then the phase `/aisdlc:route TASK-001` runs.

### The phase commands

The commands run in the order of the phases.

| Command | What it does |
|---|---|
| `/aisdlc:route` | The router proposes the type and the size of the task. The user confirms. |
| `/aisdlc:enrich` | The skill writes the requirement of the task. The user confirms it. |
| `/aisdlc:research` | The agent answers the questions of the research. The script checks every link. |
| `/aisdlc:design` | The skill writes the design. The user approves it. |
| `/aisdlc:qa-plan` | The agent writes the test scenarios. The traceability matrix holds no hole. |
| `/aisdlc:plan` | The skill writes the outline and the plan. The script checks the phase graph. |
| `/aisdlc:implement` | The skill runs one step of the plan in a worktree. The hooks and the CI check the change. |
| `/aisdlc:verify` | The script cleans the branch. The agents review the change. The CI runs the checks. |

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

| # | Phase | Mechanism | Artifact | Gate | Owner |
|---|---|---|---|---|---|
| 0 | Route | skill `/aisdlc:route` | `state.json` | the user confirms the type and the size | the user |
| 1 | Enrich | skill `/aisdlc:enrich` | `00-enrich.md` | the user confirms | the user |
| 2 | Research | agent `aisdlc:researcher` | `01-questions.md`, `02-research.md` | the script checks the links | the deterministic script |
| 3 | Design | skill `/aisdlc:design`, agent `aisdlc:arch-judge` | `03-design.md` | the user approves | the user |
| 4 | QA plan | skill `/aisdlc:qa-plan`, agent `aisdlc:qa-planner` | `04-qa-plan.md` | the traceability matrix | the deterministic script |
| 5 | Plan | skill `/aisdlc:plan` | `05-outline.md`, `06-plan.md` | the phase graph | the deterministic script |
| 6 | Implement | skill `/aisdlc:implement`, agent `aisdlc:implementer` | `06-implement.md` | the hooks and the CI | the deterministic script |
| 7 | Verify | skill `/aisdlc:verify`, agents `aisdlc:arch-judge`, `aisdlc:code-reviewer` | `07-review.md` | the CI | the agent reviewer |

The deploy and the end-to-end QA run in the pipeline.

A check that could not run never passes. Every validator reports the checks that it skipped, and the gate of a phase blocks when a validator skipped the check of a phase that runs before it.

The status `approved` is the act of the user. The hook of the protected paths asks the user before a command writes that status, and it records the request in the state of the task. The script that closes the phase refuses the status when no request backs it.

The task waits in the phase `route` until the router writes the decision. The gate blocks every other phase while the field `routing` of the state file is absent.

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

Four hooks hold the protection. The harness calls them on every event. The agent cannot skip them.

| Hook | Event | What it blocks |
|---|---|---|
| `hooks/skill-gate.py` | `PreToolUse` on `Skill` | The start of a phase when the gate fails. The hook fires for the model only. Every phase skill checks the gate itself. |
| `hooks/protect-paths.py` | `PreToolUse` on `Edit`, `Write`, `Bash`, `PowerShell` | The edit of a protected path, the write through the shell, and the approval of an artifact by the agent. |
| `hooks/post-edit.py` | `PostToolUse` on `Edit`, `Write` | Nothing. It reports the quick checks. |
| `hooks/task-status.py` | `Stop` | Nothing. It prints the task of the session. |

The harness calls the entry points with `python`. The shell wrappers `phase-gate.sh`, `skill-gate.sh`, and `post-edit.sh` serve the manual use.

The list of the protected paths lives in the project: `.claude/aisdlc-policy.json`. The plugin holds the default list. The user edits that file.

```json
{
  "protected_paths": [
    ".claude/settings.json",
    ".github/workflows/",
    "docs/tasks/*/state.json",
    "docs/tasks/*/04-qa-plan.md"
  ]
}
```

## The return

When the gate is red, the task returns to the phase that produced the artifact. The mechanism is machine checked.

| Step | Action |
|---|---|
| 1 | The phase records the attempt: `python aisdlc/scripts/advance-state.py <TASK-ID> <PHASE> review_required --actor <name> --notes "the gate rejected the artifact"`. The counter of the phase grows. |
| 2 | The gate of the next phase names the phase to return to and the number of the attempt. |
| 3 | The hook `skill-gate.sh` blocks the start of the next phase and prints the same reason. |
| 4 | After three attempts the script refuses the record. The gate says that the user must decide. |

## The known gaps

- The architecture judge has no calibration set. Its accuracy is unmeasured.
- The rule that invalidates the dependent phases after a change of an approved artifact stays open.
- The framework adds no deterministic architecture test. The rules ARCH-001 and ARCH-002 rest on the judge.
- The plugin root holds no instruction file. The plugin loads no context of the repository. The policy reaches the agents through `aisdlc/docs/architecture/engineering-principles.md`.
