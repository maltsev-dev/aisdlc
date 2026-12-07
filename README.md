# AISDLC Framework

A phased engineering workflow for Claude Code. The framework defines the phases, the artifact contract, the agent permissions, and the machine checks that decide whether the work may move on.

## The core rule

**No agent decides on its own that the work is good enough to move on.** The transition belongs to a deterministic script, an agent reviewer, or the user.

## Install

Add the plugin from the marketplace. In a Claude Code session:

```text
/plugin install aisdlc --marketplace maltsev-dev/aisdlc
```

In your shell:

```bash
claude plugin marketplace add maltsev-dev/aisdlc
claude plugin install aisdlc@aisdlc-marketplace
```

The install scope decides the reach. The scope `user` gives you the plugin in every project on the machine. The scope `project` gives it to everyone who works in the repository.

## The phases

| # | Phase | Mechanism | Artifact | Gate |
|---|---|---|---|---|
| 0 | Route | skill `/aisdlc:route` | `state.json` | the user confirms the type and the size |
| 1 | Enrich | skill `/aisdlc:enrich` | `00-enrich.md` | user confirms |
| 2 | Research | skill launches the agent `aisdlc:researcher` | `01-questions.md`, `02-research.md` | the script checks each `path:line` |
| 3 | Design | skill `/aisdlc:design`, then the agent `aisdlc:arch-judge` | `03-design.md` | the user approves 100% |
| 4 | QA plan | skill with `context: fork`, the agent `aisdlc:qa-planner` | `04-qa-plan.md` | the traceability matrix has no hole |
| 5 | Plan | skill `/aisdlc:plan` | `05-outline.md`, `06-plan.md`, `state.json` | the script checks the phase graph |
| 6 | Implement | skill `/aisdlc:implement <id>`, the agent `aisdlc:implementer` in a worktree | `06-implement.md`, a commit slice | the hooks and the CI |
| 7 | Verify | skill `/aisdlc:verify`, the agents `aisdlc:arch-judge` and `aisdlc:code-reviewer` | `07-review.md` | the CI, the user by risk |

## The components

| Part | Path | Meaning |
|---|---|---|
| The skills | `skills/` | the phase procedures |
| The agents | `agents/` | the specialised executors |
| The hooks | `hooks/` | the checks on the events of the agent |
| The scripts | `scripts/` | the state machine, the validators, the router |
| The profiles | `profiles/` | the task types of the router |
| The schemas | `schemas/` | the contract of the state |
| The policy | `docs/architecture/` | the engineering principles and the review routing |

## The requirements

- Claude Code 2.1.275 or later
- Python 3.12 or later on the PATH
- Git Bash on Windows, for the shell wrappers and the hooks

## The state of a task

The task state lives in the project, not in the plugin. The folder `docs/tasks/<TASK-ID>/` holds `state.json` and the artifacts of the phase. The plugin writes nothing outside the project.

## The license

The plugin uses the MIT license. See the file `LICENSE`.
