# Architecture and workflow

This file is the entry point into the repository. It names every document, it describes the lifecycle of a task, and it names the owner of every gate.

The README of the repository holds the short description of the framework. The plugin README holds the commands of the plugin. This file holds the map.

## 1. The map of the documentation

| Document | Path | What it answers | Who reads it |
|---|---|---|---|
| The README | `README.md` | What the framework does and how to start it | A new user |
| The plugin guide | `aisdlc/README.md` | How to install the plugin and how to run its commands | A user of the plugin |
| This file | `docs/ARCHITECTURE.md` | How the framework is built and how a task moves | A contributor and an agent |
| The repository guide | `AGENTS.md` | The files of this repository and the rules of its agents | An agent of this repository |
| The gates | `aisdlc/docs/gates.md` | The full matrix of the gates | An architect |
| The phase contract | `aisdlc/docs/phase-contract.md` | The mechanics that every phase shares | An author of a skill |
| The architecture | `aisdlc/docs/architecture/` | The policy and the knowledge base of the framework | Every agent of the plugin |
| The domain model | `aisdlc/docs/architecture/domain-model.md` | The entities of the framework and their states | A reader of the state file |
| The system overview | `aisdlc/docs/architecture/system-overview.md` | The picture of the system | A reader of the framework |
| The decisions | `aisdlc/docs/architecture/architecture-decisions.md` | The records of the decisions (ADR) | A reader of the framework |
| The security model | `aisdlc/docs/architecture/security-model.md` | The trust boundaries and the protections | A reviewer |
| The audits | `docs/audit/` | The defects that the audits found and the gaps that stay open | The owner of the framework |
| The designs | `docs/design/` | The design of every feature of the framework | A reader of the history |
| The source notes | `docs/source/` | The material that the framework grew from | A researcher |

## 2. The lifecycle

### The flow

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

The color of a link names the owner of the check. Orange is the user. Blue is a deterministic script. Teal is the hooks and the CI. Violet is an agent reviewer.

### The phases and their artifacts

| # | Phase | Mechanism | Artifacts |
|---|---|---|---|
| 0 | Route | skill `/aisdlc:route` | the field `routing` of `state.json` |
| 1 | Enrich | skill `/aisdlc:enrich` | `00-context.md`, `00-enrich.md` |
| 2 | Research | agent `aisdlc:researcher` | `01-questions.md`, `02-research.md` |
| 3 | Design | skill `/aisdlc:design`, agent `aisdlc:arch-judge` | `03-design.md` |
| 4 | QA plan | skill `/aisdlc:qa-plan`, agent `aisdlc:qa-planner` | `04-qa-plan.md` |
| 5 | Plan | skill `/aisdlc:plan` | `05-outline.md`, `06-plan.md` |
| 6 | Implement | skill `/aisdlc:implement`, agent `aisdlc:implementer` | `06-implement.md` |
| 7 | Verify | skill `/aisdlc:verify`, agents `aisdlc:arch-judge` and `aisdlc:code-reviewer` | `07-review.md` |

The artifacts live in `aisdlc/docs/tasks/<TASK-ID>/` of the target project. Every artifact exists as a template from the start. The template holds the marker `<!-- aisdlc:template -->`. The agent writes the whole artifact. The validator of the artifacts fails the file of a phase that wrote its artifact while the marker stays inside. The gate blocks the phase that follows when the artifact of the predecessor holds a template.

The phases 8 and 9 (deploy, end-to-end QA) belong to the pipeline of the target project. They do not run in the main window.

### The router

The phase `/aisdlc:route` decides which phases the task needs. The profiles live in `aisdlc/profiles/`.

| Type | Phases | Note |
|---|---|---|
| feature | the design and the QA plan | The design and the QA plan are required. |
| bugfix | without the design | The research runs blind. The first step writes the failing test. |
| refactor | with the design and the QA plan | The design fixes the target structure. |
| tests | with the QA plan | The implementation writes the tests. |
| docs | without the design and the QA plan | The implementation changes the text only. |
| chore | without the design and the QA plan | The implementation changes the configuration. |
| spike | the brief and the research | The artifact holds the comparison of the options. |

