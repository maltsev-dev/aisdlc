# The research phase explores in parallel and reports a merged map

## Intent

The research phase prepares the design. It must show how the target repository works today. The current agent reads the code alone, with 25 turns, and reports three sections. The result is too small for the design phase.

The change gives the researcher the parallel exploration. It gives a four stage plan. It gives a report that holds the map of the repository. It gives a handover to the next phase without a manual step.

## Goals

1. The researcher explores the repository with several subagents at once.
2. The report holds the map of the repository, the conventions, one end to end trace, and the risks.
3. The phase starts the next phase of the routing by itself.

## Non-goals

- The other phases keep their behavior.
- The routing rules keep their behavior.
- The framework gains no dependency.

## Anti-goals

- The report must not propose a solution. The check of the blindness stays.
- The research phase must not approve the design. The user approves the design.

## Constraints

- The contract of the artifacts lives in the code. `aisdlc/scripts/aisdlc.py` holds `REQUIRED_SECTIONS`. The template must hold the same sections. `tests/validate-plugin.py` fails when the template drifts.
- The researcher writes `aisdlc/docs/tasks/<TASK-ID>/02-research.md` and no other file.
- The check `check_research_blindness` in `aisdlc/scripts/validate-artifacts.py` forbids the words of a proposal.
- The transition from research to design is allowed. `allowed_transition` accepts the next phase of the routing.
- The paths of the plugin are protected. The file `.claude/aisdlc-dev-mode` opens them for the development of the framework.

## The approaches

### The report

| Approach | What it does | Result |
|---|---|---|
| Merge (chosen) | The report keeps `## Facts`, `## Constraints`, `## Risks` and adds the new sections | The validator changes little. The design phase reads both the facts and the map |
| Replace | The five new sections become the only sections | The blindness check and the template change. The risk of a broken contract rises |
| Prompt only | The format lives in the text of the agent | The validator does not know the new sections. The report drifts between the runs |

The user chose the merge.

### The parallel exploration

| Approach | What it does | Result |
|---|---|---|
| Coordinator (chosen) | The researcher gains the tool `Task`. It launches the agents `Explore` and collects their reports | One agent writes the artifact. The phase keeps one owner |
| Split skill | The skill launches four researchers. Each writes a part of the report | The artifact splits. The front matter and the merge of the parts grow |
| One agent, bigger budget | The researcher keeps working alone with more turns | The context of one agent holds the whole repository. The budget grows faster than the quality |

The user chose the coordinator.

## The design

### 1. The agent `aisdlc/agents/researcher.md`

The agent becomes the coordinator of the exploration.

| Field | Value | Why |
|---|---|---|
| `tools` | `Read, Grep, Glob, Bash, Write, Task` | The agent launches the subagents. It writes the artifact |
| `model` | `sonnet` | The subagents carry the cost. The coordinator stays cheap |
| `maxTurns` | `60` | The four stages and the calls of the subagents need more than 25 turns |

The body of the agent holds four parts.

| Part | Content |
|---|---|
| The role | The agent collects the facts. It runs in a clean context. It never proposes a solution |
| The four stages | The reconnaissance, the skeleton, the trace, the synthesis |
| The rules of the exploration | The evidence with `path:line`, the economy of the context, the skip of the generated code, the ban on the documents |
| The result | The sections of the report and the reply of three lines |

The four stages:

1. The reconnaissance. The agent builds the tree of the directories with a depth of two or three. It reads the manifests and the configuration. It names the languages, the frameworks, the commands of the build, the test, and the run. It names the style of the architecture.
2. The skeleton. The agent finds the entry points, the routes, the commands, the workers, and the tasks. It finds the layer of the data, the schemas, the migrations, and the models. It names the core.
3. The trace. The agent follows one or two main flows from the entry point to the data and back. It records the patterns, the layers, the dependency rules, the errors, the logs, the transactions, and the state. It reads the last commits of git and the files that change most.
4. The synthesis. The agent finds the cycles and the tight coupling. It finds the places where the project breaks its own rules. It finds the tests that cover the critical logic.

Each stage launches the agents `Explore`. Every subagent holds a narrow brief. The subagent reports the facts in its final message. The coordinator writes the artifact. The subagent never writes a file.

The rules of the exploration:

