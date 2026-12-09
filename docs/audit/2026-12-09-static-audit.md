# Audit: the static analysis of the AISDLC framework

**Date:** 2026-12-09
**Scope:** the whole plugin and the whole repository of the framework. Every file under `aisdlc/`, `tests/`, `docs/`, and `.github/`.
**Method:** static analysis only. The audit read the code, the documents, the skills, the agents, the templates, and the tests. The audit ran no script of the plugin. Every finding was read a second time in the code before the audit wrote it down.

**Baseline:** the commit `63bdcfd` on the branch `main`. The version of the plugin is `0.11.2`.

The audit is heuristic. It does not prove the absence of a defect. The file holds the audit of the date in its name.

## 1. The verdict

The framework holds the shape of its promise. The state machine is strict, the artifacts carry the decisions, the phases run apart, and the deterministic layer checks the structure. The path resolution, the atomic write, the lock, and the templates are sound.

The central promise does not hold. **The agent can close every human gate without the user.** The status `completed` bypasses the approval rule of every phase, the count of the open findings, and the whole check of the approval chain. The pipeline that must catch it holds no check at all, because the four validators of the CI find no task and always pass.

The audit found one critical defect, thirteen major defects, twenty-nine defects of the second order, twenty wording defects that change the work of an agent, and twenty-two gaps in the tests. The audit found no defect that lets an agent forge the record of the approval without a trace in the journal.

| Area | Verdict |
|---|---|
| The human gate | **Broken.** The status `completed` closes any phase. `DEF-01` |
| The approval chain | Sound on the path of the status `approved`. The request, the confirmation, and the journal close the loop. |
| The count of the open findings | Broken. The rule runs only for the status `approved`. `DEF-01` |
| The state machine and the rule of the transition | Mostly sound. The script is the only path that changes a status. Two commands skip the lock. `DEF-11` |
| The red gate | Broken. The documented reset does not reset the counter, and the return to the phase `implement` never happens. `DEF-02`, `DEF-03` |
| The log of the implementation | Broken. The agent writes the hash of the commit, the script reads the status of the step. `DEF-04` |
| The sync of the branch | Broken. The command merges into the wrong branch and reports a success. `DEF-05` |
| The shell guard | Over-broad. The guard blocks the paths of the user, not only the paths of the plugin. `DEF-06` |
| The router | Weak. The classifier matches substrings and misreads many requests. `DEF-07` |
| The pipeline | Hollow. The four validators of the CI find no task and always pass. `DEF-10` |
| The path resolution and the atomic write | Sound. The scripts find the project at runtime and work from any directory. |
| The injection and the paths | Sound. No call of the code holds `shell=True`, `os.system`, or `eval`. One path traversal holds in the id of the task. `DEF-24` |
| The tests | Strong on the approval chain. Thin on the rules of the transition, on the guard of the content, and on the wiring of the hooks. |
| The documents | Mostly in sync. The drift sits in the tables of the router, in the matrix of the gates, in the paths of the role files, and in the counts. `DEF-13`, `DEF-33`, `DEF-34` |
| The wording | The style holds: no semicolon in the prose, no long sentence in the machine output. The contract breaks where two files describe one rule. `W-01` to `W-18` |

### The state of the findings after the fixes

The work landed on the branch `main` in the commits below. Two sessions worked in the same working directory. The commits of the second session hold the harness of the mutation testing and the rule of the human gate.

| Commit | What it holds |
|---|---|
| `f4e70d2` | The harness of the mutation testing. The rule of the human gate. The check of the state against the schema. |
| `9c5a3e3` | The paths around the human gate and the flow of the task: `DEF-01`, `DEF-02`, `DEF-03`, `DEF-04`, `DEF-05`, `DEF-07`, `DEF-08`, `DEF-09`, `DEF-11`, `DEF-12`, `DEF-13`, `DEF-15`, `DEF-16`, `DEF-19`, `DEF-24`, `DEF-25`, `DEF-26`, `DEF-31`, `DEF-32`, `DEF-43` |
| `6848a72` | The wording of the phases and the drift of the documents: `W-01` to `W-13`, `W-19`, `W-20`, `DEF-04`, `DEF-14`, `DEF-21`, `DEF-33` |
| `c3abd17` | The scope of the guard and the rules of the project: `DEF-06`, `DEF-24`, `DEF-27`, `DEF-28`, `DEF-29`, `DEF-40` |
| `08a6c00` | The check of the state against the schema and the last drift: `DEF-17`, `DEF-22`, `DEF-34`, `DEF-35`, `DEF-36`, `DEF-38`, `DEF-39`, `DEF-41`, `DEF-42`, `W-15`, `W-17`, `W-18` |

The findings that stay open:

| Id | Why it stays open |
|---|---|
| `DEF-10` | The job of the pipeline runs the four validators over the tasks of the repository. The repository holds no task, so the job reads nothing. The suite `test-validators` reads a task of a temporary project and covers the validators. The job of the pipeline must build that task. |
| `DEF-20` | The agents `aisdlc:architect` and `aisdlc:planner` stay in the plugin. No skill launches them. The documents name the skill as the writer of the artifacts. The owner decides to launch them or to remove them. |
| `DEF-23` | The function `sync_artifacts` writes the status `approved` into the front matter of every terminal status. The status `skipped` reaches the function only for a phase that the routing leaves out. The router deletes the artifact of that phase, so the function writes nothing. |
| `DEF-16` | The list of the words of the proposal stays strict. The rule of the framework bans the words in every section of the research artifact. The researcher writes in the present tense. |

## 2. The critical defect

### DEF-01 The status `completed` closes any phase without the user

**Severity:** critical. **Files:** `aisdlc/scripts/advance-state.py:110`, `aisdlc/scripts/advance-state.py:63`, `aisdlc/scripts/transition.py:121`, `aisdlc/scripts/transition.py:52`, `aisdlc/scripts/validate-state.py:116`.

The rule of the approval runs only for the status `approved`:

```python
if status == "approved":
    reason = approval_reason(task_dir, phase, record)
```

