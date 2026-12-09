# The research phase explores in parallel — implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The researcher explores the repository with subagents. It writes a report with seven sections. The phase hands the task over to the next phase of the routing by itself.

**Architecture:** The agent `aisdlc:researcher` becomes the coordinator of the exploration. It gains the tool `Task`. It launches the agents `Explore` with a narrow brief per stage. The coordinator writes the single artifact `02-research.md`. The contract of the sections lives in `aisdlc/scripts/aisdlc.py`. The validator reads every section of the report.

**Tech Stack:** Python 3.12, the standard library only. Markdown. The tests are plain scripts. They use `tests/runner.py`.

**Spec:** `docs/design/2026-12-09-research-phase-parallel-exploration.md`

## Global Constraints

- The report keeps `## Facts`, `## Constraints`, `## Risks` and adds `## Executive summary`, `## Repository map`, `## Conventions`, `## End-to-end trace`.
- The researcher writes `aisdlc/docs/tasks/<TASK-ID>/02-research.md` and no other file.
- The report holds no proposal. The validator fails a report with a word of a proposal.
- Every claim of the report carries a link `path:line`.
- The research phase never approves the design. The user approves the design.
- The code, the comments, the commit messages, and the artifacts are in English.
- The sentences follow the rules of STE100. One idea per sentence. At most 20 words. No semicolons. The active voice.
- The plugin paths are protected. The file `.claude/aisdlc-dev-mode` opens them. The agent never creates that file.
- The plan adds no file to the list of the CI. The plan extends the files that the CI already runs.
- The local tasks under `aisdlc/docs/tasks/` are gitignored. The validators read them.

## Review Focus

1. A report of a task that ran before the change holds only the three old sections. The validator must fail and name the missing section.
2. A report holds the word `should` in the section `## Conventions`. The validator must fail. The check must read every section.
3. A link of the report names a file outside the project. The validator must fail. A link must name a file of the project.
4. A link of the report names a line that does not exist. The validator must fail.
5. The routing of a task skips the phase `design` for a bugfix and for the type `tests`. The handover of the research phase must follow the routing. The line `Next` must name the phase that the routing holds.

---

### Task 1: The contract of the report holds seven sections

**Files:**
- Modify: `aisdlc/scripts/aisdlc.py:122`
- Modify: `aisdlc/templates/02-research.md`
- Modify: `tests/fixture.py` (the artifact `02-research.md`)

**Interfaces:**
- Consumes: the constant `REQUIRED_SECTIONS` of the module `aisdlc`. The validator `check_task` and the check `check_templates` of `tests/validate-plugin.py` read it.
- Produces: `REQUIRED_SECTIONS["02-research.md"]` holds the list of seven sections. The template holds the same sections.

- [ ] **Step 1: Change the contract of the report**

In `aisdlc/scripts/aisdlc.py`, replace the line:

```python
    "02-research.md": ["## Facts", "## Constraints", "## Risks"],
```

with:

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

- [ ] **Step 2: Run the check of the plugin to see it fail**

Run: `python tests/validate-plugin.py`

Expected: FAILED. The output names the template `02-research.md` and the sections it lacks.

- [ ] **Step 3: Write the template of the report**

Replace the file `aisdlc/templates/02-research.md` with the file below. The file keeps the front matter and the marker of the template.

```markdown
---
phase: research
task: <TASK-ID>
inputs: [00-context.md, 00-enrich.md]
status: draft
approved_by: null
---

<!-- aisdlc:template -->

## Executive summary

_The phase writes this section._

## Repository map

_The phase writes this section._

## Conventions

_The phase writes this section._

## End-to-end trace

_The phase writes this section._

## Facts

_The phase writes this section._

## Constraints

_The phase writes this section._

## Risks

_The phase writes this section._
```

- [ ] **Step 4: Run the check of the plugin to see it pass**

Run: `python tests/validate-plugin.py`

Expected: `validate-plugin: OK`

- [ ] **Step 5: Write the artifact of the fixture**

