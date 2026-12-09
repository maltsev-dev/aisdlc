# System Overview

The framework runs a task through an ordered set of phases. Each phase runs in its own context and produces one artifact. The next phase reads the artifact.

## The flow

```mermaid
flowchart TD
    H[Human input] --> T[0 Route]
    T --> E[1 Enrich]
    E --> R[2 Research]
    R --> D[3 Design]
    D --> Q[4 QA plan]
    Q --> P[5 Plan]
    P --> I[6 Implement]
    I --> V[7 Verify]
    V --> C[8-9 Deploy and e2e QA]
```

Each arrow carries an artifact and a gate.

| # | Phase | Executor | Artifact | Gate |
|---|---|---|---|---|
| 0 | Route | main window | `state.json` | the user confirms the type and the size |
| 1 | Enrich | main window | `00-context.md`, `00-enrich.md` | the user confirms |
| 2 | Research | `researcher` | `01-questions.md`, `02-research.md` | the script checks the links |
| 3 | Design | main window, `arch-judge` | `03-design.md` | the script checks the draft, then the user approves |
| 4 | QA plan | `qa-planner` | `04-qa-plan.md` | the traceability matrix |
| 5 | Plan | `planner` | `05-outline.md`, `06-plan.md` | the phase graph |
| 6 | Implement | `implementer` in the root working directory | `06-implement.md`, a commit | the hooks and the CI |
| 7 | Verify | `arch-judge`, `code-reviewer` | `07-review.md` | the CI, the count of the open findings, the user by risk |

The phases 8 and 9 belong to the pipeline. The deploy, the smoke tests, and the e2e QA run in the CI.

## The mechanisms

| Mechanism | Responsibility |
|---|---|
| Skills | The phase procedure: the inputs, the actions, the agent, the artifact, the check. |
| Subagents | The specialised work in a separate context. |
| Hooks | The technical checks on the events of the agent. |
| Scripts | The checks of the artifacts, the states, and the transitions. |
| `AGENTS.md` | The engineering policy of the repository. |
| Templates | The empty form of every artifact. The task directory holds them from the start. |
| Git branch | The place of the work. The user chooses the name of the branch. |
| CI | The last technical instance. |

## The trigger of a phase

The agent starts the next phase. The skill of a phase calls the tool `Skill` with the name of the skill of the next phase.

| The skill | It starts |
|---|---|
| `task` | the phase `route` |
| `route` | the first phase of the routing |
| `enrich` | the phase `research` |
| the other phases | nothing. The user starts them. |

The hook `skill-gate.py` checks the gate of the phase before the phase runs. The agent never approves a phase.

## The isolation

Two kinds of isolation exist.

- Context isolation. Each phase runs in a clean context. The artifact carries the state.
- Branch isolation. The work happens on the branch of the task in the root working directory. The plugin creates no worktree.

The branch is not a security sandbox. The sandbox and the permissions protect the execution of the untrusted commands. Two tasks of one repository cannot run at the same time.

## The state

The file `state.json` holds the current phase, the status of each phase, the branch of the task, the base commit, and the journal of the transitions. The scripts read it. The phase gate reads it.

The status values are: `pending`, `queued`, `in_progress`, `review_required`, `approved`, `rejected`, `blocked`, `completed`.

## The gates

| Gate | Owner | What it checks |
|---|---|---|
| Deterministic | `scripts/` | the front-matter, the required sections, the links, the graph, the traceability, the templates |
| Agent | `arch-judge`, `code-reviewer` | the meaning, the architecture, the requirement coverage |
| Human | the user | the intent, the design, the plan, the risk |

The order is the cost order: the script, then the agent, then the user.
