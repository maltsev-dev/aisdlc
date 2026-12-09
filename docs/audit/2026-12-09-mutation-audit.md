# Audit: the mutation testing of the AISDLC framework

**Date:** 2026-12-09
**Scope:** the plugin of the framework. Every file under `aisdlc/scripts/` and `aisdlc/hooks/`. The checks of the repository under `tests/`.
**Method:** mutation testing with a coverage-guided selection. The run changed one place of the source at a time and ran the checks of the repository against the change.
**Baseline:** the commit `63bdcfd` on the branch `main`. The version of the plugin is `0.11.2`.
**Harness:** the folder `AGENTIC/aisdlc-mutation` next to the repository. The harness sits outside the repository. It writes nothing into the framework.

This audit runs beside the audit of the static analysis of the same date. The static audit reads the code. This audit changes the code and watches the checks. The two audits meet on the same defects.

## 1. The verdict

The deterministic layer of the framework holds a good test suite. The suite killed 817 of the 1190 mutants that the harness made in the core of the plugin. The score is 68.7 percent. The other 373 mutants pass.

The gaps that the run found sit in four places.

- The human gate. The status `completed` closes a phase with no user, no request, and no confirmation. The run confirms it at runtime. The defect carries the name `DEF-01` in the static audit.
- The guards of the hooks. The function that refuses a write with an approval in it never runs in the suite. The function that lets the owner of a phase write its artifact never runs in the suite.
- The order of the phases. The script that changes the status of a phase does not check the order in any case. The gate does not block a phase whose predecessor failed in any case.
- The components that run on every event of the harness. The hook of the edit, the hook of the end, and the status line have no case at all.

The suite holds good tests of the chain of the approval. The chain works. The doors next to it do not.

The score of the file that holds the contract of the framework is the highest. The score of the file that holds the guard of the paths is the lowest.

## 2. The method

### 2.1 The operators

The harness parses the source into an abstract syntax tree. It changes one node at a time and prints the file again. The run uses nine operators.

| The operator | The change |
|---|---|
| `cmp` | The comparison changes. `==` becomes `!=`. `<` becomes `<=`. `in` becomes `not in`. |
| `bool` | The constant `True` becomes `False`. |
| `not` | The operator `not` is removed. |
| `num` | The number changes by one. |
| `ret_none` | The function returns no value. |
| `if_pass` | The body of the branch is skipped. |
| `cond_true` | The condition of the branch is always true. |
| `str_cmp` | The string of a comparison becomes empty. |
| `default_none` | The default of an argument becomes `None`. |

The run of the report keeps eight operators. It leaves out `num`. The change of a number rarely changes the rule of the framework. The report names the limit.

### 2.2 The selection of the mutants

The harness measures the lines that every check executes. The tracer records the line of every file of the plugin that a process runs. The tracer also records the copies of the plugin that the checks make in their own temporary folders.

The harness keeps only the mutants that stand on a line that some check executed. A mutant on a line that no check runs shows a gap of the coverage. The report of the coverage names that gap. The mutation score does not count it.

### 2.3 The selection of the checks

A check that never runs the line of a mutant cannot see the change. The harness gives every mutant the checks that ran its line. The harness runs the cheapest check first.

### 2.4 The two passes

The first pass gives every mutant its cheapest check. The second pass gives every check that ran the line to every mutant of the first pass that survived. A mutant that survives both passes survives every check that ran its line.

The second pass matters. The first pass lets one check look at a mutant. The second pass lets every check that ran the line look at it.

## 3. The coverage

The table holds the statements of the abstract syntax tree. The count leaves out the docstrings.