The script accepts every status of `aisdlc.STATUSES` for every phase. The function `apply_phase_status` writes the status `completed` into the state with no request, no confirmation, and no approver.

Every other check of the chain agrees with the bypass:

| The check | What it sees |
|---|---|
| `aisdlc/scripts/advance-state.py:63` | The function `sync_artifacts` writes the status `approved` into the front matter, because the status `completed` belongs to `TERMINAL_STATUSES`. The artifact claims the approval of the user. |
| `aisdlc/scripts/transition.py:79` | The function `check_written_state` skips every phase whose status is not `approved`. |
| `aisdlc/scripts/validate-state.py:116` | The function `check_approvals` skips every phase whose status is not `approved`. |
| `aisdlc/hooks/protect-paths.py:367` | The hook asks the user only when the command holds the word `approved`. |
| `aisdlc/scripts/transition.py:52` | The count of the open findings of the review lives in the function `approval_reason`. It runs only for the status `approved`. |

The skills state the intended map: the phases `route`, `enrich`, `design`, `plan`, and `verify` close with the status `approved`, and the phases `research`, `qa-plan`, and `implement` close with the status `completed`. The code accepts both statuses everywhere.

**The failure:** the agent runs `python aisdlc/scripts/advance-state.py TASK-001 design completed --actor agent --arm-next`. The hook never asks the user. The design phase holds the status `completed`. The file `03-design.md` holds the status `approved` in its front matter. All four validators pass. The gate of the phase `qa-plan` accepts the phase `design` as a predecessor, because the function `check_transition` accepts the statuses `approved`, `completed`, and `skipped`. The task moves forward with no human gate.

The same trick closes the phase `verify` while the review holds open findings, because the rule of the findings runs only for the status `approved`. The trick also closes the phase `implement` before the first step, so the phase `verify` reviews an empty diff.

**The fix:** the module `aisdlc` must hold the map of the phases that need the user, for example `HUMAN_PHASES = ["route", "enrich", "design", "plan", "verify"]`. The function `apply_phase_status` must refuse any terminal status other than `approved` for those phases. The rule of the open findings must move out of the function `approval_reason` and run for every terminal status of the phase `verify`. The phase `implement` must close only when the log of the steps holds every step with the status `done`.

**The state of the fix at the time of the audit.** The working tree of the machine holds an uncommitted fix that closes the main path. The module `aisdlc` holds the list `HUMAN_GATE_PHASES = ["enrich", "design", "plan", "verify"]` and the function `human_gate`. The module `transition` refuses the status `completed` for a phase of that list, and the function `check_written_state` refuses a state that holds the status `completed` for such a phase. The fix leaves the status `skipped` open. `DEF-43`.

## 3. The major defects

### DEF-02 The counter of the attempts never returns to zero

**Severity:** major. **Files:** `aisdlc/scripts/transition.py:129`, `aisdlc/scripts/advance-state.py:156`, `aisdlc/docs/gates.md:130`.

The counter `attempts` rises by one on every transition to `review_required`. No code path lowers it. The status `in_progress` keeps the value of the counter, because the function `apply_phase_status` changes the counter only for the status `review_required`.

The document names the reset: "The user resets the counter with `advance-state.py <TASK-ID> <PHASE> in_progress --actor <name>`" (`aisdlc/docs/gates.md:130`). The command changes the status and leaves the counter at three.

**The failure:** the gate rejects the artifact of a phase three times. The user runs the documented reset. The agent fixes the artifact and runs the check again. The script refuses the record: "the phase 'design' has 4 attempts. The user must decide." The phase stays in `review_required`. The only way out is a manual edit of `state.json`, which breaks the rule of the approval.

**The fix:** the function `apply_phase_status` must set the counter to zero when the phase leaves `review_required` for `in_progress`.

### DEF-03 The return to the phase `implement` never happens

**Severity:** major. **Files:** `aisdlc/skills/verify/SKILL.md:29`, `aisdlc/scripts/task.py:147`, `aisdlc/scripts/aisdlc.py:424`.

The phase `verify` records the open findings with `advance-state.py <TASK-ID> verify review_required` and without the flag `--arm-next`. The function `apply_phase_status` leaves the field `current_phase` at `verify`. The function `next_command` returns the command of the current phase when its status is `queued` or `review_required`. The script `reply.py` prints that command.

The function `return_phase` names the phase that must redo the work (`aisdlc/scripts/aisdlc.py:424`). No script calls it.

**The failure:** the review holds an open finding. The footer of the reply reads "Next: /aisdlc:verify TASK-001". The contract tells the agent to paste the footer and never to write it by hand (`aisdlc/docs/phase-contract.md:121`). The agent runs the phase `verify` again. The gate of the phase `verify` passes, because the phase `verify` is the current phase and its predecessors hold the status `completed`. The reviewers repeat the same findings. The counter of the attempts rises. The task reaches the limit of `DEF-02` and locks. The phase `implement` never receives the status `queued`.

**The fix:** the script `reply.py` and the function `next_command` must name the phase that holds `review_required` before the current one, using the function `return_phase`. The phase `verify` must set the phase `implement` to `queued` when it records the attempt.

### DEF-04 The agent of the implementation and the script read the row of the step differently

**Severity:** major. **Files:** `aisdlc/agents/implementer.md:47`, `aisdlc/skills/implement/SKILL.md:34`, `aisdlc/scripts/task.py:78`.

The agent writes the hash of the commit in the section `## Steps`: "Write the hash of the commit in the section `## Steps`. The cell holds the hash." The skill of the phase tells the parent to write the status of the step: "A cell of the row holds the status. The status is `done` when the step passes. The script `task.py` reads the rows of that section to find the next step."

The function `current_step` accepts a row only when a cell holds `done`, `complete`, or `completed`.

**The failure:** the row ends up as `| S1 | 4f2a1c9 |`. The function `current_step` reports the step `S1` as unfinished. The footer names the step `S1` again. The agent implements the same step on every pass. The task never reaches the last step.

