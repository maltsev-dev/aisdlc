# Audit: the AISDLC framework

**Date:** 2026-12-06
**Scope:** the whole repository of the framework. Every file under `.claude/`, `docs/`, and `.github/`.
**Method:** read the files as text. Compare the design with the official documentation of Claude Code and with the CRISPY pattern. Run the checks of the framework.

**Sources:**

1. ZenML, "Evolving AI Coding Agent Workflows: From Research-Plan-Implement to CRISPY".
2. Claude Code documentation: skills, subagents, hooks.
3. The two source documents of the repository: `agentic-development-notes (1).md` and `coding standarts_1.md`.

The audit is a heuristic. It does not prove the absence of a defect.

## 1. The security audit

| Check | Result |
|---|---|
| The scripts open a network connection | No. The scan found no `urllib`, `requests`, `socket`, or URL. |
| The scripts read a credential or an environment variable | No. The scan found no `os.environ`, no `getenv`, and no `.env`. |
| The scripts delete a file | No. The scan found no `rmtree`, no `unlink`, and no `remove`. |
| The scripts write outside the task directories | No. Only `advance-state.py` and `route-task.py` write. They write `state.json` of one task. |
| The hooks run a command of the repository | No. The hooks run `git diff --check`, `git rev-parse`, and the validators. |
| The dependencies | The scripts use the standard library only. The repository has no package manifest. |
| The repo-local agent configuration | The audit read `.claude/settings.json`, the skills, the agents, the hooks, and the scripts. The user asked for the framework. |
| The prompt injection in the content | The artifact content is data. No artifact holds an instruction to the agent. |
| The CI | The workflow runs the validators. It holds no secret and no deployment step. |

**Result:** no finding. The framework holds no suspicious script, dependency, or configuration.

## 2. The compliance with the CRISPY pattern

| Principle of the article | Where the framework applies it | Result |
|---|---|---|
| Context: the questions come first and stay apart from the research | `01-questions.md` and `02-research.md` are two files. The researcher receives the questions only. | pass |
| Research: a fresh context that holds facts, not opinions | The agent `researcher` runs in its own context. The validator rejects the proposal words in the facts. | pass |
| Iterate: a design of about 200 lines | The skill `/aisdlc:design` sets the target. The validator checks the sections. | pass |
| Structure: a vertical outline of about two pages with the test checkpoints | `05-outline.md`. The validator requires the section `## Checkpoints`. The plan uses the vertical slices. | pass |
| Plan: the tactical plan comes from the reviewed design and outline | The skill `/aisdlc:plan` reads both artifacts. The validator checks the graph. | pass |
| sYnthesize: the work tree | The task directory and the state file. | pass |
| Implement: the code and the pull request slices | The agent `implementer` runs in a worktree. One step yields one commit slice. | pass |
| Use the control flow for the control flow | The state machine, the validators, and the phase gate decide the transitions. | pass |
| Keep the prompt under 40 instructions | Every skill holds 8 to 12 instructions. Every agent holds 8 to 12. | pass |
| Keep the stage in its own context | The researcher, the qa-planner, and the implementer run apart. The context section of `AGENTS.md` sets the rule for the main window. | pass |
| Keep the decision in a Markdown artifact | The front-matter contract. The phase reads the artifact, not the chat. | pass |
| Confirm the design before the tactical work | The user approves the design. The user reviews the outline. The user approves the plan. | pass |
| The code owner accepts the design before the implementation | The skill `/aisdlc:implement` holds the rule. The map of the domains sets the Core class. | pass |
| The owner reads the production code | The review routing and the git rules. | pass |
| The research must stay blind | The validator rejects the proposal words. The agent has no design. | pass |
| No horizontal plans | The rule of the skill `/aisdlc:plan`. The step size stays under 400 lines. | pass |
| No context bloat | The context section of `AGENTS.md`. The framework never compacts. | pass |
| No copy of the degraded patterns | The rule of the skill `/aisdlc:research`. | pass |

**Result:** the framework covers every principle of the article. Three defects were found and fixed during the audit.

## 3. The defects that the audit found

| Id | Defect | Fix |
|---|---|---|
| DEF-001 | The hooks read the file path from the variable `CLAUDE_FILE_PATHS`. The official contract gives the path as JSON on stdin. The path also carries a space on Windows, so the variable split the argument. | The hooks read the JSON on stdin. The path sits in `tool_input.file_path`. |
| DEF-002 | The guard of the protected paths never blocked anything. The heredoc gave the script to the interpreter on stdin, so the JSON never arrived. The path match also failed on the Windows separators. | The script `protect-paths.py` holds the check. It matches the path segments, so it holds for the slash and the backslash. |
| DEF-003 | The skill `/aisdlc:qa-plan` ran in a fork and launched the agent. The fork ran without the special agent. | The skill holds no fork. It launches the agent `aisdlc:qa-planner`. The agent writes the artifact in its own context. |

**Result:** the three defects are fixed. The checks pass.

## 4. The remaining gaps

| Gap | Impact | Note |
|---|---|---|
| The judge has no calibration set | The accuracy of the judge is unmeasured. The false findings cost the trust of the team. | The user decides the effort. |
| The rule of the invalidation after a change of an approved artifact stays open | A stale QA plan can stay approved after a change of the design. | The state file holds the field `content_hash`. The script does not use it yet. |
| The framework holds no deterministic architecture test | The rules ARCH-001 and ARCH-002 rest on the judge alone. | The tools are ArchUnit, dependency-cruiser, and import-linter. |
| The guard of the shell reads the form of the command, not the run of the command | A command that builds the path at run time passes the guard. The forms that the guard reads sit in the constant `WRITE_PATTERN` and in the patterns of the file `protect-paths.py`. The rule of `AGENTS.md` asks the user for the authorization. | The user reviews the diff of a protected path. |
| The phases of the main window share one context | The `enrich`, the `design`, and the `plan` phases run in the main window. The user answers there. | The context section asks for a new session at the boundary of the large stages. |

## 5. The checks of the repository

| Command | Result |
|---|---|
| `python aisdlc/scripts/validate-state.py` | OK, 2 tasks |
| `python aisdlc/scripts/validate-artifacts.py` | OK, 2 tasks |
| `python aisdlc/scripts/validate-traceability.py` | OK, 2 tasks |
| `python aisdlc/scripts/validate-phase-graph.py` | OK, 2 tasks |
| `python aisdlc/scripts/test-router.py` | OK, 7 cases |
| `bash -n aisdlc/hooks/*.sh` | OK, 3 scripts |
| `bash aisdlc/hooks/phase-gate.sh protect` with a protected path | exit 2 |
| `bash aisdlc/hooks/phase-gate.sh protect` with a normal path | exit 0 |

## 6. The conclusion

The framework holds no security finding. It covers every principle of the CRISPY pattern. The three defects that the audit found are fixed. The five gaps stay open and need a decision from the user.