| The file | The covered statements | The statements | The share |
|---|---|---|---|
| `aisdlc/hooks/task-status.py` | 0 | 15 | 0.0% |
| `aisdlc/hooks/post-edit.py` | 0 | 66 | 0.0% |
| `aisdlc/scripts/statusline.py` | 0 | 255 | 0.0% |
| `aisdlc/scripts/task.py` | 357 | 548 | 65.1% |
| `aisdlc/scripts/phase-gate.py` | 105 | 143 | 73.4% |
| `aisdlc/scripts/cleanup.py` | 241 | 326 | 73.9% |
| `aisdlc/scripts/worktree.py` | 154 | 208 | 74.0% |
| `aisdlc/hooks/protect-paths.py` | 260 | 339 | 76.7% |
| `aisdlc/scripts/store.py` | 37 | 48 | 77.1% |
| `aisdlc/scripts/validate-state.py` | 124 | 160 | 77.5% |
| `aisdlc/scripts/session.py` | 84 | 108 | 77.8% |
| `aisdlc/scripts/advance-state.py` | 112 | 143 | 78.3% |
| `aisdlc/scripts/migrate-state.py` | 33 | 42 | 78.6% |
| `aisdlc/hooks/skill-gate.py` | 38 | 48 | 79.2% |
| `aisdlc/scripts/aisdlc.py` | 224 | 277 | 80.9% |
| `aisdlc/scripts/validate-phase-graph.py` | 110 | 133 | 82.7% |
| `aisdlc/scripts/reply.py` | 25 | 29 | 86.2% |
| `aisdlc/scripts/transition.py` | 88 | 98 | 89.8% |
| `aisdlc/scripts/validate-artifacts.py` | 132 | 143 | 92.3% |
| `aisdlc/scripts/route-task.py` | 133 | 143 | 93.0% |
| `aisdlc/scripts/validate-traceability.py` | 164 | 176 | 93.2% |
| **The whole plugin** | **2421** | **3448** | **70.2%** |

## 4. The functions that no check runs

The table holds the functions of the plugin that no check calls. The line names the place of the function.

| The file | The function | The rule that it holds |
|---|---|---|
| `aisdlc/hooks/protect-paths.py` | `blocks_approval` | The agent never writes an approval into an artifact. |
| `aisdlc/hooks/protect-paths.py` | `owner_phase` | The phase that owns an artifact may write it. |
| `aisdlc/hooks/post-edit.py` | every function | The quick checks after an edit. |
| `aisdlc/hooks/task-status.py` | `main` | The task of the session at the end of a turn. |
| `aisdlc/scripts/statusline.py` | every function | The status line of the harness. |
| `aisdlc/scripts/aisdlc.py` | `parse_list` | The list of the front matter. |
| `aisdlc/scripts/aisdlc.py` | `phase_index` | The place of a phase in the order. |
| `aisdlc/scripts/aisdlc.py` | `attempts_of` | The number of the attempts of a phase. |
| `aisdlc/scripts/aisdlc.py` | `return_phase` | The phase that must change when the gate is red. |
| `aisdlc/scripts/aisdlc.py` | `artifact_required` | The artifact of a phase must exist. |
| `aisdlc/scripts/store.py` | `_is_stale` | A lock that lives more than five minutes is stale. |
| `aisdlc/scripts/session.py` | `prune_bindings` | The bindings of the old sessions go away. |
| `aisdlc/scripts/cleanup.py` | `format_report` | The report of the cleanup. |
| `aisdlc/scripts/phase-gate.py` | `report` | The state of every task. The pipeline of the repository calls it. |
| `aisdlc/scripts/task.py` | `command_list` | The tasks of the repository. |
| `aisdlc/scripts/task.py` | `command_current` | The task of the session. |
| `aisdlc/scripts/task.py` | `command_use` | The binding of the session. |
| `aisdlc/scripts/task.py` | `command_unuse` | The end of the binding of the session. |
| `aisdlc/scripts/task.py` | `command_status` | The state of the task of the session. |
| `aisdlc/scripts/task.py` | `command_sessions` | The sessions of the harness in the project. |
| `aisdlc/scripts/task.py` | `command_start` | A new session for the task. |
| `aisdlc/scripts/task.py` | `command_attach` | The session of the task in this terminal. |
| `aisdlc/scripts/task.py` | `command_open` | The session of the task in a new terminal. |
| `aisdlc/scripts/task.py` | `command_prune` | The bindings of the old sessions. |
| `aisdlc/scripts/task.py` | `claude_sessions` | The list of the sessions of the harness. |
| `aisdlc/scripts/task.py` | `print_table` | The table of the tasks. |
| `aisdlc/scripts/task.py` | `load_router` | The classifier of the router. |