- Every claim carries a `path:line` link.
- The agent reads the structure, the signatures, and the imports first. It reads an implementation by parts.
- The agent skips the generated code, the lock files, the bundles, and the folders of the dependencies.
- The agent prefers a structural search over a text search when the tool exists.
- The agent does not read `CLAUDE.md` and `AGENTS.md`. The conventions come from the code. The documents may hold stale data.
- The agent does not launch an agent of the type `aisdlc:researcher`. It launches no agent deeper than one level.

The ban on the documents lives in the text of the agent. The file `aisdlc/docs/architecture/principles/researcher.md` stays unchanged. It holds the general rule to follow the conventions of the project. The text of the agent names the source of these conventions. The canonical file stays the source of truth for the roles.

### 2. The contract of the report

`aisdlc/scripts/aisdlc.py` holds the new list of the sections.

```python
"02-research.md": [
    "## Executive summary",
    "## Repository map",
    "## Conventions",
    "## End-to-end trace",
    "## Facts",
    "## Constraints",
    "## Risks",
],
```

The order of the file follows the list. The narrative comes first. The facts keep the last place. The facts hold the evidence of the report. Every claim of the other sections refers to a fact of the list.

The content of the sections:

| Section | Content |
|---|---|
| `## Executive summary` | The purpose of the project, the stack, the style of the architecture |
| `## Repository map` | The key directories with their real responsibility |
| `## Conventions` | The flow of the data, the patterns with the files, the rules of the developers |
| `## End-to-end trace` | The chain of the calls of one main flow |
| `## Facts` | The list of the facts. Every fact carries a `path:line` link |
| `## Constraints` | The limits that the code imposes |
| `## Risks` | The bottlenecks, the debt, the problems of the coupling |

The template `aisdlc/templates/02-research.md` holds the same sections. The template holds the marker of the template.

The section `## Conventions` holds the rules of the developers. The rules read in the present tense. The rule states the practice of the project. It never states a task for the reader.

### 3. The check of the blindness

`check_research_blindness` reads the section `## Facts` today. The change makes it read every section of the file. The list of the words stays the same. The message names the section that holds the word.

The reason: the sections `## Conventions` and `## Risks` hold the proposals of the report. They must hold the same rule as the facts.

### 4. The skill `aisdlc/skills/research/SKILL.md`

The skill keeps its steps. It changes the content of the prompt and adds the handover.

| Step | Change |
|---|---|
| 1 | No change. The skill reads the brief and the context |
| 2 | No change. The skill writes `01-questions.md` |
| 3 | The skill adds the four stages, the section list, the rules of the exploration, and the path of the artifact to the prompt |
| 4 | The skill checks that every fact carries a `path:line` link |
| 5 | No change. The skill runs the validator |
| 6 | The skill closes the phase with `--arm-next` |
| 7 | The skill starts the next phase of the routing with the tool `Skill`. The argument holds the task id |

The step 7 repeats the step 8 of the skill `aisdlc/skills/enrich`. The phase contract holds the rule already. The skill of the research phase did not carry it.

### 5. The handover to the next phase

The research phase closes with `research completed --arm-next`. The phase that follows in the routing holds the status `queued`. The skill of the research phase starts that phase with the tool `Skill`. The hook `skill-gate.py` checks the gate and marks the phase as running.

The next phase comes from the routing of the task. The routing skips the design for a bugfix and for a task of the type `tests`. The routing ends at the research for a spike. The skill must not name a fixed phase. The line `Next` of the script `reply.py` holds the command of the next phase. The skill reads that line.

The design phase stays a human gate. The user approves the design. The change does not touch the rule of the approval.

## What the builder has left

- The text of the prompt of the researcher. The four stages and the rules of the exploration.
- The text of the body of the template of the report.
- The tests. The case of the validator with the new sections. The case of the handover of the research phase.
- The check of the drift of the roles. The file `aisdlc/docs/architecture/principles/researcher.md` must not change.

## The checks of the change

```bash
python tests/validate-plugin.py
python aisdlc/scripts/validate-artifacts.py
python tests/split-principles.py
python tests/test-phase-gate.py
python tests/test-reply.py
python tests/test-router.py
```

The tests build their fixture in a temporary directory. The repository holds no task. The case of the research phase needs a fixture with the new sections.