| Size | Minimum phases |
|---|---|
| small | enrich, plan, implement, verify |
| medium | enrich, research, plan, implement, verify |
| large | the full cycle |

The phases of the type hold the phases that the type always needs and the phases that the type never runs. The size holds the minimum of the work. The size `trivial` has no row of its own. The router reads it as the size `small`, so that every task holds a brief and a plan.

The router proposes. The user confirms. The script stores the decision in the field `routing` of `state.json` and marks the skipped phases with the status `skipped`. A phase that the routing skips leaves no artifact. A phase reads only the artifacts of the phases that run.

### The identifiers and the traceability chain

The chain links the requirement, the criterion, and the scenario. The validators read the chain.

| Id | Lives in | Meaning |
|---|---|---|
| `REQ-001` | `00-enrich.md` | the requirement of the task |
| `AC-1` | `06-plan.md` | the criterion of a step |
| `TC-01` | `04-qa-plan.md` | the test scenario |
| `S1` | `06-plan.md` | the step of the plan |

The chain runs `REQ` → `AC` → `TC`. The script `validate-traceability.py` fails when a link is missing. When the phase `qa-plan` is skipped, the criteria come from the brief and the ids run `AC-1`, `AC-2`, and so on.

The step format of `06-plan.md`:

```text
### Step S1: <name>

- depends_on: []
- files: []
- check: `<the command that proves the step>`
- covers: AC-1
```

Every step holds a check command and one criterion. The dependency graph holds no cycle.

### The context isolation

Each phase runs in its own context. The artifact carries the state between the phases.

| Phase | Where it runs |
|---|---|
| `enrich`, `design`, `plan` | the main window. The user answers there. |
| `research` | a fresh context. The agent receives the questions, not the goal. |
| `qa-plan` | a clean context. The agent never reads the implementation. The skill runs in the main window. |
| `implement` | the root working directory on the branch of the task. |
| `verify` | the agents read the diff of the branch. |

Start a new main session at the boundary of the large stages.

## 3. The gates

The full matrix lives in `aisdlc/docs/gates.md`. This file names the owner of every gate.

### The three owners

| Owner | What it checks | Example |
|---|---|---|
| The deterministic script | The structure, the links, the graph, the traceability | `validate-traceability.py` |
| The agent reviewer | The meaning, the architecture, the requirement match | `aisdlc:arch-judge` |
| The user | The intent, the design, the plan, the risk | The approval of a phase |

Run the deterministic gates first. They are cheap and they never get tired.

### The gates between the phases

| Transition | The gate blocks the entry when | Owner |
|---|---|---|
| → `route` | Nothing. The phase prepares the project | The user |
| `route` → `enrich` | The field `routing` misses | The user |
| `enrich` → `research` | The phase `enrich` is not approved. Its artifact misses. A validator skipped its check | The script |
| `research` → `design` | The phase `research` is not completed. Its artifacts miss | The script |
| `design` → `qa-plan` | The phase `design` is not approved. Its artifact misses | The script |
| `qa-plan` → `plan` | The phase `qa-plan` is not completed. The chain `AC → TC` holds a hole | The script |
| `plan` → `implement` | The phase `plan` is not approved. The graph of the steps is broken | The script |
| `implement` → `verify` | The phase `implement` is not completed. Its artifact misses | The script |
| `verify` → the end | The phase `verify` is not approved. The branch lags behind the trunk. The review holds open findings | The script, then the user |

Every transition shares these rules:

| Rule | Effect |
|---|---|
| The order of the routing | The task moves to the next phase of the routing only |
| The artifact of the target | The target must not hold an approved artifact already |
| The artifacts of the earlier phases | Each earlier phase of the routing must hold its artifact |
| The branch of the task | The branch must exist |
| The validators | They read every task of the repository. A broken task blocks every phase |

A check that could not run never passes. The gate of a phase blocks when a validator skipped the check of a phase that runs before it.

### The gate of the approval

The status `approved` is the act of the user. The plugin checks this act with a script.