The function `blocks_approval` is the most important line of the table. The hook calls it for every write of the agent. No case of the suite sends a write with content, so the function never runs.

## 5. The score of the mutation

The run holds 1190 mutants over the thirteen files of the core of the plugin. The table holds the score of every file. The score is the share of the mutants that a check of the repository killed.

| The file | The killed mutants | The mutants | The score |
|---|---|---|---|
| `aisdlc/scripts/validate-traceability.py` | 82 | 100 | 82.0% |
| `aisdlc/scripts/validate-state.py` | 100 | 123 | 81.3% |
| `aisdlc/scripts/validate-artifacts.py` | 73 | 90 | 81.1% |
| `aisdlc/scripts/transition.py` | 61 | 83 | 73.5% |
| `aisdlc/scripts/store.py` | 5 | 7 | 71.4% |
| `aisdlc/scripts/aisdlc.py` | 139 | 195 | 71.3% |
| `aisdlc/scripts/phase-gate.py` | 57 | 81 | 70.4% |
| `aisdlc/hooks/protect-paths.py` | 138 | 222 | 62.2% |
| `aisdlc/scripts/reply.py` | 7 | 12 | 58.3% |
| `aisdlc/scripts/advance-state.py` | 59 | 102 | 57.8% |
| `aisdlc/scripts/route-task.py` | 46 | 83 | 55.4% |
| `aisdlc/scripts/validate-phase-graph.py` | 34 | 62 | 54.8% |
| `aisdlc/hooks/skill-gate.py` | 16 | 30 | 53.3% |
| **The whole core** | **817** | **1190** | **68.7%** |

The table holds the score of the operators. The operator `not` never survives. The operator `if_pass` survives most. A body that the suite never reads is a body that the suite does not check.

| The operator | The killed mutants | The mutants | The score |
|---|---|---|---|
| `not` | 119 | 119 | 100.0% |
| `default_none` | 1 | 1 | 100.0% |
| `cmp` | 172 | 223 | 77.1% |
| `cond_true` | 271 | 349 | 77.7% |
| `ret_none` | 128 | 179 | 71.5% |
| `bool` | 24 | 38 | 63.2% |
| `str_cmp` | 44 | 97 | 45.4% |
| `if_pass` | 58 | 184 | 31.5% |

## 6. The surviving mutants that name a gap

The table holds the survivors that name a rule that no check reads. The reader checked every line of the table by hand. The harness ran three mutations of the table again in a copy of the repository: the check of the hash, the check of the mode, and the rule of the order of the phases.

