# AISDLC Framework

A reusable engineering workflow for coding agents. Every phase of a task leaves an artifact. Every transition waits for a gate. **No agent decides on its own that the work is good enough to move on.** The transition belongs to a deterministic script, an agent reviewer, or you.

[![release](https://img.shields.io/github/tag/maltsev-dev/aisdlc?sort=semver&label=release&style=flat-square)](https://github.com/maltsev-dev/aisdlc/tags) [![CI](https://img.shields.io/github/actions/workflow/status/maltsev-dev/aisdlc/ci.yml?label=CI&style=flat-square)](https://github.com/maltsev-dev/aisdlc/actions/workflows/ci.yml) [![license](https://img.shields.io/github/license/maltsev-dev/aisdlc?style=flat-square)](https://github.com/maltsev-dev/aisdlc/blob/main/LICENSE) [![Claude Code](https://img.shields.io/badge/Claude_Code-D4A27F?style=flat-square&logo=claude&logoColor=white)](https://claude.com/claude-code) [![python](https://img.shields.io/badge/python-3.12%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)

## The problem

An agent that runs alone produces work that nobody can check. Four things go wrong.

- The agent marks its own work as finished.
- The decision lives in the chat. The next phase reads the wrong thing.
- The context of one session dies before the task ends.
- The review has no criteria. It reads opinions.

## The answer

The framework splits the work into phases. Each phase writes one artifact. Each transition waits for a gate.

- **The approval is your act.** The agent cannot write `approved`. The plugin asks you through the harness and records the confirmation.
- **Every phase leaves a trace.** The decision lives in a file. The next phase reads the file, not the history.
- **Every gate has an owner.** A script checks the structure. A reviewer agent checks the meaning. You check the intent.
- **The QA plan and the gates are protected.** The agent cannot lower the bar to pass it.

## The quick start

The plugin needs no dependency beyond the standard library of Python. It runs on Python 3.12.

```bash
/plugin install aisdlc --marketplace maltsev-dev/aisdlc
```

Then run the first command of a session:

```text
/aisdlc:task
```

The skill asks where the work happens. You stay on the branch of the root working directory or you name a new branch. The skill creates the task and starts the phase `route`. You type no other command.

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

The color of a link names the owner of the check. Orange is you. Blue is a deterministic script. Teal is the hooks and the CI. Violet is a reviewer agent. You answer in the main window. The other phases run in their own context.

## The tour of a task

| Phase | What it produces | What you do |
|---|---|---|
| Route | The type and the size of the task. The list of the phases | You confirm the plan of the work |
| Enrich | The context of the request. The requirements `REQ-001` | You confirm the brief |
| Research | The facts of the system. Every fact carries a link to the code | You read it if you want to |
| Design | The target state and the decisions | You approve the design |
| QA plan | The test scenarios `TC-01`. The chain `REQ → AC → TC` | You protect the bar. The agent cannot lower it |
| Plan | The steps `S1`. Each step holds a check command and a criterion | You approve the outline |
| Implement | One commit per step, on the branch of the task | You answer the questions of the agent |
| Verify | The review of the diff. The count of the open findings | You approve by the risk |

The router drops the phases that your task does not need. A bugfix skips the design. A fix of the text skips the design and the QA plan.

## The gates

| Owner | What it checks | Example |
|---|---|---|
| A deterministic script | The structure, the links, the graph, the traceability | `validate-traceability.py` |
| A reviewer agent | The meaning, the architecture, the requirement match | `aisdlc:arch-judge` |
| You | The intent, the design, the plan, the risk | The approval of a phase |

The scripts run first. They are cheap and they never get tired. A check that could not run never passes. The full matrix lives in `aisdlc/docs/gates.md`.

## The commands

| Command | What it does |
|---|---|
| `/aisdlc:task` | The skill shows the tasks of the session. It creates a task. It asks where the work happens. It starts the phase `route`. |
| `/aisdlc:route` | The router proposes the type and the size. You confirm it. |
| `/aisdlc:enrich` | The skill writes the context and the brief. You confirm it. |
| `/aisdlc:research` | The agent answers the questions. The script checks every link. |
| `/aisdlc:design` | The skill writes the design. The reviewer checks it. You approve it. |
| `/aisdlc:qa-plan` | The agent writes the test scenarios. The traceability matrix holds no hole. |
| `/aisdlc:plan` | The skill writes the outline and the plan. The script checks the graph. |
| `/aisdlc:implement` | The skill runs one step of the plan. The hooks and the CI check the change. |
| `/aisdlc:verify` | The script cleans the branch. The agents review the change. |

The work happens in the root working directory on the branch of the task. The plugin creates no worktree. You merge the branch yourself.

## The community

The project holds the standards of GitHub in the root of the repository.

| File | Content |
|---|---|
| [CONTRIBUTING.md](CONTRIBUTING.md) | The rules of a contribution. The checks, the branch, the commit, the pull request |
| [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) | The rules of the behavior in the project |
| [SECURITY.md](SECURITY.md) | The report of a defect. The supported versions and the response |

The report of a defect uses the private channel of GitHub. A public issue tells everyone about the defect before the fix exists.

## Where to go deeper

| You want to know | Read |
|---|---|
| How to install the plugin and how to run it | `aisdlc/README.md` |
| How the framework is built and how a task moves | `docs/ARCHITECTURE.md` |
| The full matrix of the gates | `aisdlc/docs/gates.md` |
| The rules that the agents follow | `aisdlc/docs/architecture/` |
| The defects and the gaps that stay open | `docs/audit/` |
| The files of this repository and the rules of its agents | `AGENTS.md` |
| How to contribute to the project | `CONTRIBUTING.md` |

## The known gaps

- The architecture judge has no calibration set. Its accuracy is unmeasured.
- The rule that invalidates the dependent phases after a change of an approved artifact stays open.
- The framework adds no deterministic architecture test. The rules ARCH-001 and ARCH-002 rest on the judge.
- Two tasks of one repository cannot run at the same time. The root working directory holds one branch.

The audits hold the full list and the evidence.