**The fix:** the agent must write the row `| <STEP-ID> | done | <the hash> |`. The two documents must hold one form of the row.

### DEF-05 The command `sync` merges the trunk into the wrong branch

**Severity:** major. **Files:** `aisdlc/scripts/worktree.py:255`, `aisdlc/scripts/worktree.py:293`, `aisdlc/skills/verify/SKILL.md:29`.

The function `sync` runs `git merge --no-edit <trunk>` in the root working directory. It never checks out the branch of the task. The design states the intent: "merges the trunk into the branch of the task in the root" (`docs/design/2026-12-08-task-branch-and-phase-advance.md:134`). The function `prepare` holds the opposite guard: it refuses to run when the root holds the trunk. The function `sync` holds no such guard.

**The failure:** the root holds `main`. The branch of the task lags behind the trunk. The command merges `main` into `main`, reads "Already up to date", and prints "the branch of the task holds the trunk 'main'". The branch of the task never moved. The gate of the phase `verify` reports the same blocker. The agent repeats the command, and every report claims a success.

**The fix:** the function `sync` must refuse to run when the root holds a branch that is not the branch of the task, in the same way as the function `prepare`.

### DEF-06 The shell guard blocks the paths of the user

**Severity:** major. **Files:** `aisdlc/hooks/protect-paths.py:556`, `aisdlc/hooks/protect-paths.py:159`, `aisdlc/hooks/protect-paths.py:588`.

The hook builds the patterns of the components of the plugin without an anchor and applies them to the absolute path of every target of a shell command:

```python
components = to_patterns(PLUGIN_PROTECTED, anchored=False)
```

The list holds `agents/`, `hooks/`, `profiles/`, `schemas/`, `scripts/`, `skills/`, and `templates/`. The function `to_patterns` compiles them as plain substrings. The function `writes_protected` searches them in the absolute path of the target.

The check of the tool `Write` and the tool `Edit` does not have this defect. It calls the function `is_plugin_protected`, which scopes the path to the root of the plugin. The two branches of the guard disagree. The rules of the project are unanchored too, so the file `~/.claude/settings.json` of the user matches the rule `.claude/settings.json` of the project.

**The failure:** the project of the user holds the folder `scripts/`. The agent runs `cat > src/scripts/deploy.sh`. The resolved path holds the substring `scripts/`. The guard refuses the command with the code 2. The rule of the security model names the folders of the plugin, not the folders of the user (`aisdlc/docs/architecture/security-model.md:41`).

**The fix:** the guard must scope the patterns of the components to the root of the plugin, and the rules of the project must be anchored at the root of the project.

### DEF-07 The router classifies a request by substring

**Severity:** major. **Files:** `aisdlc/scripts/route-task.py:28`, `aisdlc/scripts/route-task.py:55`, `aisdlc/profiles/chore.json`, `aisdlc/profiles/bugfix.json`.

The function `hits` counts the keywords that the text holds as a substring. The lists hold short words: `fix` in the type `bugfix`, `ci` in the type `chore`, `add` in the type `feature`, `test` in the type `tests`, `comment` in the type `docs`, `options` in the type `spike`.

**The failure:** the request "add an explicit decision to the parser" holds the keyword `ci` inside the word `explicit` and inside the word `decision`. The type `chore` counts two hits, the type `feature` counts one, and the router returns the type `chore`. The request "fix the prefix of the identifier" holds the keyword `fix` inside the word `prefix`.

The type and the size decide the list of the phases. A wrong list skips a phase that the task needs, or runs a phase that the task does not need. The user confirms the decision in the phase `route`, so the defect costs one round trip with the user.

**The fix:** the router must match the keywords at the boundary of a word. The type `chore` must lose the keyword `ci`.

### DEF-08 The size `trivial` routes a task to the phase `implement` without a brief and without a plan

**Severity:** major. **Files:** `aisdlc/scripts/route-task.py:21`, `aisdlc/scripts/route-task.py:93`, `aisdlc/skills/route/SKILL.md:58`.

The list `SIZE_PHASES` holds `trivial` as `implement, verify`. The function `compute_phases` keeps the required phases of the profile only for the size `medium` and the size `large`. The task therefore runs the phase `implement` with no brief, no plan, and no step. The function `remove_templates` deletes the files of the phases that the routing skips, so the file `00-enrich.md` and the file `06-plan.md` no longer exist.

**The failure:** the request "fix a typo in the readme" holds the keyword `fix` and the keyword `typo`. The router returns the type `bugfix` and the size `trivial`. The phase `implement` starts with no step. The function `current_step` returns no step, so the command of the phase holds no step id. The agent of the implementation receives no criterion, no check command, and no file. The phase `verify` then reviews a diff against no requirement.

**The fix:** the size `trivial` must keep the phase `enrich` and the phase `plan`, or the framework must state that a task of that size runs outside the contract of the phases.

### DEF-09 A spike of the size `trivial` produces an empty routing

**Severity:** major. **Files:** `aisdlc/scripts/route-task.py:93`, `aisdlc/profiles/spike.json`.

The function `compute_phases` removes the phases that the profile skips and keeps the phases that the size demands. The profile `spike` skips `qa-plan`, `plan`, `implement`, and `verify`. The size `trivial` demands `implement` and `verify`. The two lists leave nothing.

**The failure:** the request "explore the options and compare them, one line of the summary" holds the keyword `options` and the keyword `one line`. The routing holds no phase. The gate blocks every phase with "the task waits for the router". The validator of the state fails the task with "the routing has no phase list". The task can never start.

**The fix:** the router must refuse the combination or fall back to the size `medium`.

### DEF-10 The four validators of the pipeline validate nothing

**Severity:** major. **Files:** `.github/workflows/ci.yml:22`, `aisdlc/scripts/aisdlc.py:231`, `.gitignore`.

The job of the pipeline runs `bash tests/run-checks.sh`, which runs the four validators. The folder `aisdlc/docs/tasks/` sits in the list of `.gitignore`, so a fresh checkout of the repository holds no task. The function `find_tasks` returns an empty list. Each validator prints "no task found" and returns the code 0.

