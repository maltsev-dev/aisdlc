# AISDLC Framework

A reusable engineering workflow for coding agents. The framework defines the phases, the artifact contract, the agent permissions, and the machine checks that decide whether the work may move on.

## The journey

### The install

The plugin sits in the marketplace of this repository. In a Claude Code session:

```text
/plugin install aisdlc --marketplace maltsev-dev/aisdlc
```

In the shell:

```bash
claude plugin marketplace add maltsev-dev/aisdlc
claude plugin install aisdlc@aisdlc-marketplace
```

The scope of the install decides the reach. The scope `user` gives the plugin in every project on the machine. The scope `project` gives it to everyone who works in the repository.

The phase `/aisdlc:route` prepares the target project. The user runs no setup command before it. The phase runs `python aisdlc/scripts/task.py prepare-project`. The command creates `docs/tasks/` and `docs/architecture/domain-map.md` when they miss. It never overwrites a file of the target project. The user confirms the class of each path of the map. The plugin ships a generic template of the map.

The command `init` stays optional. It prepares the project and writes the launcher of the status line. The status line is a project setting. Copy the block of the section "The status line" into the settings of the target repository and point it at the `scripts/statusline.sh` of the plugin.

### The first task

The reader creates a task with the script:

```bash
python aisdlc/scripts/task.py new "<the request>"
```

The router proposes the type and the size of the task. The user confirms the decision.

```text
/aisdlc:route TASK-001
```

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

### The flow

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

## The idea

**No agent decides on its own that the work is good enough to move on.** The transition belongs to a deterministic script, an agent reviewer, or the user.

## The three levels

```text
AISDLC FRAMEWORK
│
├── aisdlc/                  the plugin package
│   ├── 1. ENGINEERING POLICY
│   │   ├── docs/architecture/engineering-principles.md
│   │   └── docs/architecture/architecture-rules.md
│   │
│   ├── 2. WORKFLOW ENGINE
│   │   ├── skills/          the phase procedures
│   │   ├── agents/          the specialised executors
│   │   ├── scripts/         the state machine, the validators, the router
│   │   └── profiles/        the task types of the router
│   │
│   └── 3. QUALITY AND CONTROL
│       ├── hooks/           the checks on the events of the agent
│       ├── schemas/         the contract of the state
│       └── .claude-plugin/  the manifest
│
├── docs/tasks/              the state and the artifacts of a task
├── docs/source/             the material the framework grew from
├── tests/                   the checks of the framework
└── .github/workflows/       the last technical instance
```

The repository holds no task. The tasks of a project live in `docs/tasks/` of that project. The tests build their fixture in a temporary directory.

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

| Command | What it does |
|---|---|
| `python aisdlc/scripts/task.py list` | the tasks, their status, their phase, and their sessions |
| `python aisdlc/scripts/task.py current` | the task of this session |
| `python aisdlc/scripts/task.py use TASK-001` | bind this session to the task |
| `python aisdlc/scripts/task.py new "<the request>"` | create the task |
| `python aisdlc/scripts/task.py open TASK-001` | start a session on the task |
| `/aisdlc:task` | the same from the chat. The skill shows the list and asks |

The script `advance-state.py` takes the lock of the task. The agent `implementer` works in a worktree of the task. The sessions of the parallel work never write the same state file.

## The status line

The terminal shows the flow of the phases of the active task and the state of the session.

```text
☕︎   TASK-001 feature/medium │ now: plan awaiting you │ next: /aisdlc:implement TASK-001 S1
⌘   ✔ enrich   ✔ research   ✔ design   ✔ qa-plan   ⠹ plan   ○ implement   ○ verify
☁   model MiniMax-M3.1-Flash │ ctx ████░░░░░░░░░░░░░░░░ 24% │ effort high │ ▼ 12.3k ▲ 1.2k ◕ 30.5k │ repo owner/name
```

The task id is a clickable link to the file `state.json` of the task. Every block stays on one row. The variable `AISDLC_WIDTH=76` wraps the long blocks.

The green phases are done. The cyan phase runs. The gray phases wait. The script is `aisdlc/scripts/statusline.sh`.

The settings key:

```json
"statusLine": {
  "type": "command",
  "command": "bash \"$CLAUDE_PROJECT_DIR/.claude/aisdlc/statusline.sh\"",
  "padding": 0,
  "refreshInterval": 1
}
```