In `tests/fixture.py`, replace the body of the artifact `02-research.md` with the body below. The body holds no word of a proposal. The links name live files.

```markdown
# Research

## Executive summary

The framework runs the phases of a task. The artifacts hold the decisions.

## Repository map

- `aisdlc/scripts/` holds the validators and the state machine.
- `aisdlc/skills/` holds the steps of every phase.
- `aisdlc/agents/` holds the roles of the phases.

## Conventions

- The scripts use the standard library only.
- A phase runs from the skill to the agent and then to the artifact.

## End-to-end trace

1. The skill reads the state of the task.
2. The validator checks the artifact (`aisdlc/scripts/validate-artifacts.py:28`).
3. The script moves the task to the next phase (`aisdlc/scripts/advance-state.py:86`).

## Facts

- The module `aisdlc.py` holds the phase order and the artifact contract (`aisdlc/scripts/aisdlc.py:4`).
- The README of the plugin holds the layout of the plugin: `README.md:1`.
- The scripts of the framework use the standard library only (`aisdlc/scripts/aisdlc.py:5`).

## Constraints

- The scripts find the root of the project at runtime.

## Risks

- The fixture depends on the layout of the repository.
```

- [ ] **Step 6: Run the test of the gate**

Run: `python tests/test-phase-gate.py`

Expected: `test-phase-gate: OK (11 cases)`

- [ ] **Step 7: Run the validator of the artifacts on the local tasks**

Run: `python aisdlc/scripts/validate-artifacts.py`

Expected: FAILED. The four local tasks `TASK-001` to `TASK-004` hold the old format. Report the result to the user. Do not delete the tasks. Offer two options. The user moves the folder to `aisdlc/docs/tasks.local/` or updates the four reports.

- [ ] **Step 8: Commit**

```bash
git add aisdlc/scripts/aisdlc.py aisdlc/templates/02-research.md tests/fixture.py
git commit -m "Add the sections of the research report to the contract" -m "Co-Authored-By: Claude Code <noreply@anthropic.com>"
```

---

### Task 2: The validator reads every section of the report

**Files:**
- Modify: `aisdlc/scripts/validate-artifacts.py:132` (the function `check_research_blindness`)
- Modify: `aisdlc/scripts/validate-artifacts.py:152` (the function `check_sources`)
- Test: `tests/test-phase-gate.py`

**Interfaces:**
- Consumes: the function `aisdlc.find_sections(text)` returns the level two headings. The function `aisdlc.section_text(text, heading)` returns the body of a heading.
- Produces: `check_research_blindness(task_dir) -> list[str]` scans every section. `check_sources(task_dir) -> list[str]` rejects a source outside the project.

- [ ] **Step 1: Write the failing case of the proposal in a new section**

In `tests/test-phase-gate.py`, add the parameter `content` to the helper `blockers_for`. The signature becomes:

```python
def blockers_for(changes, target, remove=(), damage=(), template=(), content=None):
```

Add the block at the end of the helper, after the loop of `template`:

```python
    for name, text in (content or {}).items():
        (task_dir / name).write_text(text, encoding="utf-8")
```

Add the setter below the function `set_qa_plan`:

```python
def set_design(state):
    """Put the task at the phase 'design'. The phase 'research' is approved."""
    state["current_phase"] = "design"
    for name in aisdlc.PHASES:
        state["phases"][name]["status"] = "pending"
        state["phases"][name]["approved_by"] = None
    for name in ["enrich", "research"]:
        state["phases"][name]["status"] = "approved"
        state["phases"][name]["approved_by"] = "demo-user"
```

Add the case below the function `check_template_artifact`. The body holds the word `should` in the section `## Conventions`.

