# Design: the cleanup gate of the verify phase

**Date:** 2026-12-07
**Status:** draft, waiting for the approval of the user
**Scope:** the plugin of the framework. The script, the CLI, the skill of the verify phase, the tests, the knowledge base.

## Intent

An implementation leaves files that must not reach master. The files are logs, cache directories, scratch scripts, and experiment files.

The branch `task/<TASK-ID>` is the only path from an implementation to master. The user merges that branch. No script reads the content of the branch today. The rule "the diff holds no unrelated change" lives in the prompt of the implementer, and a model reads it.

The verify phase runs before the merge. The verify phase must name every file that the branch adds and that no plan declares. It must remove the files that match a junk pattern.

The removal must never touch the work of another window. Two windows work on two tasks of one repository at the same time.

## Goals

- G1. The verify phase names every file that the branch adds and that no plan of the repository declares.
- G2. The verify phase removes the files that match a junk pattern.
- G3. The removal never touches a file of another task.
- G4. The check is deterministic. The script decides, not the model.
- G5. The gate blocks the close of the verify phase while the check fails.

## Non-goals

- The cleanup is not a lint of the code. The code-reviewer reads the code.
- The cleanup does not clean the root working directory. The report names the files there.
- The cleanup does not purge the history. It removes the files from the tip of the branch.

## Anti-goals

- The script never runs `git clean` without a path list.
- The script never deletes a path in the root working directory.
- The script never deletes a path that any plan of the repository declares.
- The script never touches a branch other than `task/<TASK-ID>`.

## Constraints

- The scripts use the standard library only.
- The scripts find the project root at runtime.
- ADR-0004 says that the scripts write only inside the task directories. The cleanup script breaks that rule. It needs an amendment. See the ADR-0013.
- The rule "a public contract changes only with an ADR" holds. The command list of the guide and the security model change.
- The hook `protect-paths.py` blocks the edit of a path under `aisdlc/scripts/`. The user opens the file `.claude/aisdlc-dev-mode` before the implementation of this change. The file sits in the protected list. The agent never creates it.
- The file `.github/workflows/ci.yml` sits in the protected list of the project. The user adds the test of the cleanup to the pipeline.

## Approaches

### The place of the cleanup

| Approach | What it gives | What it costs |
|---|---|---|
| A1. A ninth phase `cleanup` | A phase of its own in the status line | The phase list lives in `aisdlc.py`, the schema, the profiles, the status line, the reply script, and four tests. The gate sits one step before the merge, and the phase owns nothing that the verify phase cannot own. |
| A2. A deterministic script inside the verify phase | The check runs at the last moment before the merge. The state machine keeps one owner of the approval. | The verify phase holds a script and a report. |
| A3. The prevention only, inside the implement phase | The junk never reaches a commit | The rule stays in a prompt. A model reads it. The check never runs. |

The choice is A2. A1 costs more than the problem. A3 does not cover the commit that already exists.

### The mechanism

| Approach | What it gives | What it costs |
|---|---|---|
| M1. A script that reads the branch and the plans | The result depends on the facts of the repository. The same command gives the same answer. | The script reads the git history and the plans. |
| M2. A hook that watches the writes of the agent | The junk never appears | A hook cannot see a file that a command creates. It cannot delete safely. |
| M3. The model decides what is junk | No new code | The decision repeats differently every time. The framework rule forbids it. |

The choice is M1.

## The design

### 1. The three scopes

The repository holds three places where a file of a task can sit. The cleanup treats them differently.

| Scope | The owner | The action |
|---|---|---|
| The branch `task/<TASK-ID>` | The task alone | The script removes the file and commits the removal. |
| The worktree `.worktrees/<TASK-ID>` | The task alone | The script removes the file. |
| The root working directory | Every window of the repository | The script reports the file. It removes none. |

The rule of the scopes follows from the ownership. A branch and a worktree of a task belong to that task. The root working directory belongs to every window. A file there may belong to another task that runs at the same time. The script never deletes there.

The implementer agent works in the worktree of the harness on the branch `worktree-agent-<id>`. The parent moves the branch of the task to that branch after the step. The junk that the agent commits reaches the branch of the task through that move. The script reads the branch of the task. It finds the junk of the agent.

The harness removes the worktree of the agent. The junk that the agent leaves uncommitted dies with that worktree. The script never reads it.

### 2. The conditions of the removal

The script removes a file of the branch only when all three conditions hold.