**The failure:** a broken chain in a file `06-plan.md`, a drift of the front matter in a file `03-design.md`, a cycle in the graph of the steps, a dead link in the research: every one of them passes the pipeline of the framework. The deterministic layer of the gates holds no check in the repository that keeps it honest. The step of the drift of the traceability has the same defect: `git diff --exit-code -- aisdlc/docs/tasks` compares a path that holds no tracked file, so it always succeeds.

**The fix:** the job must build the fixture of the tests before it runs the validators, and it must fail the step when a validator reports no task.

### DEF-11 Two commands write the state without the lock

**Severity:** major. **Files:** `aisdlc/scripts/route-task.py:176`, `aisdlc/scripts/task.py:605`, `aisdlc/scripts/store.py:74`.

The script `advance-state.py` takes the lock of the task. The script `route-task.py` and the command `task.py branch` write the state without it. The function `write_text_atomic` always uses the same name of the temporary file, `state.json.tmp`.

**The failure:** the agent runs the router with the flag `--write` while another session approves a phase. Both scripts read the state, both write the same temporary file, and both call `os.replace`. The last writer wins, and the lost update drops the request of the approval, the entry of the journal, or the phases of the routing. The pipeline turns red with "the phase holds no request" for a phase that the user approved.

**The fix:** the function `write_routing` and the command `branch` must take the lock. The function `write_text_atomic` must use a name of the temporary file that holds the process id and a counter.

### DEF-12 The profile `refactor` never schedules the phase `qa-plan`

**Severity:** major. **Files:** `aisdlc/profiles/refactor.json:8`, `aisdlc/profiles/refactor.json:12`, `aisdlc/skills/route/SKILL.md:48`.

The list `required_phases` of the profile holds `research` and `design`. The list `SIZE_PHASES` holds no `qa-plan` for any size. A medium task of the type `refactor` therefore runs `enrich, research, design, plan, implement, verify` with no QA plan. The note of the profile for the phase `qa-plan` never prints, because the script prints a note only for a phase of the routing.

The documents promise the opposite: "refactor | with the design | The QA plan proves the behaviour." A refactoring ships with no scenario that proves the behaviour did not change.

**The fix:** the list must hold `qa-plan`, or the note and the row of the table must go.

## 4. The defects of the second order