The command `python aisdlc/scripts/task.py init` writes the launcher into the project. The launcher finds the plugin on the machine at every start.

The file `.claude/aisdlc/sessions/<session-id>.json` names the task of the first row. The binding belongs to the session. The variable `AISDLC_TASK` overrides it.

## The response contract

Every reply to the user holds three lines. Nothing else.

    <the result in one or two sentences>
    Phase: <phase> — <the status from state.json>
    Next: /<skill> <arguments>

The artifacts hold the full text. The contract applies to the reply only.

The script `python aisdlc/scripts/reply.py TASK-001` prints the last two lines. The agent pastes the output. The status `queued` means that the phase is armed. The phase waits for its trigger.

## The plugin

The framework ships as a plugin. The plugin namespaces its components, so the commands never collide with the personal skills of a user.

```text
repository/
├── aisdlc/.claude-plugin/plugin.json   the manifest, the name is aisdlc
├── aisdlc/skills/                      aisdlc:task, aisdlc:route, aisdlc:enrich, aisdlc:research, aisdlc:design, aisdlc:qa-plan, aisdlc:plan, aisdlc:implement, aisdlc:verify
├── aisdlc/agents/                      aisdlc:researcher, aisdlc:architect, aisdlc:arch-judge, aisdlc:qa-planner, aisdlc:planner, aisdlc:implementer, aisdlc:code-reviewer
├── aisdlc/hooks/hooks.json             the gate, the quick checks, the report
├── aisdlc/scripts/                     the state machine, the validators, the router, the tasks, the sessions, the status line
├── aisdlc/profiles/                    the task types of the router
├── aisdlc/schemas/state.schema.json    the contract of the state
├── aisdlc/docs/architecture/           the policy and the knowledge base
└── .claude/                      the settings of the project
```

| Command | Effect |
|---|---|
| `claude --plugin-dir aisdlc` | Loads the framework from this folder. Use it in this repository. |
| `claude plugin validate aisdlc` | Checks the manifest and the components. |
| `/aisdlc:plan TASK-001` | Runs the phase of the framework. |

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

## The development mode

The enforcement of the plugin is protected from the agent. The user develops the framework itself with the file `.claude/aisdlc-dev-mode`. The hook reads the file. The agent cannot create it, because the file sits in the protected paths.

The skills, the agents, the hooks, the scripts, the profiles, and the schemas stay locked for the agent. The user opens the development mode to change them.

## The commands

```bash
python tests/validate-plugin.py
python tests/split-principles.py
python tests/test-router.py
python tests/test-phase-gate.py
python tests/test-task-cli.py
python tests/test-reply.py
python tests/test-traceability.py
python tests/test-cleanup.py
python aisdlc/scripts/task.py init
python aisdlc/scripts/route-task.py --text "<the request>" --task TASK-001 --write
python aisdlc/scripts/validate-state.py
python aisdlc/scripts/validate-artifacts.py
python aisdlc/scripts/validate-traceability.py
python aisdlc/scripts/validate-phase-graph.py
python aisdlc/scripts/advance-state.py TASK-001 research completed --actor name --arm-next
python aisdlc/scripts/reply.py TASK-001
python aisdlc/scripts/task.py list
python aisdlc/scripts/task.py current
python aisdlc/scripts/task.py use TASK-001
python aisdlc/scripts/task.py cleanup TASK-001
bash aisdlc/hooks/phase-gate.sh check TASK-001 research
bash aisdlc/hooks/phase-gate.sh report
```

The command `init` stays optional. It prepares the project of the user and writes the launcher of the status line. The phase `route` prepares the project for a user who never runs it.

## The source material

- `docs/source/agentic-development-notes.md` holds the process design and the evidence.
- `docs/source/coding-standards.md` holds the engineering principles for a production coding agent.

## The known gaps

- The architecture judge has no calibration set. Its accuracy is unmeasured.
- The rule that invalidates the dependent phases after a change of an approved artifact stays open.
- The framework adds no deterministic architecture test. The rules ARCH-001 and ARCH-002 rest on the judge.
- The plugin root holds no instruction file. The plugin loads no context of the repository. The policy reaches the agents through `aisdlc/docs/architecture/engineering-principles.md`.