| Condition | The check |
|---|---|
| The branch of the task added the path | The path is absent from the trunk. The command `git diff --name-status --no-renames --diff-filter=A <trunk>...task/<TASK-ID>` names it. |
| The path matches a junk pattern | The name of the file or the name of one of its folders matches the pattern. |
| No plan of the repository declares the path | No file `docs/tasks/*/06-plan.md` names the path in a line `- files: [...]`. |

The third condition protects the case where the work of another task reached this branch. The file of the other task stays.

The script removes a file of the worktree when git holds no version of the file and the file matches a junk pattern. The command `git -C .worktrees/<TASK-ID> status --porcelain` names it.

The script never touches another worktree. The script never touches another branch. The script never rewrites a commit. The script never runs `git clean` without a path list.

### 3. The rename

The command uses `--no-renames`. A renamed file appears as one added path and one removed path. The script reads the added path only. A file that the plan declares stays. A file that no plan declares and that matches a junk pattern goes.

### 4. The two levels of a finding

The script reads every path that the branch added. It sorts the paths into three groups.

| Group | The condition | The action |
|---|---|---|
| Declared | A plan of the repository names the path | The report says nothing. The file belongs to the task. |
| Level 1, junk | No plan names the path and the path matches a junk pattern | The script removes the file and commits the removal on the branch of the task. The gate blocks on it. |
| Level 2, undeclared | No plan names the path and the path matches no junk pattern | The report names the file. The gate does not block on it. |

A file that matches a junk pattern and that a plan declares stays. The plan wins.

The rule of the level 1 holds the default junk patterns.

| Pattern | The meaning |
|---|---|
| `*.log`, `*.tmp`, `*.bak`, `*.orig`, `*.rej`, `*~` | The leftovers of an editor and of a run |
| `__pycache__/`, `*.pyc`, `.pytest_cache/`, `.mypy_cache/`, `.ruff_cache/` | The caches of the tools |
| `node_modules/`, `coverage/`, `.coverage`, `coverage.xml` | The build output |
| `scratch*`, `scratchpad*`, `experiment*`, `tmp_*`, `temp_*`, `debug_*`, `probe*` | The scratch work of the agent |
| `.DS_Store`, `Thumbs.db`, `*.swp` | The files of the desktop |

The patterns live in the policy of the project. The plugin holds the default. The file `.claude/aisdlc-policy.json` holds the key `cleanup`.

```json
{
  "protected_paths": ["..."],
  "cleanup": {
    "junk_patterns": ["*.myownjunk"]
  }
}
```

The key `junk_patterns` replaces the default list. The rule matches the rule of the protected paths. A project that keeps a file named `scratch*` writes the full list of the patterns that it wants.

### 5. The rule of the matching

The script matches a pattern against the whole path, against the name of the file, and against the name of every folder of the path.

| Pattern | The path | The result |
|---|---|---|
| `*.log` | `src/debug.log` | The name of the file matches. The path matches. |
| `*.log` | `src/logs/debug.log` | The name of the file matches. |
| `__pycache__/` | `src/__pycache__/foo.pyc` | The name of the folder matches. |
| `__pycache__/` | `src/cache.py` | No match. The name of the file holds no pattern. |
| `scratch*` | `src/scratch/notes.py` | The name of the folder matches. |
| `scratch*` | `src/scratch_notes.py` | The name of the file matches. |

The rule uses the function `fnmatch` of the standard library. The pattern `*` matches any character, including the separator of the folders.

### 6. The rule of the plan

The script reads the lines `- files: [...]` of every file `docs/tasks/*/06-plan.md`. The parser lives in `aisdlc/scripts/aisdlc.py`. The contract of the plan lives in the code.

The parser returns the set of the declared paths. It reads the value between the brackets. It splits the value on commas. It trims every name. The names are relative to the root of the project.

The script compares a path of the diff with a declared name by these rules.

| The declared name | The path of the diff | The result |
|---|---|---|
| `src/foo.py` | `src/foo.py` | The name protects the path. |
| `src/foo.py` | `src/foo.py.bak` | The name protects nothing. The comparison holds the whole string. |
| `src/` | `src/foo.py` | The name protects the path. The name ends with a separator. |
| `src` | `src/foo.py` | The name protects the path when the folder `src` exists in the worktree. The script reads the file system of the worktree. |

The last rule reads the file system. The script takes the folder from the worktree of the task. The rule never reads the root working directory.