```python
def check_research_blindness():
    """Check that the gate blocks a design whose report holds a proposal."""
    errors = []
    header = fixture.build_header(
        "research", TASK, ["00-context.md", "00-enrich.md"], "approved", fixture.APPROVER
    )
    body = """# Research

## Executive summary

The framework runs the phases of a task.

## Repository map

- `aisdlc/scripts/` holds the validators.

## Conventions

- The developer should call the script `advance-state.py`.

## End-to-end trace

1. The skill reads the state of the task.

## Facts

- The module `aisdlc.py` holds the phase order (`aisdlc/scripts/aisdlc.py:71`).

## Constraints

- The scripts find the root of the project at runtime.

## Risks

- The fixture depends on the layout of the repository.
"""
    blockers = blockers_for(
        set_design, "design", content={"02-research.md": header + body}
    )
    expected = "proposal"
    if not any(expected in blocker for blocker in blockers):
        errors.append(
            f"the gate returned the blockers {blockers}. "
            f"The test expects the blocker '{expected}'"
        )
    return errors
```

Register the case in the list of `runner.run` inside `main`. Add the name `check_research_blindness` after `check_template_artifact`. Change the constant `CASES = 11` to `CASES = 12`.

- [ ] **Step 2: Run the test of the gate to see it fail**

Run: `python tests/test-phase-gate.py`

Expected: FAILED with 1 error. The error names the blockers of the gate. The list of the blockers holds no word `proposal`.

- [ ] **Step 3: Make the check read every section**

In `aisdlc/scripts/validate-artifacts.py`, replace the function `check_research_blindness` with the function below. The message names the section that holds the word.

```python
def check_research_blindness(task_dir):
    """Check that the research artifact holds facts and no proposals."""
    errors = []
    path = task_dir / "02-research.md"
    if not path.is_file():
        return errors
    text = path.read_text(encoding="utf-8")
    for heading in aisdlc.find_sections(text):
        body = aisdlc.section_text(text, heading)
        for line in body.splitlines():
            match = SUGGESTION_PATTERN.search(line)
            if match:
                errors.append(
                    f"{task_dir.name}: the research artifact holds a proposal in the word "
                    f"'{match.group(0)}' in the section '{heading}'. "
                    f"The rule: the report holds the facts of the live code. It never proposes a solution"
                )
    return errors
```

- [ ] **Step 4: Run the test of the gate to see it pass**

Run: `python tests/test-phase-gate.py`

Expected: `test-phase-gate: OK (12 cases)`

- [ ] **Step 5: Write the failing case of a source outside the project**

Add the case below the function `check_research_blindness`. The link names a file outside the project.

```python
def check_research_source_outside_the_project():
    """Check that the gate blocks a design whose report holds a source outside the project."""
    errors = []
    header = fixture.build_header(
        "research", TASK, ["00-context.md", "00-enrich.md"], "approved", fixture.APPROVER
    )
    body = """# Research

## Executive summary

The framework runs the phases of a task.

## Repository map

- `aisdlc/scripts/` holds the validators.

## Conventions

- The scripts use the standard library only.

## End-to-end trace

1. The skill reads the state of the task.

## Facts

- The module `aisdlc.py` holds the phase order (`aisdlc/scripts/aisdlc.py:71`).
- The source sits outside the project (`C:/Windows/System32/drivers/etc/hosts:1`).

## Constraints

- The scripts find the root of the project at runtime.

## Risks

- The fixture depends on the layout of the repository.
"""
    blockers = blockers_for(
        set_design, "design", content={"02-research.md": header + body}
    )
    expected = "outside the project"
    if not any(expected in blocker for blocker in blockers):
        errors.append(
            f"the gate returned the blockers {blockers}. "
            f"The test expects the blocker '{expected}'"
        )
    return errors
```

Register the case in the list of `runner.run`. Change the constant `CASES = 12` to `CASES = 13`.

- [ ] **Step 6: Run the test of the gate to see it fail**

Run: `python tests/test-phase-gate.py`

Expected: FAILED with 1 error. The list of the blockers holds no word `outside the project`.

- [ ] **Step 7: Make the check reject a source outside the project**

In `aisdlc/scripts/validate-artifacts.py`, replace the function `check_sources` with the function below. The function resolves the source against the root of the project. It rejects an absolute path and a path that leaves the root.