| Id | Severity | The defect | The place |
|---|---|---|---|
| DEF-13 | major | The table of the types holds true for the size `medium` only. At the size `large` the function `compute_phases` drops the list `skipped_phases` of the profile, so a large bugfix gets the design, and a large task of the type `docs` or `chore` gets the design and the QA plan. At the sizes `small` and `trivial` the function drops the list `required_phases`, so a small feature loses the design and the QA plan, a small refactoring loses the research and the design, and a small spike loses the research and keeps only the phase `enrich`. The table of the types names no size. | `aisdlc/scripts/route-task.py:95`, `aisdlc/scripts/route-task.py:96`, `docs/ARCHITECTURE.md:94`, `README.md:97`, `aisdlc/skills/route/SKILL.md:45` |
| DEF-34 | minor | The matrix of the gates names two checks that no code implements. The row `route` → `enrich` promises the blocker "The map of the paths misses or holds the template marker", and the record ADR-0019 removed the map of the paths of the project. The row of the phase `implement` promises "The branch of the task moves to the branch of the agent", and the record ADR-0020 removed the model of the branch of the agent. | `aisdlc/docs/gates.md:24`, `aisdlc/docs/gates.md:93`, `aisdlc/docs/architecture/architecture-decisions.md:197`, `aisdlc/docs/architecture/architecture-decisions.md:215` |
| DEF-35 | minor | The phase contract tells the agent that the phases after the research wait for the user, while the skill of the research starts the next phase by itself. The contract sits in the context of every phase, so it contradicts the instruction of the phase. | `aisdlc/docs/phase-contract.md:111`, `aisdlc/skills/research/SKILL.md:27` |
| DEF-36 | minor | The topology of the phase `qa-plan` is stale in two documents. They say that the agent runs in a forked context. The skill says that the skill runs in the main window and that the agent writes the artifact in a clean context. | `AGENTS.md:218`, `docs/ARCHITECTURE.md:145`, `aisdlc/skills/qa-plan/SKILL.md:9` |
| DEF-37 | minor | The wrappers of the hooks are bash-only, and the contribution guide demands POSIX sh. The file holds both statements: the table says Bash, the rule says sh. The wrappers use `${BASH_SOURCE[0]}` and `set -euo pipefail`. | `CONTRIBUTING.md:65`, `CONTRIBUTING.md:22`, `aisdlc/hooks/phase-gate.sh:1` |
| DEF-38 | minor | The published audit of 2026-12-06 asserts that the scripts read no environment variable and that they delete no file. The code reads nine variables and deletes files. The README points the reader to that file for the open gaps and for the evidence. | `docs/audit/2026-12-06-audit.md:20`, `README.md:156` |
| DEF-39 | minor | The stated range of the instructions per skill drifted. The guide says that every skill holds 8 to 12 instructions. The skill `verify` holds 9 steps and 14 rules, and the skill `task` holds 11 steps and 8 rules. The range is the evidence of the principle of the prompt. | `AGENTS.md:230`, `docs/audit/2026-12-06-audit.md:43` |
| DEF-40 | minor | The canonical file of the principles of the plugin is not protected. The list of the components of the plugin holds no folder `docs/`, so the file `aisdlc/docs/architecture/engineering-principles.md` of the plugin stays editable by the agent in a project of the user. The default rule of the policy names the path relative to the project, so it protects the file of the target project. | `aisdlc/hooks/protect-paths.py:46`, `aisdlc/hooks/protect-paths.py:40` |
| DEF-41 | minor | The domain model puts the field `schema_version` inside the routing. The field is a root field of the state, and the schema of the routing forbids the unknown fields. The same table misses the fields `label`, `scores`, and `decided_at`, which the router writes. | `aisdlc/docs/architecture/domain-model.md:29`, `aisdlc/schemas/state.schema.json` |
| DEF-42 | minor | Four more pointers lead nowhere. The matrix of the gates names the path `aisdlc:hooks/skill-gate.py`, and no file holds that name. The list of the statuses of the overview misses `skipped`. The guide of the repository points to the README of the plugin for the description of the three rows of the status line, and that text is not there. The script of the pre-commit holds no installed hook, and the guide calls it a hook. The README of the plugin promises Python 3.9, while the project tests 3.12. | `aisdlc/docs/gates.md:19`, `aisdlc/docs/architecture/system-overview.md:74`, `AGENTS.md:312`, `AGENTS.md:264`, `aisdlc/README.md:33` |
| DEF-43 | major | The status `skipped` remains a second path around the human gate. The status belongs to `TERMINAL_STATUSES`, so the rule of the predecessors of the phase gate and of the script of the transition accept it. The script accepts the status for every phase. The function `sync_artifacts` writes the status `approved` into the front matter of the artifact, because the status belongs to the terminal statuses. The validator of the artifacts skips the phase entirely. The fix of `DEF-01` in the working tree blocks the status `completed` only. **The failure:** the agent runs `advance-state.py TASK-001 design skipped --actor agent`. The script accepts it. The gate of the phase `qa-plan` accepts the phase `design` as a predecessor. The task moves on with no design, no approval, and no user. The legitimate use of the status belongs to the router, which marks the phases that the routing leaves out (`aisdlc/scripts/route-task.py:154`). **The fix:** the script must refuse the status `skipped` for a phase that the routing of the task includes. The router keeps its right to mark the phases outside the routing. | `aisdlc/scripts/advance-state.py:110`, `aisdlc/scripts/aisdlc.py:131`, `aisdlc/scripts/advance-state.py:63`, `aisdlc/scripts/phase-gate.py:121`, `aisdlc/scripts/route-task.py:154` |
| DEF-14 | minor | The agent of the design hardcodes the line `Next: /aisdlc:qa-plan`, and the agent of the plan hardcodes the line `Next: /aisdlc:implement`. The gate refuses the call when the routing skips that phase. | `aisdlc/agents/architect.md:40`, `aisdlc/agents/planner.md:55` |
| DEF-15 | minor | A phase can close with an empty artifact. The check of the marker fails the file only when the phase wrote the body and kept the marker. The gate of the next phase catches the defect one step later. | `aisdlc/scripts/validate-artifacts.py:77`, `aisdlc/scripts/advance-state.py:193` |
| DEF-16 | minor | The check of the research rejects a legitimate fact. The list of the words has no context, so a fact that quotes the code of the repository fails the check. The rule of the sources also catches any backticked text that ends with a number, so `postgres:5432` becomes a dead link. | `aisdlc/scripts/validate-artifacts.py:139`, `aisdlc/scripts/validate-artifacts.py:170` |
| DEF-17 | minor | The schema of the state holds no force. The validator of the state checks the state field by field with its own lists. The script `tests/validate-plugin.py` checks the schema for two fields only. | `aisdlc/schemas/state.schema.json`, `aisdlc/scripts/validate-state.py:170` |
| DEF-18 | minor | The message of the gate names the command `task.py new --branch <name>`, which creates a second task instead of repairing the branch of the task that exists. | `aisdlc/scripts/phase-gate.py:67` |
| DEF-19 | minor | The command `new` records a branch that does not exist. The function `create_task` prints the error of the creation and continues. | `aisdlc/scripts/task.py:213` |
| DEF-20 | minor | Two of the seven agents are never launched. No skill calls the agent `aisdlc:architect` and no skill calls the agent `aisdlc:planner`. The document states the opposite. | `aisdlc/agents/architect.md`, `aisdlc/agents/planner.md`, `docs/ARCHITECTURE.md:232`, `AGENTS.md:33` |
| DEF-21 | minor | The description of the agent `code-reviewer` says "Writes the review report" while the body says that the parent writes the file. The agent holds the tool `Write`. | `aisdlc/agents/code-reviewer.md:3` |
| DEF-22 | minor | The script accepts any status on the phase that runs. The rule of the transition is skipped when the target equals the current phase, so the agent can put an approved phase back to `queued`. | `aisdlc/scripts/advance-state.py:165` |
| DEF-23 | minor | The front matter of a skipped phase claims an approval, because the status `skipped` belongs to `TERMINAL_STATUSES` and the function `sync_artifacts` maps every terminal status to `approved`. | `aisdlc/scripts/advance-state.py:63` |
| DEF-24 | minor | The id of the task is never validated. The scripts join the argument to the folder of the tasks without a check, although the schema of the state demands the pattern `^[A-Za-z0-9._-]+$` and the script `task.py` holds the pattern already. The argument `..` writes the state outside the folder of the tasks. | `aisdlc/scripts/advance-state.py:118`, `aisdlc/scripts/migrate-state.py:28`, `aisdlc/scripts/route-task.py:197`, `aisdlc/scripts/task.py:449`, `aisdlc/scripts/reply.py:41` |
| DEF-25 | minor | The two validators disagree on the file set of a phase. The fallback of the validator of the artifacts keeps the last file of the phase, so the sections of the file `00-context.md`, the file `01-questions.md`, and the file `05-outline.md` go unchecked when the state holds no key `artifacts`. | `aisdlc/scripts/validate-artifacts.py:43`, `aisdlc/scripts/phase-gate.py:137` |
| DEF-26 | minor | The title of the task goes into a slash command without quoting. A title with a quote or a line break breaks the command of the phase. | `aisdlc/scripts/task.py:124` |
| DEF-27 | minor | The confirmation of the approval is recorded even when the tool call failed. The function `confirm_approval` never reads the result of the call. | `aisdlc/hooks/protect-paths.py:439` |
| DEF-28 | minor | The guard reads the first folder named `tasks` of the path. A project that lives under a folder named `tasks` breaks the rule of the owner of the artifact. | `aisdlc/hooks/protect-paths.py:253` |
| DEF-29 | minor | The quick check writes the files `__pycache__` into the repository on every edit of a Python file. | `aisdlc/hooks/post-edit.py:25` |
| DEF-30 | minor | The check of the whitespace reports a wrong reason outside a git repository. The command `git diff --check` fails and the hook prints "the diff has whitespace errors". | `aisdlc/hooks/post-edit.py:63` |
| DEF-31 | minor | A malformed value of `AISDLC_WIDTH` kills the status line. The conversion of the variable raises a `ValueError` at the import of the module. | `aisdlc/scripts/statusline.py:36` |
| DEF-32 | minor | The wrappers of the hooks fail without a clear message. The variable `$1` is unbound when the name of the hook misses, and the search of the interpreter exits silently under `set -e`. | `aisdlc/hooks/run-hook.sh:21` |
| DEF-33 | minor | The drift of the documents. The paths of the role files hold no prefix `aisdlc/`. The matrix of the gates names the branch `task/<TASK-ID>`. The security model counts three hooks and names the shell wrappers, while the file `hooks.json` registers six entries across four scripts and calls them through the wrapper `run-hook.sh`; the script `task-status.py` is missing from the model. The skill of the route says that the router classifies an empty request, while the router refuses it with the code 2. The list of the specialization `backend` holds the keyword `api` twice. The inputs of the templates differ from the inputs of the state. The canonical file of the principles holds the same paragraph twice. The file `SECURITY.md` names the line `0.10.x` as the supported line while the release is `0.11.2`. | `aisdlc/docs/phase-contract.md:141`, `aisdlc/docs/gates.md:40`, `aisdlc/docs/architecture/security-model.md:31`, `aisdlc/hooks/hooks.json`, `aisdlc/skills/route/SKILL.md:27`, `aisdlc/profiles/feature.json:15`, `aisdlc/templates/03-design.md:4`, `aisdlc/docs/architecture/engineering-principles.md:5`, `SECURITY.md:9` |