### 7. The removal goes through git

The script never deletes a file of the branch with the file system. The script asks git to stage the removal.

```bash
git -C .worktrees/<TASK-ID> rm -q -f -- <path>
```

The command stages the removal. The script does not commit yet. The commit waits for the step 3. The step 3 can bring the file back with the command `git restore --staged --worktree -- <path>`. A commit of the removal would make that command fail, because the branch would hold no version of the file.

The commit runs after the step 3 passes.

```bash
git -C .worktrees/<TASK-ID> commit -q -m "Remove the files that the task <TASK-ID> does not declare"
```

The file stays in the history of the branch. The user reads the diff. The file never reaches the tree of master.

The script removes the untracked file of the worktree with the file system. The script moves the file to a temporary folder outside the repository. The folder holds the file until the step 3 passes. The script brings the file back when a command fails. The script deletes the folder when the run ends.

The script never runs `git clean` without a path list. The script never merges a branch. The script never pushes.

A scratch repository proved the three claims of this section.

| Claim | The result |
|---|---|
| The file leaves the tip of the branch | The tree of the branch holds no junk. The history holds the blob. |
| The merge to master carries no junk | The tree of master holds no junk. |
| The cleanup of one task touches no other task | The branch and the worktree of the other task keep every file. |

### 8. The four steps

The cleanup runs as four steps. The order of the steps is the contract. Each step reads the result of the step before it.

| Step | The action | The failure |
|---|---|---|
| 1. The baseline | The script runs the check commands of the plan. It records the result of every command. | The script stops. The plan holds a broken task. The cleanup never starts. |
| 2. The cleanup | The script removes the level 1 findings. It commits the removal on the branch of the task. | The script stops. The commit fails. |
| 3. The regression | The script runs the check commands of the plan again. It compares the result with the result of the step 1. | The script restores the removed files and stops. The cleanup broke the task. |
| 4. The trace | The script takes the snapshot of the worktree. It compares the snapshot with the snapshot of the step 1. The files that the check commands created go. The script reports the files that no plan declares. | The script reports the files and stops. |

The step 1 gives the truth before the change. The step 3 gives the truth after the change. The step 4 names the files that the check commands made.

The step 3 restores the files of the step 2 when the check commands fail. The command `git restore --staged --worktree -- <path>` brings the file back. The branch of the task keeps no half-done cleanup.

The step 3 reports the difference between the two results. A command that passed before and fails after points at a file that the cleanup removed. The script names the command and the file.

### 9. The snapshot

The script reads the state of the worktree with the command `git status --porcelain --untracked-files=all`. The command names every file that git holds no version of.

The script takes the snapshot before the step 1, after the step 2, and after the step 3. The snapshot holds the set of the paths.

The step 4 takes the difference between the snapshot of the step 1 and the snapshot of the step 3. The files of the difference were made by the check commands. The step 4 removes the files of the difference that match a junk pattern. It reports the files of the difference that no plan declares.

A scratch repository proved the three facts of this section.

| Fact | The result |
|---|---|
| The snapshot names the files that the check made | The status before the check was empty. The status after the check named the three new files. |
| The removal can be undone | The command `git restore --staged --worktree` brought the file back. The tree of the branch held the file again. |
| The cleanup of one task touches no other task | The two tasks held a file of the same name. The cleanup of the first task left the file of the second task. |

### 10. The commands

The module `aisdlc/scripts/cleanup.py` holds the logic. The CLI of the task exposes it. The rule of the CLI holds every command of the task.

```text
python ${CLAUDE_PLUGIN_ROOT}/scripts/task.py cleanup <TASK-ID>
python ${CLAUDE_PLUGIN_ROOT}/scripts/task.py cleanup <TASK-ID> --check
```

The command runs the four steps. The command returns the code 0 when every step passes. It returns the code 1 when a step fails.

The command with the flag `--check` changes nothing. It names the junk of the branch and returns the code 1. The gate of the verify phase calls that command.

```text
cleanup: the task 'TASK-001' runs the cleanup in 4 steps
cleanup: step 1: the step 'baseline' passed. 5 check command(s), 0 failed
cleanup: step 2: the step 'cleanup' passed. 2 file(s) removed, the commit waits for the step 3
cleanup: step 3: the step 'regression' passed. 5 check command(s), 0 failed
cleanup: step 4: the step 'trace' passed. 1 file(s) removed, 1 file(s) reported
cleanup: the file 'debug.log' is removed
cleanup: the file 'src/extra.py' has no plan. The report names it.
cleanup: the commit 'a1b2c3d' holds the removal
cleanup: the cleanup passed. The branch of the task holds no junk.
```