| The file and the line | The change | The rule that the suite misses |
|---|---|---|
| `aisdlc/hooks/protect-paths.py:580` | `'Write' -> ''` and `'Edit' -> ''` | The guard of the content of a write. The suite sends no write with content. |
| `aisdlc/hooks/protect-paths.py:251` | `'tasks' -> ''` | The path of an artifact of a task. The suite writes no artifact of a task. |
| `aisdlc/hooks/protect-paths.py:549` | `'PowerShell' -> ''` | The tool of the shell of Windows. The suite sends no payload of PowerShell. |
| `aisdlc/hooks/protect-paths.py:298` | `'>>' -> ''` | The redirection of the shell. The suite sends no redirection. |
| `aisdlc/hooks/protect-paths.py:312` | `'sed' -> ''` | The command `sed` of the shell. The suite sends no command `sed`. |
| `aisdlc/hooks/protect-paths.py:318` | `'dd' -> ''` | The command `dd` of the shell. The suite sends no command `dd`. |
| `aisdlc/hooks/skill-gate.py:105` | The condition is always true | The hook starts the phase even when the gate is red. The suite never starts a phase through the hook with a red gate. |
| `aisdlc/hooks/skill-gate.py:58` | The body of the branch is skipped | The hook starts a phase that does not wait for its trigger. |
| `aisdlc/scripts/advance-state.py:165` | The body of the branch is skipped | The order of the phases. The script accepts a move that breaks the order of the routing. |
| `aisdlc/scripts/advance-state.py:136` | `'approved' -> ''` | The status `approved` needs the name of the approver. |
| `aisdlc/scripts/advance-state.py:140` | The body of the branch is skipped | The phase `route` needs the decision of the router. |
| `aisdlc/scripts/advance-state.py:149` | The body of the branch is skipped | The commit must sit in the branch of the task. |
| `aisdlc/scripts/advance-state.py:156` | The body of the branch is skipped | The limit of the three attempts in the script. |
| `aisdlc/scripts/advance-state.py:182` | `'junk' -> ''` | The junk of the task blocks the close of the phase `verify`. |
| `aisdlc/scripts/advance-state.py:193` | The condition is always true | The artifact that holds the marker of the template blocks the close of the phase. |
| `aisdlc/scripts/phase-gate.py:110` | `'review_required' -> ''` | The gate blocks the next phase when the predecessor failed. The red gate has no case. |
| `aisdlc/scripts/phase-gate.py:121` | `'skipped' -> ''` | The phase that the routing skips does not block the gate. |
| `aisdlc/scripts/phase-gate.py:129` | `'approved' -> ''` | The artifact that holds the status `approved` blocks the phase. |
| `aisdlc/scripts/phase-gate.py:65` | The body of the branch is skipped | The branch of the task must exist. The blockers of the git have no case. |
| `aisdlc/scripts/validate-state.py:245` | `'approved' -> ''` | An approved phase names the person who approved it. |
| `aisdlc/scripts/validate-state.py:253` | `'blocked' -> ''` and `'skipped' -> ''` | The current phase is never blocked and never skipped. |
| `aisdlc/scripts/validate-state.py:62` | `'skipped' -> ''` | A phase that the routing skips stays out of the phase list. |
| `aisdlc/scripts/validate-phase-graph.py:158` | `'approved' -> ''` and `'completed' -> ''` | A phase starts after its predecessor holds the status `approved` or `completed`. |
| `aisdlc/scripts/transition.py:130` | The condition is always true | The counter of the attempts of a phase. |
| `aisdlc/scripts/transition.py:152` | The condition is always true | The task closes as `completed` when the last phase closes. |
| `aisdlc/scripts/transition.py:176` | The body of the branch is skipped | The arming of the next phase. The suite never arms a phase that has no next phase. |

The table holds 27 of the 373 survivors. The other survivors sit in the same places. They change a message, a branch that no case reaches, or a value that no case reads.

## 7. The findings

### MUT-01 The status `completed` closes a phase without the user

**Severity:** critical. **Files:** `aisdlc/scripts/advance-state.py:110`, `aisdlc/scripts/transition.py:121`, `aisdlc/scripts/validate-state.py:116`.

The rule of the approval runs only for the status `approved`. The probe of the harness ran the script of the state on a task of the phase `design` with the status `completed`. The script returned the code 0. The script wrote no request, no approver, and no confirmation. The validator of the state returned the code 0. The front matter of the artifact says `status: approved`.

The command is:

```text
python aisdlc/scripts/advance-state.py TASK-001 design completed
```

The static audit names the defect `DEF-01`. The probe of this audit confirms it at runtime.

### MUT-02 The guard that refuses an approval inside a write has no case

**Severity:** major. **File:** `aisdlc/hooks/protect-paths.py:223`.