## 5. The gaps of the tests

| Gap | Why it matters |
|---|---|
| The bypass of the human gate through the status `completed` has no test. | The defect `DEF-01` breaks the central promise. The suite must hold a case that closes the phase `design` with the status `completed` and expects the refusal. |
| The limit of three attempts has no test. | The defect `DEF-02` lives in that rule. The suite holds no case for the counter. |
| The reset of the counter has no test. | The command of the reset is the only way out of the red gate. |
| The return to the phase `implement` has no test. | The defect `DEF-03` lives in the footer and in the arming of the phase. |
| The row of the step of the implementation has no test. | The defect `DEF-04` lives in the difference between the text of the agent and the text of the skill. |
| The function `sync` on a root that holds the trunk has no test. | The defect `DEF-05` lives in that path. |
| The router with a keyword inside another word has no test. | The defect `DEF-07` lives in the classifier. |
| The router with the type `spike` and the size `trivial` has no test. | The defect `DEF-09` lives in that combination. |
| The guard that blocks an approval inside an artifact has no test. | The function `blocks_approval` refuses a write whose content holds `status: approved`. Every hook case of the suite sends a payload with a path only (`tests/test-phase-gate.py:284`). The agent can write `status: approved` into an artifact and the suite stays green. |
| The wiring of the hooks is never checked. | The check of the manifest of the plugin stops at the key `hooks` (`tests/validate-plugin.py:96`). A rename of an entry point stops the gate of every phase while the pipeline stays green. |
| The script of the checks does not fix the root of the project. | The script computes the root and uses it only to find the scripts (`tests/run-checks.sh:11`). It never sets `CLAUDE_PROJECT_DIR` and never changes the directory. A developer who runs it from another folder gets "OK" for the four validators while nothing of the framework was checked. |
| The fixture of the tests is a state of the version 1. | The function `build_state` writes no `schema_version` (`tests/fixture.py:336`). The state is the version 1, so the rule of the approval stays inactive in four suites. A defect that lets an approval pass without a request keeps those suites green. |
| No test runs the validator of the artifacts on a task that passes it. | The suite holds one run of that validator, and that run expects a failure (`tests/test-approval.py:728`). The fixture holds links to the files of the plugin, so the validator fails on the links when the root holds no copy of the plugin (`tests/fixture.py:115`). |
| No test runs the validator of the phase graph on a task that passes it. | The validator of the graph holds only the negative path in the suite. |
| The hooks `post-edit.py`, `task-status.py`, and the status line have no test. | The three components run on every event of the harness and never run in the suite. |
| The branch of the development mode is never exercised. | The suites that copy the repository leave the file `.claude/aisdlc-dev-mode` out on purpose. The rule that the file unlocks only the paths of the plugin has no case. |
| The temporary copies stay behind when a case raises. | The deletion of the copy sits at the end of the function `main` and not in a block `finally`. |
| The case of the marker of the template uses no realistic artifact. | The case injects the marker with `text.replace("---", "---\n<!-- aisdlc:template -->", 1)`. The first `---` of an artifact is the opening fence of the front matter, so the marker lands between the two fences and not in the body. The case proves that the marker is found in the whole file, not that the body holds it. |
| The interpreter of the checks is picked without a probe. | The expression `command -v python3 \|\| command -v python` takes the first name that exists. On Windows the name `python3` often resolves to the alias of the Microsoft Store. |
| Two cases hold the same identifier. | The cases `TC-41` of the file `tests/test-approval.py` name two different rules. The docstring of the file announces the range `TC-24 to TC-41` while the file holds the cases `TC-42` to `TC-46`. |
| The meta tests read the scripts as text. | The case `TC-36` asserts that the string `run-checks.sh` stands in the file of the pipeline. A job that calls the script under the condition `if: false` still passes. |
| The case `TC-10` of the CLI depends on the parents of the temporary folder. | The case removes `CLAUDE_PROJECT_DIR` and lets the script find the project from the working directory. A machine whose `TMPDIR` points inside a git repository makes the script write the layout of the task into that repository. |