The script reuses the function `run_git` of the module `worktree.py`. The script reuses the function `trunk_of` of the module `worktree.py`. The trunk resolves to the local `main`, then the local `master`, then the remote. The script never holds a second rule for the trunk.

The script runs the check commands in the worktree of the task. The command of the plan holds the shell syntax of the repository. The script passes the command to the shell of the system. The script finds the shell with `bash`, then with `sh`, then with the shell of Git for Windows.

The script reads the check commands from the plan. The parser of the plan lives in `aisdlc/scripts/aisdlc.py`. The script runs every command of every step of the plan. The plan of the task holds the whole check. The policy of the project may add the commands with the key `cleanup.extra_checks`.

### 11. The gate

`advance-state.py` refuses to close the verify phase while the branch of the task holds junk. The script calls the fast check before it writes the transition to the state file.

```text
advance-state: the task 'TASK-001' holds the junk debug.log. Run 'task.py cleanup TASK-001' before the close.
```

The gate runs the fast check. It does not run the four steps. The four steps run in the skill of the verify phase, before the review.

The check runs only when the phase `verify` moves to the status `approved` or `completed`. The other phases run no check. The check of the phase `implement` would run before the branch holds the step, and it would report a wrong answer.

The check passes when a precondition misses. The list of the preconditions holds the git repository, the trunk branch, the branch of the task, and the worktree of the task. A repository without a branch of the task has nothing to clean. The gate never blocks on a case that holds no branch.

The tests of the repository copy the project without the folder `.git`. The gate must not break those tests.

The flag `--commit` of `advance-state.py` writes the commit of the branch into the field `commit` of the phase. The skill of the verify phase passes the tip of the branch after the cleanup. The cleanup script never writes that field.

### 12. The skill of the verify phase

The skill runs the cleanup before the review. The reviewers read the branch after the removal.

```text
1. Read '00-enrich.md', the approved '03-design.md', and '06-plan.md'.
2. Sync the branch of the task with the trunk: 'task.py sync <TASK-ID>'.
3. Print the git state of the task: 'task.py git <TASK-ID>'.
4. Run the cleanup: 'task.py cleanup <TASK-ID>'. The command runs the four steps. It runs the check commands of the plan.
5. Write '07-review.md'. The section '## Cleanup' holds the report of the script. The section '## Commands and results' holds the result of every check command of the two runs.
6. Launch the agent 'aisdlc:arch-judge'. Give it the diff 'git -C .worktrees/<TASK-ID> diff <trunk>...task/<TASK-ID>', the design, and the architecture rules.
7. Launch the agent 'aisdlc:code-reviewer'. Give it the diff and the requirement coverage.
8. Close the phase with the flag '--commit <sha>'. The sha is the tip of the branch after the cleanup.
```

The cleanup runs after the sync. The sync merges the trunk into the branch of the task. The merge base moves to the tip of the trunk. The diff of the cleanup then holds only the work of the task.

The step 4 stands between the sync and the review. The reviewers read a branch without junk.

The script runs the check commands. The skill runs no check of its own. The two runs of the script hold the result of every command. The artifact holds the result of the run of the step 1 and the run of the step 3.

The section `## Cleanup` joins the required sections of the artifact `07-review.md` in `aisdlc/scripts/aisdlc.py`. The fixture `tests/fixture.py` needs the new section. The folder `docs/tasks/` sits in the ignore list of the repository, so the artifact of the task TASK-001 stays local. The validator reads that artifact. The task needs the new section too.

The rule breaks every task of a user project whose `07-review.md` was written before this change. The change of the contract needs the ADR-0013. The user accepts the break.

### 13. The sources of the facts

| Fact | The source |
|---|---|
| The trunk of the comparison | The function `trunk_of` of the module `worktree.py`. |
| The files that the branch adds | `git diff --name-status --no-renames --diff-filter=A <trunk>...task/<TASK-ID>` |
| The files that the plans declare | The lines `- files: [...]` of every file `docs/tasks/*/06-plan.md` |
| The worktree of the task | The function `path_of` of the module `worktree.py`. |
| The files of the working tree | `git -C .worktrees/<TASK-ID> status --porcelain` |

The script reads the diff with the merge base. The command uses the three-dot form. A trunk that moved forward does not distort the result.