The module imports `ntpath`. The term `ntpath.isabs` catches an absolute Windows path on a POSIX system. The check then behaves the same on every platform.

```python
def check_sources(task_dir):
    errors = []
    research = task_dir / "02-research.md"
    if not research.is_file():
        return errors
    text = research.read_text(encoding="utf-8")
    for rel_path, line in aisdlc.SOURCE_PATTERN.findall(text):
        source = Path(rel_path)
        if source.is_absolute() or source.drive or source.root or ntpath.isabs(rel_path):
            errors.append(
                f"{task_dir.name}: the source '{rel_path}' sits outside the project. "
                f"The rule: every fact carries a `path:line` link to a file of the project"
            )
            continue
        target = (aisdlc.ROOT / source).resolve()
        root = aisdlc.ROOT.resolve()
        if not target.is_relative_to(root):
            errors.append(
                f"{task_dir.name}: the source '{rel_path}' sits outside the project. "
                f"The rule: every fact carries a `path:line` link to a file of the project"
            )
            continue
        if not target.is_file():
            errors.append(
                f"{task_dir.name}: the source '{rel_path}' does not exist. "
                f"The rule: every fact carries a `path:line` link to a live file"
            )
            continue
        lines = target.read_text(encoding="utf-8", errors="replace").splitlines()
        number = int(line)
        if number < 1 or number > len(lines):
            errors.append(
                f"{task_dir.name}: the source '{rel_path}:{number}' has no such line. "
                f"The file holds {len(lines)} lines"
            )
    return errors
```

- [ ] **Step 8: Run the test of the gate to see it pass**

Run: `python tests/test-phase-gate.py`

Expected: `test-phase-gate: OK (13 cases)`

- [ ] **Step 9: Write the case of a report that misses a section**

Add the case below the function `check_research_source_outside_the_project`. The report misses the section `## Repository map`.

```python
def check_research_sections():
    """Check that the gate blocks a design whose report misses a section of the contract."""
    errors = []
    header = fixture.build_header(
        "research", TASK, ["00-context.md", "00-enrich.md"], "approved", fixture.APPROVER
    )
    body = """# Research

## Executive summary

The framework runs the phases of a task.

## Conventions

- The scripts use the standard library only.

## End-to-end trace

1. The skill reads the state of the task.

## Facts

- The module `aisdlc.py` holds the phase order (`aisdlc/scripts/aisdlc.py:71`).

## Constraints

- The scripts find the root of the project at runtime.

## Risks

- The fixture depends on the layout of the repository.
"""
    blockers = blockers_for(
        set_design, "design", content={"02-research.md": header + body}
    )
    expected = "lacks '## Repository map'"
    if not any(expected in blocker for blocker in blockers):
        errors.append(
            f"the gate returned the blockers {blockers}. "
            f"The test expects the blocker '{expected}'"
        )
    return errors
```

Register the case in the list of `runner.run`. Change the constant `CASES = 13` to `CASES = 14`.

- [ ] **Step 10: Run the test of the gate to see it pass**

Run: `python tests/test-phase-gate.py`

Expected: `test-phase-gate: OK (14 cases)`

- [ ] **Step 11: Prove that the new cases bite**

Remove the line `"## Repository map",` from `REQUIRED_SECTIONS` in `aisdlc/scripts/aisdlc.py`. Run `python tests/test-phase-gate.py`. The case `check_research_sections` must fail. Restore the line. Run the test again. It must pass.

- [ ] **Step 12: Run the checks of the repository**

Run: `python tests/validate-plugin.py` then `python tests/test-reply.py` then `python tests/test-traceability.py`

Expected: `validate-plugin: OK`, `test-reply: OK (5 cases)`, `test-traceability: OK`

- [ ] **Step 13: Commit**

```bash
git add aisdlc/scripts/validate-artifacts.py tests/test-phase-gate.py
git commit -m "Check every section of the research report" -m "Co-Authored-By: Claude Code <noreply@anthropic.com>"
```