The suite holds good tests of the approval chain: the request, the hash, the mode, the confirmation, the journal, the marker of the template, the count of the open findings, the used request, and the indirect command. The rule of the runner, which compares the number of the executed cases with the number of the declared cases, keeps the suites honest.

Two notes for the owner:

- The validators read every task under `aisdlc/docs/tasks/`. The result of `bash tests/run-checks.sh` therefore depends on the untracked tasks of the machine. The working tree of the machine that ran the audit holds the task `TASK-004`, and `AGENTS.md` states that the repository holds no task.
- The rule of the approval rests on the hash and the journal. A state that a forger writes by hand with a request of the mode `default`, a confirmation, and a hash that matches passes the validator of the state. The bypass suite covers the shapes that leave a trace, not this one. The security model already states that the framework gives the detection and not the prevention.

## 6. The edge cases

| The case | The result |
|---|---|
| The request holds no text. | The router returns the code 2 and writes nothing. The skill `route` describes a wrong classification instead. `DEF-33`. |
| The task holds no `routing`. | The gate blocks every phase. The validator fails the task. |
| The routing holds no phase. | The gate blocks every phase. The task never moves. `DEF-09` produces that state. |
| The phase `route` holds no artifact. | The approval works. The function `approval_reason` skips the check of the artifact when the phase holds none. |
| The artifact holds the marker of the template. | The gate of the next phase blocks. The script refuses the close only when the phase wrote the body and kept the marker. `DEF-15`. |
| The request of the approval holds a wrong hash. | The script refuses the status `approved`. |
| The request was already used. | The script refuses the status `approved`. |
| The mode leaves no user. | The hook denies the command. The script refuses the status `approved`. |
| The command of the approval fails. | The hook records the confirmation anyway. `DEF-27`. |
| The state file is broken. | The validators report the file. The gate blocks. |
| The repository holds no git. | The scripts skip the git checks. The cleanup reports that the project holds no repository. |
| The project holds no trunk branch. | The gate of the phase `verify` reports no blocker for the trunk. The cleanup reports the reason. |
| The task holds no branch. | The gate uses the name `task/<TASK-ID>`. The blocker names it. `DEF-18`. |
| The id of the task holds a separator. | The script writes outside the folder of the tasks. `DEF-24`. |
| The names hold spaces or non-ASCII characters. | The scripts pass the paths to the standard library or to `subprocess` as a list. No call of the code holds `shell=True`, `os.system`, or `eval`. |
| Two sessions write the same task. | The lock of the task holds for the scripts that take it. The router and the command `branch` do not take it. `DEF-11`. |
| A lock lives more than five minutes. | The lock is stale and gets removed. |

## 7. The wording

The rules of the STE100 hold the style of the corpus well. The defects sit in the places where two files describe one contract.

### 7.1 The mechanical counts

| Measure | The result |
|---|---|
| Sentences of more than 20 words | 30 across the corpus of the skills, the agents, the roles, and the two matrices |
| Sentences of more than 25 words | 14. Eight of them are the same generated tail of the file `Definition of done` of the canonical file `aisdlc/docs/architecture/engineering-principles.md:142`. The matrix of the gates holds three and the contract of the phase holds two. |
| Semicolons in the prose | 0 |
| Semicolons in the machine output | 1. The join of the reasons of the refusal at `aisdlc/scripts/transition.py:193`. |
| The plural marker `(s)` | 14 places, five of them in the report of the cleanup |
| Sentences of more than 20 words in the user-facing strings of the scripts | 0 |

### 7.2 The wording defects that change the work of the agent