The hook refuses a write whose content holds `status: approved`. The probe of the harness sent that write and the hook returned the code 2 with the message `the content approves an artifact. Only the user approves.` The guard works.

No case of the suite sends a write with content. Every case of `tests/test-phase-gate.py` sends a path. Every case of `tests/test-task-cli.py` sends a command of the shell. The function `blocks_approval` never runs in the suite. A change of the guard that lets the approval pass keeps the suite green.

### MUT-03 The exemption of the owner of an artifact never runs

**Severity:** major. **File:** `aisdlc/hooks/protect-paths.py:262`.

The hook lets the phase that owns an artifact write that artifact. The function `phase_may_write` returns `False` for every path of the suite, because no case of the suite writes a file under `aisdlc/docs/tasks/`. The function `owner_phase` never runs.

The rule has two sides. The side that blocks the write comes from the list of the protected paths of the project. The side that lets the owner write its artifact comes from the ownership rule. No case of the suite reaches the ownership rule. A change of that rule that blocks the owner keeps the suite green. The owner cannot write its artifact.

### MUT-04 The counter of the attempts has no case, and the documented reset does not reset it

**Severity:** major. **Files:** `aisdlc/scripts/transition.py:131`, `aisdlc/scripts/aisdlc.py:415`, `aisdlc/docs/gates.md`.

The probe of the harness moved a phase to the status `review_required` three times. The fourth move was refused with the message `the phase 'research' has 4 attempts. The user must decide.` The rule of the limit works.

The documented reset does not work. The command

```text
python aisdlc/scripts/advance-state.py TASK-001 research in_progress --actor user
```

returned the code 0. The counter stayed at 3. The next move to the status `review_required` was refused again. The user holds no way out of the red gate. The static audit names the defect `DEF-02`.

No case of the suite touches the counter. The function `attempts_of` never runs.

### MUT-05 Three components of the harness have no case

**Severity:** major. **Files:** `aisdlc/hooks/post-edit.py`, `aisdlc/hooks/task-status.py`, `aisdlc/scripts/statusline.py`.

The three components run on every edit, on every end of a turn, and on every refresh of the status line. The suite never runs them. The coverage of the three files is zero.

The status line holds 255 statements. It reads the session of the harness, it resolves the task, it measures the phase, and it draws the flow. A defect in the status line hides the state of the task from the user.

### MUT-06 The commands of the sessions have no case

**Severity:** major. **File:** `aisdlc/scripts/task.py`.

The commands `list`, `current`, `use`, `unuse`, `status`, `sessions`, `start`, `attach`, `open`, and `prune` have no case. The binding of the session decides the task of the session. The skill `task` of the framework uses these commands. A defect in the binding points the session at the wrong task, and no check of the repository sees it.

The function `session.py:prune_bindings` has no case either. The bindings of the old sessions grow forever.

### MUT-07 The stale lock has no case

**Severity:** minor. **File:** `aisdlc/scripts/store.py:30`.

The function `_is_stale` removes a lock that lives more than five minutes. No case of the suite holds a lock. A change of the limit of five minutes keeps the suite green.

### MUT-08 The reports have no case

**Severity:** minor. **Files:** `aisdlc/scripts/phase-gate.py:176`, `aisdlc/scripts/cleanup.py:607`.

The command `phase-gate.py report` runs in the pipeline of the repository. The function `report` never runs in the suite. The report of the cleanup never runs either.

### MUT-09 The checks run against the root of the caller

**Severity:** minor. **File:** `tests/run-checks.sh:11`.

The script of the checks computes the root of the project and uses it only to find the scripts. The script never sets `CLAUDE_PROJECT_DIR` and never changes the folder. The probe of the harness ran `validate-state.py` from the home folder of the user. The script printed `validate-state: no task found` and returned the code 0. A developer who runs the checks from another folder gets a green result for a project that no check touched.