---

### Task 3: The agent explores in parallel

**Files:**
- Modify: `aisdlc/agents/researcher.md`
- Modify: `docs/design/2026-12-09-research-phase-parallel-exploration.md` (the line that names the documents)
- Test: `tests/validate-plugin.py`

**Interfaces:**
- Consumes: the file `aisdlc/docs/architecture/principles/researcher.md` holds the rules of the role. The check `check_principles` of `tests/validate-plugin.py` reads the link to it.
- Produces: the agent declares the tool `Task`. The body holds the four stages, the rules of the exploration, and the seven sections.

- [ ] **Step 1: Write the failing check of the agent**

In `tests/validate-plugin.py`, add the function below the function `check_principles`. The function reads the front matter of the agent `researcher` and its body.

```python
def check_researcher_agent():
    """Return the errors of the agent 'researcher'."""
    errors = []
    path = PLUGIN_ROOT / "agents" / "researcher.md"
    if not path.is_file():
        return [f"the agent 'researcher' is missing at {path}"]

    text = path.read_text(encoding="utf-8")
    meta = aisdlc.read_front_matter(path)
    tools = [tool.strip() for tool in (meta.get("tools") or "").split(",")]
    if "Task" not in tools:
        errors.append(
            "the agent 'researcher' does not hold the tool 'Task'. "
            "The rule: the researcher launches the subagents of the exploration"
        )

    for marker in ["CLAUDE.md", "AGENTS.md"]:
        if marker not in text:
            errors.append(
                f"the agent 'researcher' does not name the document '{marker}'. "
                "The rule: the researcher does not read the documents of the repository"
            )

    for stage in ["reconnaissance", "skeleton", "trace", "synthesis"]:
        if stage not in text.lower():
            errors.append(
                f"the agent 'researcher' does not name the stage '{stage}'. "
                "The rule: the exploration holds four stages"
            )

    for section in aisdlc.REQUIRED_SECTIONS.get("02-research.md", []):
        if section not in text:
            errors.append(
                f"the agent 'researcher' does not name the section '{section}'. "
                "The rule: the agent writes the sections of the contract"
            )
    return errors
```

Register the function in `main`. Add the call `check_researcher_agent()` after the call `check_principles()`.

- [ ] **Step 2: Run the check of the plugin to see it fail**

Run: `python tests/validate-plugin.py`

Expected: FAILED. The output names the tool `Task`, the document `CLAUDE.md`, the stage `reconnaissance`, and the section `## Executive summary`.

- [ ] **Step 3: Write the agent**

Replace the file `aisdlc/agents/researcher.md` with the file below. The file keeps the front matter, the name, and the description. It keeps the link to the rules of the role and the reply of three lines.