| Step | What happens | Who |
|---|---|---|
| 1 | The agent runs `advance-state.py <TASK-ID> <phase> approved` | The agent |
| 2 | The hook `protect-paths` writes the request into the state of the task. The harness asks the user | The harness |
| 3 | The user answers the prompt of the harness | The user |
| 4 | The hook `protect-paths` records the answer when the call runs | The harness |
| 5 | The script `advance-state.py` writes the status `approved` | The script |
| 6 | The validator `validate-state.py` compares the approval with the journal | The script |

The request holds the phase, the time, the hash of the artifact, and the permission mode. The modes `bypassPermissions` and `dontAsk` leave no user. The hook denies the command in these modes.

The function `apply_phase_status` of `aisdlc/scripts/transition.py` is the only path that changes the status of a phase. The function `write_state_atomic` of `aisdlc/scripts/store.py` refuses a state that holds an approval that no request backs. A direct write of the state file turns the check of the pipeline red.

### The gate of the open findings

The section `## Findings` of `07-review.md` starts with the line `open-findings: <count>`. The count holds the findings that block the approval. The script `advance-state.py` refuses the status `approved` of the phase `verify` while the count is above zero. The phase moves to `review_required` and the task returns to the phase `implement`.

### The red gate

| Step | Action |
|---|---|
| 1 | The phase records the attempt: `advance-state.py <TASK-ID> <PHASE> review_required --actor <name> --notes "the gate rejected the artifact"` |
| 2 | The gate of the next phase names the phase to return to and the number of the attempt |
| 3 | The hook `skill-gate.py` blocks the start of the next phase and prints the same reason |
| 4 | After three attempts the script refuses the record. The user decides |

The user resets the counter with `advance-state.py <TASK-ID> <PHASE> in_progress --actor <name>`.

## 4. The matrix of the responsibility

| Phase | Artifact | The deterministic gate | The agent reviewer | The human |
|---|---|---|---|---|
| 0 route | the field `routing` | `task.py prepare-project` creates the missing paths | — | Confirms the type and the size |
| 1 enrich | `00-context.md`, `00-enrich.md` | `validate-artifacts` checks the header and the sections | — | Confirms the brief |
| 2 research | `01-questions.md`, `02-research.md` | `validate-artifacts` checks every `path:line` link and rejects the proposal words | `aisdlc:researcher` writes | — |
| 3 design | `03-design.md` | `validate-artifacts` checks the draft | `aisdlc:arch-judge` checks the design against ARCH-001 and ARCH-002 | Approves the design |
| 4 qa-plan | `04-qa-plan.md` | `validate-traceability` checks the chain `AC → TC` | `aisdlc:qa-planner` writes | The file is protected from the agent |
| 5 plan | `05-outline.md`, `06-plan.md` | `validate-phase-graph` checks the cycle, the check, and the criterion | The skill `plan` writes. The agent `aisdlc:planner` holds the rules of the role | Approves the outline |
| 6 implement | `06-implement.md` | The check command of the step. The hooks. The CI | `aisdlc:implementer` writes | — |
| 7 verify | `07-review.md` | `task.py cleanup`. The check commands run twice. The count of the open findings must be zero | `aisdlc:arch-judge` and `aisdlc:code-reviewer` read the diff | Approves by the risk |

The rules of the matrix:

- The field `routing.phases` names the phases that run. The field `routing.skipped_phases` names the phases that do not.
- The automatic code closes a phase only through `advance-state.py`.
- The status `approved` belongs to the human. The request and the confirmation of the hook back it.
- The agent must not change the QA plan, the gate configuration, and the thresholds.

## 5. The mechanisms

| Part | Path | Count | What it holds |
|---|---|---|---|
| The skills | `aisdlc/skills/` | 9 | The procedure of every phase. The commands hold the prefix `aisdlc:`. |
| The agents | `aisdlc/agents/` | 7 | The specialised executors of a phase. The names hold the prefix `aisdlc:`. |
| The hooks | `aisdlc/hooks/` | 4 | The gate, the protection, the quick checks, the report of the session. |
| The scripts | `aisdlc/scripts/` | 19 | The state machine, the validators, the router, the tasks, the sessions, the status line. |
| The profiles | `aisdlc/profiles/` | 7 | The phase list of every type of task. |
| The templates | `aisdlc/templates/` | 10 | The empty form of every artifact. |
| The schema | `aisdlc/schemas/state.schema.json` | 1 | The contract of the state file. |
| The rules of the roles | `aisdlc/docs/architecture/principles/` | 8 | The rules of every role. The files are generated. |