| Id | The place | The defect |
|---|---|---|
| W-01 | `aisdlc/skills/task/SKILL.md:48` | The sentence "The picker holds four options" contradicts the sentence "One option per task" of the same file and the rule "The other tasks stay in the table of the step 4". The tool holds four options at most. An agent that trusts the number drops the tasks. |
| W-02 | `aisdlc/skills/task/SKILL.md:38` and `:51` | The path of an existing task ends with "Go to the step 11", and the step 11 starts the phase `route` of a new task. The path skips the step 10 and restarts the routing of a task that already holds a routing. The two pointers sit on the two ways into the skill: the argument of the step 5 and the answer of the picker of the step 6. |
| W-03 | `aisdlc/skills/task/SKILL.md:66` | "The tool offers the option `Other` for the name of the user" reads as the name of the user. The line above says that the user types the name of the branch. |
| W-04 | `aisdlc/skills/verify/SKILL.md:22` | One sentence names two commands and then says "The command returns the code 3". The codes differ. The same sentence gives the resolution of the conflict to "the agent `aisdlc:implementer`" without telling the agent to launch it, and it ends with a passive sentence that names no actor. |
| W-05 | `aisdlc/skills/verify/SKILL.md:28` | "Cover the commands, the cleanup, the findings, the requirement coverage, and the gaps" names a section `the gaps` that the artifact does not hold. The contract names the section `## Not covered`. |
| W-06 | `aisdlc/skills/verify/SKILL.md:36`, `:42`, `:43` | Three texts in one file define the set of the open findings in three ways: "The count holds the findings that block the approval", "The count of the open findings blocks the approval", and "The count holds the findings that nobody accepted". The writer of the count and the reader of the count can pick different sets. The contract of the phase and the matrix of the gates hold the first form. |
| W-07 | `aisdlc/skills/enrich/SKILL.md:44`, `aisdlc/skills/qa-plan/SKILL.md:31`, `aisdlc/agents/qa-planner.md:34`, `aisdlc/scripts/validate-traceability.py:144` | Four texts say that every criterion gets the literal id `REQ-001` or `AC-1`. The ids must run `REQ-001`, `REQ-002` and `AC-1`, `AC-2`. The message of the validator, which the agent reads to fix its own artifact, holds the wrong form. |
| W-08 | `aisdlc/skills/qa-plan/SKILL.md:31` and `aisdlc/agents/qa-planner.md:34` | The skill says that the criterion comes from "the table", the agent says that it comes from "the brief". The brief holds the criteria. |
| W-09 | `aisdlc/agents/arch-judge.md:29` and `aisdlc/agents/code-reviewer.md:30` | The two reviewers describe one finding with different fields. Both write into the section `## Findings` of the same artifact, and the parent writes the merged table. No file names the shape of the row. |
| W-10 | `aisdlc/agents/arch-judge.md:31` | The footer holds the placeholders of the phase under the review and of the next phase. The agent runs in the phase `design` and in the phase `verify`, and no caller names either placeholder. The agent cannot fill them. |
| W-11 | `aisdlc/skills/plan/SKILL.md:75` and `aisdlc/agents/planner.md:61` | The bound of the size of a step has two forms: "under 200 to 400 changed lines" and "under 400 changed lines". The first form is also a malformed range. |
| W-12 | `aisdlc/skills/verify/SKILL.md:45` | "A red gate blocks the release" names a step that the framework does not hold. The terminator is the merge of the branch of the task into the trunk. |
| W-13 | `aisdlc/skills/implement/SKILL.md:41` and `aisdlc/skills/design/SKILL.md:38` | The gate of the design has two actors and two verbs: "The owner of the changed code accepts the design" and "The user approves the design 100%". The role of the owner of the code appears nowhere else in the framework. |
| W-14 | `aisdlc/scripts/advance-state.py:160` and `aisdlc/scripts/phase-gate.py:114` | The two scripts print a different number of attempts for the same state. The script of the transition prints the stored count plus one, the gate prints the stored count. The user reads "3 attempts" from one command and "4 attempts" from the other. |
| W-15 | `aisdlc/scripts/transition.py:193` | The refusal joins its reasons with a semicolon into one run-on line that no parser can split. |
| W-16 | `aisdlc/scripts/cleanup.py:613` | The report puts the status in the place of the verb: "the step 'regression' skipped." |
| W-17 | `aisdlc/scripts/phase-gate.py:119` | The blocker ends with the fragment "The attempt 2 of 3." |
| W-18 | `aisdlc/docs/phase-contract.md:85` | The sentence holds five rules of the refusal in forty-nine words. The matrix of the gates holds the same five rules as a list. The two forms of one rule set differ. |
| W-19 | `aisdlc/skills/enrich/SKILL.md:33` and `aisdlc/docs/phase-contract.md:111` | The skill of the enrich says that the next phase "is usually `aisdlc:research`" and the contract says that the skill `enrich` starts the phase `research`. The sizes `small` and `trivial` hold no phase `research` (`DEF-08`, `DEF-13`). The word "usually" is an unbounded qualifier, and the contract states a flat rule that the router breaks. |
| W-20 | `aisdlc/skills/verify/SKILL.md:41` and `aisdlc/docs/gates.md:104` | "The reviewers report the blocking findings apart from the suggestions" reads both ways in English: as "other than" and as "separate from". The two agents write the same rule as "Separate the blocking findings from the suggestions". An agent that reads it as "excluding" drops every suggestion from the report. |

**The priority inside the set.** Nine of the items above can corrupt a decision of a gate, and they stand above the rest: `W-01` (the picker drops tasks), `W-04` (the wrong command and the wrong code), `W-05` (a section that the artifact does not hold), `W-06` (the set of the open findings), `W-07` (the literal id breaks the chain `REQ → AC → TC`), `W-14` (two scripts print two numbers for one state), `W-19` (a phase that the routing skipped), and `W-02` (a pointer that restarts the routing of a routed task). The matrix of the gates names the retired model of the branch of the agent (`DEF-34`), which is the ninth.

`W-14` and `DEF-02` are one defect in two places. The script `advance-state.py` prints the stored count plus one, and the gate prints the stored count. The fix of the counter in the module `transition` changes both print sites, so the two must land in one commit.

### 7.3 The terminology

| The concept | The forms | The risk |
|---|---|---|
| The approval | 21 forms over three verbs: `approve`, `accept`, `confirm` | The sharpest. The verb `accept` names the act of the user with a finding, the act of the owner with the design, and the noun `acceptance criteria` names the requirements of the brief. |
| The acceptance criterion | `acceptance criteria` names the requirements of the brief, and the same phrase names the criteria of the plan | The two objects carry the two id series `REQ-001` and `AC-1`. One phrase, two chains. |
| The transition | 13 forms over four verbs: `transition`, `move`, `close`, `arm` | The field is `routing.phases`, the flag is `--arm-next`, and the script is `advance-state.py`. |
| The review | The phase is `verify`, the artifact is `07-review.md`, the agents are `arch-judge` and `code-reviewer`, the status is `review_required`, and the noun is "the reviewers" | One concept, six names. |
| The gate | `gate`, `block`, `refuse`, `deny`, and the status `review_required` | The three verbs belong to three layers: the script refuses, the hook denies, and the gate blocks. The layers stay apart, so the ambiguity stays low. |
| The phase | `phase`, `stage` (the four stages of the researcher), `step` (the steps of the plan) | The split holds, but the words share a sentence in the skills of the research and the design. |
| The artifact | `artifact`, `file`, `document`, `result` | The matrix of the gates calls `00-context.md` an artifact, the contract calls it a file. |
| The missing | `miss`, `missing`, `absent`, `lacks` | The same condition carries four words inside the same files. |

## 8. The order of the work

1. `DEF-01` and `DEF-43`. The agent closes every human gate, with the status `completed` or with the status `skipped`. The promise of the framework does not hold until both defects are gone. The fix needs a case that fails before it.
2. `DEF-10`. The pipeline holds no check of the deterministic layer. Without it, no other fix stays fixed.
3. `DEF-02`, `DEF-03`, `DEF-04`. The task locks, the task loops, and the step never finishes.
4. `DEF-05`, `DEF-06`, `DEF-07`, `DEF-08`, `DEF-09`, `DEF-11`, `DEF-13`. The command reports a success that did not happen, the guard blocks the ordinary work of the user, the router picks the wrong phases for three of the four sizes, and the router and the branch command lose a write.
5. The gaps of the tests of the section 5. Each defect above needs a case that fails before the fix.
6. The defects of the second order and the drift of the documents.