```markdown
---
name: researcher
description: Collects the facts about the current system. Writes 02-research.md. It never proposes a solution.
tools: Read, Grep, Glob, Bash, Write, Task
model: sonnet
maxTurns: 60
---

# Researcher

## Role

You collect the facts about the current system. You run in a clean context. You do not know the goal of the feature.

You coordinate the exploration. You launch the subagents. You write the artifact.

## The four stages

Run the four stages in order. Every stage launches the subagents `Explore`. Give every subagent a narrow brief. The subagent reports its facts in its final message. The subagent writes no file.

1. The reconnaissance. Build the tree of the directories with a depth of two or three. Read the manifests and the configuration. Name the languages, the frameworks, the commands of the build, the test, and the run. Name the style of the architecture.
2. The skeleton. Find the entry points, the routes, the commands, the workers, and the tasks. Find the layer of the data, the schemas, the migrations, and the models. Name the core of the project.
3. The trace. Follow one or two main flows from the entry point to the data and back. Record the patterns, the layers, the dependency rules, the errors, the logs, the transactions, and the state. Read the last commits of git and the files that change most.
4. The synthesis. Find the cycles and the tight coupling. Find the places where the project breaks its own rules. Find the tests that cover the critical logic.

## The rules of the exploration

- Every claim carries a link `path:line`.
- Read the structure, the signatures, and the imports first. Read an implementation by parts.
- Skip the generated code, the lock files, the bundles, and the folders of the dependencies.
- Prefer a structural search over a text search when the tool exists.
- Do not read `CLAUDE.md` and `AGENTS.md`. The conventions come from the code. The documents hold stale data.
- Do not launch an agent of the type `aisdlc:researcher`. Launch no agent deeper than one level.
- Do not propose a solution. The validator bans the words: should, recommend, propose, suggest, better to, ought to, we can, let us.

## Forbidden

- Do not propose a solution. The validator bans the words: should, recommend, propose, suggest, better to, ought to, we can, let us.
- Do not read the target architecture. Do not guess it.
- Do not edit any file except `aisdlc/docs/tasks/<TASK-ID>/02-research.md`.
- Do not trust the wiki over the code. Record the difference.

## Result format

The parent gives the path of the file. Write that path. The path is `aisdlc/docs/tasks/<TASK-ID>/02-research.md`.

Write these sections in this order: `## Executive summary`, `## Repository map`, `## Conventions`, `## End-to-end trace`, `## Facts`, `## Constraints`, `## Risks`.

The section `## Executive summary` holds the purpose of the project, the stack, and the style of the architecture.

The section `## Repository map` holds the key directories with their real responsibility.

The section `## Conventions` holds the flow of the data, the patterns with their files, and the rules of the developers. The rules read in the present tense. A rule states the practice of the project. It never states a task for the reader.

The section `## End-to-end trace` holds the chain of the calls of one main flow.

The section `## Facts` holds the facts. Every fact carries a link `path:line`.

The section `## Constraints` holds the limits that the code imposes.

The section `## Risks` holds the bottlenecks, the debt, and the problems of the coupling.

Then reply with three lines and nothing else:

    <the result in one or two sentences>
    Phase: research — <the status from state.json>
    Next: <the command of the next phase of the routing>

## Completion criteria

- Every question has an answer or a named gap.
- Every fact carries a link. The validator checks the links.
- Every section of the contract holds a result.

## Engineering rules

Read `${CLAUDE_PLUGIN_ROOT}/docs/architecture/principles/researcher.md`. The file holds the rules of this role. It is generated from the canonical file.
```

- [ ] **Step 4: Run the check of the plugin to see it pass**

Run: `python tests/validate-plugin.py`

Expected: `validate-plugin: OK`

- [ ] **Step 5: Fix the design document**

In `docs/design/2026-12-09-research-phase-parallel-exploration.md`, replace the line of the rules of the exploration:

```
- The agent does not read `CLAUDE.md`, `AGENTS.md`, `README.md`, and the wiki. The conventions come from the code. The documents may hold stale data.
```

with the line:

```
- The agent does not read `CLAUDE.md` and `AGENTS.md`. The conventions come from the code. The documents may hold stale data.
```

The reason: the user named the two documents. The rule of the role already lets the researcher read the wiki to record the difference.

- [ ] **Step 6: Run the check of the drift of the roles**

Run: `python tests/split-principles.py`

Expected: OK. The file `aisdlc/docs/architecture/principles/researcher.md` does not change.

- [ ] **Step 7: Commit**

```bash
git add aisdlc/agents/researcher.md tests/validate-plugin.py docs/design/2026-12-09-research-phase-parallel-exploration.md
git commit -m "Let the researcher explore the repository with subagents" -m "Co-Authored-By: Claude Code <noreply@anthropic.com>"
```

---

### Task 4: The phase hands the task over to the next phase of the routing

**Files:**
- Modify: `aisdlc/skills/research/SKILL.md`
- Test: `tests/validate-plugin.py`
- Test: `tests/test-reply.py`

**Interfaces:**
- Consumes: the check `check_components` of `tests/validate-plugin.py` reads the front matter of every skill. The script `reply.py` prints the line `Next` with the command of the next phase of the routing. The fixture of `tests/fixture.py` builds the task `TASK-001`.
- Produces: the skill `research` names the tool `Skill`, the word `routing`, and the script `reply.py`. The case `check_footer_after_research` pins the behaviour of the line `Next` after the phase `research`.

- [ ] **Step 1: Write the failing check of the handover**

In `tests/validate-plugin.py`, add the function below the function `check_researcher_agent`.

```python
def check_research_skill():
    """Return the errors of the skill 'research'."""
    errors = []
    path = PLUGIN_ROOT / "skills" / "research" / "SKILL.md"
    if not path.is_file():
        return [f"the skill 'research' is missing at {path}"]

    text = path.read_text(encoding="utf-8")
    if "`Skill`" not in text:
        errors.append(
            "the skill 'research' does not name the tool 'Skill'. "
            "The rule: the phase 'research' starts the next phase of the routing with the tool 'Skill'"
        )
    if "routing" not in text:
        errors.append(
            "the skill 'research' does not name the routing. "
            "The rule: the phase 'research' starts the next phase of the routing, not a fixed phase"
        )
    if "reply.py" not in text:
        errors.append(
            "the skill 'research' does not name the script 'reply.py'. "
            "The rule: the line 'Next' of the script names the next phase of the routing"
        )
    return errors