The script reads the branch `task/<TASK-ID>`. The rule ADR-0009 holds that the parent moves the branch of the task to the branch of the agent after the step. The verify phase runs after the implement phase closed. The branch holds every step by then. The script never reads a branch `worktree-agent-<id>`.

### 14. The tests

The file `tests/test-cleanup.py` holds the cases. The file builds a repository with two tasks in a temporary directory. The plan of the fixture holds a check command that the test controls.

| Case | The claim |
|---|---|
| TC-01 | The check names the junk that the branch adds. |
| TC-02 | The check ignores the files that the plans declare. |
| TC-03 | The check ignores the junk that the plan of another task declares. |
| TC-04 | The cleanup removes the junk and commits the removal. The branch keeps the files of the plan. |
| TC-05 | The cleanup brings the files back when a check command fails after the cleanup. |
| TC-06 | The trace removes the files that the check commands made. |
| TC-07 | The trace reports the files that no plan declares. |
| TC-08 | The cleanup leaves the root working directory alone. |
| TC-09 | The cleanup refuses when the worktree of the task does not exist. |
| TC-10 | The cleanup of one task touches no file of the other task. The content of the file of the other task stays. |
| TC-11 | The gate blocks the close of the verify phase while the branch holds junk. |
| TC-12 | The gate passes when the repository holds no branch of the task. |

### 15. The knowledge base

| File | The change |
|---|---|
| `aisdlc/scripts/cleanup.py` | The new module. The logic of the four steps. |
| `aisdlc/scripts/task.py` | The command `cleanup`. The CLI of the task exposes the module. |
| `aisdlc/scripts/aisdlc.py` | The parser of the line `- files: [...]`. The default junk patterns. The section `## Cleanup` joins the required sections. |
| `aisdlc/scripts/advance-state.py` | The gate of the close of the verify phase. |
| `aisdlc/skills/verify/SKILL.md` | The steps of the cleanup and the report. |
| `aisdlc/docs/architecture/architecture-decisions.md` | ADR-0013. The script of the cleanup writes outside the task directories. The amendment of ADR-0004 names the worktree of the task. The ADR-0012 of the branch holds the number. |
| `aisdlc/docs/architecture/security-model.md` | The scope of the removal joins the rules. |
| `aisdlc/docs/architecture/architecture-rules.md` | ARCH-008. The cleanup removes only the files that the branch of the task added. |
| `tests/test-cleanup.py` | The new test. The cases TC-01 to TC-12. |
| `tests/fixture.py` | The section `## Cleanup` of the artifact of the fixture. |
| `tests/pre-commit.sh` | The test of the cleanup joins the checks. |
| `AGENTS.md` | The command list gains the command of the cleanup. |
| `README.md` | The command list gains the command of the cleanup. |

The file `.github/workflows/ci.yml` gains the test of the cleanup. The path sits in the protected list. The user makes that change.

The file `docs/tasks/TASK-001/07-review.md` gains the section `## Cleanup`. The folder of the tasks sits in the ignore list of the repository. The artifact stays local. The validator reads that artifact.

### 16. The known gaps

- The removal keeps the blob in the history of the branch. The master branch receives the tip of the branch, so the file never reaches master.
- The check reads the plan. A wrong plan gives a wrong result.
- The script finds the junk of the branch. It does not find the junk that the implementer left in the worktree of the harness. The harness removes that worktree.
- The script removes a file that the branch added. A file that the branch changed stays. A junk file that the trunk already holds stays. The file reached master before the task.
- The script holds no list of the files that the plan declares. It reads the plans at every call. A plan that a user writes after the branch moves changes the result of the next call.
- The gate of the verify phase reads the branch of the task. A task that holds no branch passes the gate without a check.
- The new required section breaks the tasks that hold a `07-review.md` of the old shape.

## What the builder still needs

The plan of the work. The steps write the module, the command, the parser, the gate, the skill, the tests, and the knowledge base. The order follows the dependency: the parser, the module, the command, the gate, the skill, the tests, the documents.

The steps that write a path under `aisdlc/` need the file `.claude/aisdlc-dev-mode`. The user opens the file before the implementation starts.

The step that writes `.github/workflows/ci.yml` belongs to the user. The step that writes the file `.claude/aisdlc-policy.json` belongs to the user. The step that writes the new section in the artifact of the task TASK-001 belongs to the user, because the agent never writes an approval.