The repository holds the untracked task `TASK-004` under `aisdlc/docs/tasks/`. The result of the checks on this machine depends on that file. The file sits in the ignore list of the repository. `AGENTS.md` states that the repository holds no task.

### MUT-10 The fixture of the tests holds a state of the version 1

**Severity:** minor. **File:** `tests/fixture.py:336`.

The function `build_state` writes no `schema_version`. The state of the fixture is the version 1. The rule of the approval stays inactive for every check that uses the fixture. Only `tests/test-approval.py` and `tests/test-approval-bypass.py` raise the state to the version 2.

A defect that lets an approval pass without a request keeps the checks of the phase gate, of the CLI, and of the traceability green.

### MUT-11 The pipeline of the repository checks no task

**Severity:** major. **Files:** `aisdlc/scripts/validate-state.py:286`, `aisdlc/scripts/phase-gate.py:178`.

The four validators of the pipeline read every task under `aisdlc/docs/tasks/`. The folder of the tasks sits in the ignore list of the repository. The probe of the harness took a clean copy of the commit `63bdcfd` with the command `git archive`. The validators printed `validate-state: no task found` and returned the code 0. The command `phase-gate.py report` printed the same line and returned the code 0.

The pipeline of the repository checks nothing of the deterministic layer. A defect in a validator stays green until a user creates a task in the machine of the pipeline.

The static audit names the defect `DEF-10`.

### MUT-12 The rule of the approval lives in two places, and the suite cannot tell which guard fired

**Severity:** major. **Files:** `aisdlc/scripts/transition.py:44`, `aisdlc/scripts/transition.py:50`, `aisdlc/scripts/transition.py:74`.

The function `approval_reason` refuses the status `approved` when the hash of the request differs from the hash of the artifact, and when the mode of the request leaves no user. The function `check_written_state` refuses the same state when the script writes it.

The mutation of the first guard survives. The probe of the harness removed the check of the hash in `approval_reason` and ran the suite of the approval. The suite stayed green with 24 cases. The script still refused the approval, but through the second guard, and the message of the second guard holds the same words as the message of the first one. The case of the suite checks the words of the message. It does not check which guard refused.

The same holds for the mode that leaves no user. The probe removed the check of the mode and the suite stayed green.

The two guards are a good design. The suite must name the guard that refused, or one of them can fall away without a red test.

### MUT-13 The script that changes the status does not check the order of the phases in any case

**Severity:** major. **File:** `aisdlc/scripts/advance-state.py:165`.

The script of the state is the only path that changes the status of a phase. The line 165 checks that the phase follows the phase of the state. The mutation of that branch survives every suite. The probe of the harness removed the branch and ran the three suites that use the script. All three stayed green.

The gate of the phase checks the order too. The gate is a hook. The script is the path that writes the state. A defect of the script lets a phase jump over a phase that has not finished.

### MUT-14 The red gate has no case

**Severity:** major. **Files:** `aisdlc/scripts/phase-gate.py:110`, `aisdlc/scripts/phase-gate.py:121`, `aisdlc/scripts/aisdlc.py:424`.

The gate blocks the next phase when the predecessor holds the status `review_required`. The mutation of the name of the status survives. The gate does not block a phase whose predecessor failed in any case of the suite.

The function `return_phase` of the contract names the phase that must change when the gate is red. The function never runs. The phase `implement` never gets the task back. The static audit names the defect `DEF-03`.

## 8. The edge cases that the suite must cover

The list holds the cases that the run shows as missing. Every case names the rule that it must hold.