```

Register the function in `main`. Add the call `check_research_skill()` after the call `check_researcher_agent()`.

- [ ] **Step 2: Run the check of the plugin to see it fail**

Run: `python tests/validate-plugin.py`

Expected: FAILED. The output names the tool `Skill`, the routing, and the script `reply.py`.

- [ ] **Step 3: Write the skill**

Replace the file `aisdlc/skills/research/SKILL.md` with the file below. The file keeps the front matter, the purpose, the contract, the steps, the artifact, and the reply.

```markdown
---
name: research
description: Collect the facts about the current system. Runs the agent researcher.
argument-hint: "<TASK-ID>"
---

# Research

This phase runs in a clean context. The agent does not know the goal of the feature.

## Purpose

Produce facts about the current system. Produce no opinions about the solution.

## The contract

Read `${CLAUDE_PLUGIN_ROOT}/docs/phase-contract.md`. It holds the task id, the gate, the red gate, and the reply format.

## Steps

1. Read `00-context.md` when the phase `enrich` ran. The file holds the description of the user. Read `00-enrich.md` when the phase `enrich` ran. Extract the questions about the current system. The contract holds the rule of the skipped phases.
2. Write `aisdlc/docs/tasks/<TASK-ID>/01-questions.md`. Keep only the questions about the current code.
3. Launch the agent `aisdlc:researcher`. Give it the questions, the domain, and the constraints. Give it the path `aisdlc/docs/tasks/<TASK-ID>/02-research.md`. Give it no target architecture. The agent holds the four stages and the rules of the exploration. It holds the sections of the report in its own instructions.
4. Read `02-research.md`. Check that every fact carries a `path:line` link. Check that every section of the contract holds a result.
5. Run `python ${CLAUDE_PLUGIN_ROOT}/scripts/validate-artifacts.py`. It checks the links.
6. Close the phase: `python ${CLAUDE_PLUGIN_ROOT}/scripts/advance-state.py <TASK-ID> research completed --actor <name> --arm-next`. The flag arms the next phase.
7. Start the next phase: run `python ${CLAUDE_PLUGIN_ROOT}/scripts/reply.py <TASK-ID>` and read the line `Next`. The line holds the command of the next phase of the routing. Call the tool `Skill` with that command. Stop when the line holds no phase. The routing ends at the phase `research` for the type `spike`.

## The artifact

The artifact `01-questions.md` holds the section `## Questions`.

The artifact `02-research.md` holds these sections: `## Executive summary`, `## Repository map`, `## Conventions`, `## End-to-end trace`, `## Facts`, `## Constraints`, `## Risks`.

## Rules