The contract of the framework lives in the code. The module `aisdlc/scripts/aisdlc.py` holds the phase order, the statuses, the artifacts, the required sections, and the rule of the transition. Every validator imports that module. Do not repeat the contract in the Markdown. Change the module and let the validators follow.

### The hooks

| Hook | Event | What it blocks |
|---|---|---|
| `skill-gate.py` | `PreToolUse` on `Skill` | The start of a phase when the gate fails |
| `protect-paths.py` | `PreToolUse` on `Edit`, `Write`, `Bash`, `PowerShell` | The write to a protected path. The approval of an artifact by the agent. |
| `protect-paths.py` | `PostToolUse` on `Bash`, `PowerShell` | Nothing. It records the answer of the approval request. |
| `post-edit.py` | `PostToolUse` on `Edit`, `Write` | Nothing. It reports the quick checks. |
| `task-status.py` | `Stop` | Nothing. It prints the task of the session. |

The harness calls the entry points with `python`. The wrapper `aisdlc/hooks/run-hook.sh` finds `python3` or `python`. The shell wrappers `phase-gate.sh`, `skill-gate.sh`, and `post-edit.sh` serve the manual use.

## 6. The trust boundaries

| Boundary | The rule |
|---|---|
| The agent and the state file | The agent never writes an approval. The hook blocks the content. |
| The agent and the QA plan | The QA plan and the gates are protected. The implementer may not write the QA plan. |
| The agent and the protected paths | The list lives in `.claude/aisdlc-policy.json` of the project. The user edits it. |
| The script and the repository | The scripts write only in the task directories and in the root working directory. They never merge and never push. |
| The state file and the git | The state holds no copy of the state of the branch. The scripts read the git. |

The full text lives in `aisdlc/docs/architecture/security-model.md`.

The development mode unlocks the paths of the plugin for the user. The file `.claude/aisdlc-dev-mode` opens it. The paths of the project stay locked in every mode.

## 7. How to change the framework safely

| Step | Action | Check |
|---|---|---|
| 1 | Change the contract in `aisdlc/scripts/aisdlc.py`. Never in the Markdown. | `python aisdlc/scripts/validate-state.py` |
| 2 | Change the policy in `aisdlc/docs/architecture/engineering-principles.md`. Regenerate the rules of the roles. | `python tests/split-principles.py --write` |
| 3 | Change the skill of the phase. Keep the mechanics in `aisdlc/docs/phase-contract.md`. | `python tests/validate-plugin.py` |
| 4 | Change the gate. Change the test of the gate in the same commit. | `bash tests/run-checks.sh` |
| 5 | Commit. The CI runs the same checks and the drift checks. | `bash tests/pre-commit.sh` |

The rules of the roles are generated. The script `tests/split-principles.py --write` rewrites the files of `aisdlc/docs/architecture/principles/`. The CI regenerates them and fails when the diff shows a change. Change the canonical file or the mapping `aisdlc/docs/architecture/principles-roles.json`, then run the script.

The traceability matrix is generated too. The script `aisdlc/scripts/validate-traceability.py --write` rewrites the file `traceability.md` of every task. The phase `plan` runs the script. Change `04-qa-plan.md` or `06-plan.md` instead, then run the script.

### The checks of the repository

| Command | What it runs |
|---|---|
| `bash tests/run-checks.sh` | The four validators and the eleven test suites. The script is the single list of the checks. |
| `bash tests/pre-commit.sh` | The checks of `run-checks.sh` and the whitespace check of the diff. |
| `python tests/split-principles.py --write` | The regeneration of the rules of the roles. The CI compares the result with the git. |
| `python aisdlc/scripts/validate-traceability.py --write` | The regeneration of the traceability matrix. The CI compares the result with the git. |
| `python aisdlc/scripts/phase-gate.py report` | The state of every task of the repository. |

The CI runs the checks of the repository and the two drift checks. The job `shell` runs the syntax check of every shell file.