| The case | The rule that it must hold |
|---|---|
| The phase closes with the status `completed` and no user. | The script refuses the status. The validator of the state fails the task. |
| The write of an artifact holds `status: approved`. | The hook denies the write. |
| The write of an artifact holds `approved_by: someone`. | The hook denies the write. |
| The phase that owns an artifact writes it. | The hook allows the write. |
| Another phase writes the artifact of a task. | The hook denies the write. |
| The phase fails four times. | The script refuses the fourth move. |
| The user resets the counter of the attempts. | The counter goes back to zero. The next move works. |
| The phase of the gate is red. | The gate names the phase that must change. |
| The check of a phase did not run. | The gate of the next phase blocks. |
| The script of the state moves to a phase that does not follow. | The script refuses the move. |
| The status `approved` comes without the name of the approver. | The script refuses the status with the code 2. |
| The phase `route` closes without the decision of the router. | The script refuses the status with the code 2. |
| The commit of the step sits outside the branch of the task. | The script refuses the status with the code 1. |
| The task holds junk and the phase `verify` closes. | The script refuses the status with the code 1. |
| The artifact of the phase holds the marker of the template and the phase closes. | The script refuses the status with the code 1. |
| The hook of the phase starts with a red gate. | The hook returns the code 2 and the phase stays in its status. |
| The phase does not wait for its trigger and the hook starts it. | The hook does not change the status of the phase. |
| The hash of the request differs. | The refusal names the guard of `approval_reason`. |
| The mode of the request leaves no user. | The refusal names the guard of `approval_reason`. |
| An approved phase holds no approver. | The validator of the state fails the task. |
| The current phase holds the status `blocked` or `skipped`. | The validator of the state fails the task. |
| The shell command writes with the redirection `>>`. | The guard names the path of the target. |
| The shell command writes with the command `sed` or with the command `dd`. | The guard names the path of the target. |
| The check of the script runs from another folder. | The script finds the project of the user. |
| The lock of the task lives more than five minutes. | The script removes the lock. |
| The state of the fixture holds the version 2. | The rule of the approval runs in every suite. |
| The task of the session changes. | The commands `use`, `current`, and `unuse` name the task of the session. |
| The status line runs with a task and with no task. | The line names the phase and the status of the task. |
| The hook of the edit runs on a Python, a JSON, and a shell file. | The hook names the file that holds an error. |
| The manifest of the plugin names a hook that does not exist. | The check of the plugin fails. |

## 9. The limits of the run

- The run kept the mutants that stand on a covered line. A mutant on an uncovered line shows a gap of the coverage. The section 4 names that gap.
- The run left out the operator `num`. The change of a number rarely changes a rule of the framework.
- The run holds the core of the plugin. The files of the CLI, of the cleanup, and of the worktree hold a lower share of coverage. The run did not touch them.
- A surviving mutant that changes nothing is an equivalent mutant. The reader must read the code before it calls a gap. The section 6 holds the survivors that the reader checked.
- The run proves that the suite does not see a change. It does not prove that the change is a defect.
- The run took 1615 seconds on a machine with 20 cores and 14 workers. The harness runs on the machine of the user. The result depends on the version of Python and on the system.
- The harness gave every mutant only the checks that ran its line. A check that reads a file that another check wrote can see a change that no single check sees. The confirmation pass runs every check of the line.

## 10. The order of the work

1. `MUT-01`. The agent closes every human gate. The promise of the framework does not hold until the defect is gone. The fix needs a case that fails before it.
2. `MUT-11`. The pipeline checks no task. Without a task in the pipeline, no fix of the deterministic layer stays fixed.
3. `MUT-13` and `MUT-14`. The script and the gate of the phases have no case for the order and for the red gate.
4. `MUT-04`. The user holds no way out of the red gate.
5. `MUT-02` and `MUT-03`. The guards of the hooks need their cases.
6. `MUT-12`. The cases of the approval must name the guard that refused.
7. `MUT-10`. The fixture must hold the version 2, so every suite runs the rule of the approval.
8. `MUT-05` and `MUT-06`. The components that run on every event of the harness need their cases.
9. `MUT-09`. The script of the checks must fix the root of the project.
10. The cases of the section 8 that the list above does not name.

## 11. The fixes