- The researcher must not recommend a solution.
- The live code wins over the wiki. Record the difference as a task.
- The researcher must not copy the degraded patterns of the code. It reports them.
- The artifact holds the sections of the contract.
- The phase starts the next phase of the routing by itself. The routing leaves out the phases that the task does not need.
- Skip the phases that the routing marks as skipped.

## Reply

The contract in `docs/phase-contract.md` holds the format of the reply. Run `python ${CLAUDE_PLUGIN_ROOT}/scripts/reply.py <TASK-ID>` and paste the two lines of the output.
```

- [ ] **Step 4: Run the check of the plugin to see it pass**

Run: `python tests/validate-plugin.py`

Expected: `validate-plugin: OK`

- [ ] **Step 5: Write the case of the next phase of the routing**

In `tests/test-reply.py`, add the case below the function `check_footer_of_new_task`. The task runs the phase `research`. Its routing skips the phase `design`.

```python
def check_footer_after_research():
    """Check TC-06. The footer names the next phase of the routing after the research."""
    errors = []
    path = aisdlc.TASKS_DIR / TASK / "state.json"
    state = json.loads(path.read_text(encoding="utf-8"))
    state["routing"]["phases"] = [
        "enrich",
        "research",
        "qa-plan",
        "plan",
        "implement",
        "verify",
    ]
    state["routing"]["skipped_phases"] = ["design"]
    for name in aisdlc.PHASES:
        state["phases"][name]["status"] = "pending"
        state["phases"][name]["approved_by"] = None
    for name in ["route", "enrich"]:
        state["phases"][name]["status"] = "approved"
    state["current_phase"] = "enrich"
    path.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    code, out, err = run_script(
        "advance-state.py",
        [TASK, "research", "completed", "--actor", "test", "--arm-next"],
    )
    if code != 0:
        return [f"TC-06: the script advance-state failed ({err.strip()})"]

    lines = footer()
    expected = ["Phase: qa-plan — queued", "Next: /aisdlc:qa-plan TASK-001"]
    if lines != expected:
        errors.append(f"TC-06: the footer holds {lines}. The test expects {expected}")
    return errors
```

Register the case in the list of `runner.run` inside `main`. Add the name `check_footer_after_research` after `check_footer_of_new_task`. Change the constant `CASES = 5` to `CASES = 6`.

- [ ] **Step 6: Run the test of the reply**

Run: `python tests/test-reply.py`

Expected: `test-reply: OK (6 cases)`

The case pins the behaviour that already exists. It fails when the handover names a fixed phase. The routing of the task skips the phase `design`. The line `Next` must name the phase `qa-plan`.

- [ ] **Step 7: Commit**

```bash
git add aisdlc/skills/research/SKILL.md tests/validate-plugin.py tests/test-reply.py
git commit -m "Start the next phase of the routing after the research phase" -m "Co-Authored-By: Claude Code <noreply@anthropic.com>"
```

### Task 5: The whole check of the repository

**Files:**
- No change.

**Interfaces:**
- Consumes: the changes of the tasks 1 to 4.
- Produces: a green run of every check of the CI.

- [ ] **Step 1: Run every validator of the framework**

Run:

```bash
python aisdlc/scripts/validate-state.py
python aisdlc/scripts/validate-artifacts.py
python aisdlc/scripts/validate-traceability.py
python aisdlc/scripts/validate-phase-graph.py
```

Expected: every script prints OK, or prints that it found no task. The validator of the artifacts fails while the local tasks hold the old format. Step 7 of the task 1 covers this case.

- [ ] **Step 2: Run every test of the repository**

Run: `bash tests/pre-commit.sh`

Expected: the script exits with the code 0 and prints no error.

- [ ] **Step 3: Run the check of the plugin**

Run: `python tests/validate-plugin.py`

Expected: `validate-plugin: OK`

- [ ] **Step 4: Report the result to the user**

Report the output of the scripts. Report the state of the local tasks. Do not commit the local tasks. They are gitignored.