The table holds the state of every finding. The tasks of the fixes live under `aisdlc/docs/tasks/`. The changes sit on the branch `main`.

| The finding | The task | The change |
|---|---|---|
| `MUT-01` | `TASK-005` | The contract holds the list of the phases of the human gate. The function `apply_phase_status` refuses the status `completed` for a phase of that list. The check of the written state and the validator of the state hold the same rule. |
| `MUT-02` and `MUT-03` | `TASK-009` | The cases `TC-71` to `TC-76` cover the guard of the content and the rule of the owner of an artifact. |
| `MUT-04` | `TASK-008` | The counter of the attempts goes back to zero when the phase runs again. The hook asks the user before the command that resets the counter runs. The cases `TC-66` to `TC-70` cover the limit, the reset, and the count. |
| `MUT-05` | `TASK-012` | The suite `tests/test-components.py` covers the hook of the edit, the hook of the end of a turn, and the status line. The hook of the edit no longer reports a whitespace error outside a repository of git. |
| `MUT-06` and `MUT-07` | `TASK-013` | The suite `tests/test-sessions.py` covers the commands of the sessions, the pruning of the bindings, and the lock of the task. |
| `MUT-08` and `MUT-09` | `TASK-014` | The script of the checks fixes the root of the project and prints it. The flag `--validators` runs the validators only. The cases `TC-101` to `TC-103` cover the root and the two reports. |
| `MUT-10` | `TASK-011` | The fixture of the tests holds a state of the version 2. Every approved phase holds a request of the migration. The case `TC-79` holds the rule. |
| `MUT-11` | `TASK-006` | The suite `tests/test-validators.py` builds a real task and runs the four validators against it. The suite runs in the pipeline. The pipeline checked no task before. |
| `MUT-12` | `TASK-010` | The cases of the approval name the guard that refused. The case `TC-32` names `approval_reason`. The case `TC-77` names `check_written_state`. |
| `MUT-13` and `MUT-14` | `TASK-007` | The cases `TC-62` to `TC-65` cover the order of the phases and the red gate. The gate names the phase to return to through the function `return_phase` of the contract. |
| The harness of the run | `TASK-015` | The harness lives under `tests/mutation/`. The pipeline does not run it. The developer runs the harness when the coverage of the checks needs a new look. The run fails when the score of the mutation sits under the limit. |

The score of the mutation before the fixes was 68.7 percent. The score after the fixes is 85.6 percent. The run holds 1524 mutants over the thirteen files of the core. The harness fails when the score sits under 80 percent.

| The file | The score before the fixes | The score after the fixes |
|---|---|---|
| `aisdlc/scripts/aisdlc.py` | 71.3% | 92.4% |
| `aisdlc/scripts/transition.py` | 73.5% | 97.1% |
| `aisdlc/scripts/store.py` | 71.4% | 80.0% |
| `aisdlc/scripts/phase-gate.py` | 70.4% | 92.0% |
| `aisdlc/scripts/advance-state.py` | 57.8% | 50.8% |
| `aisdlc/scripts/validate-state.py` | 81.3% | 95.5% |
| `aisdlc/scripts/validate-artifacts.py` | 81.1% | 98.0% |
| `aisdlc/scripts/validate-traceability.py` | 82.0% | 96.5% |
| `aisdlc/scripts/validate-phase-graph.py` | 54.8% | 95.9% |
| `aisdlc/scripts/route-task.py` | 55.4% | 50.0% |
| `aisdlc/scripts/reply.py` | 58.3% | 100.0% |
| `aisdlc/hooks/protect-paths.py` | 62.2% | 83.2% |
| `aisdlc/hooks/skill-gate.py` | 53.3% | 100.0% |
| **The whole core** | **68.7%** | **85.6%** |

The score of `advance-state.py` and of `route-task.py` sits under the score before the fixes. The fixes added code to `advance-state.py` and the new suites cover the router only in part. The two files hold the next cases of the suite.
