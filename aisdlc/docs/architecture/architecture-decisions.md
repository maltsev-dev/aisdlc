# Architecture Decisions

## ADR-0001: One artifact per phase

**Status:** accepted

**Context:** The next phase needs a stable input. The chat history is not stable.

**Decision:** Each phase writes one artifact file. The file number marks the phase order. The artifact holds a front-matter with the phase, the task, the inputs, the status, and the approver. The phase `enrich` writes two files. The record ADR-0023 names that exception and the reason of it.

**Consequences:** The pipeline restarts from the files. The phases run in parallel and compare their results.

## ADR-0002: The state lives in one JSON file per task

**Status:** accepted

**Context:** The hooks, the gate, and the validators need the current phase and the status of each phase.

**Decision:** The file `state.json` holds the phase, the status of each phase, the hashes, and the journal. The schema lives in `schemas/state.schema.json`.

**Consequences:** The validators stay simple. They read one file per task. The agent never edits the file directly. The script writes it.

## ADR-0003: The artifact holds no implementation code

**Status:** accepted

**Context:** An artifact with a lot of code becomes the second source of truth.

**Decision:** The design and the plan hold the interface signatures only. The implementation code lives in the repository.

**Consequences:** The artifacts stay short enough for a human to read them.

## ADR-0004: The scripts write only inside the task directories

**Status:** accepted

**Context:** The scripts run on every agent event.

**Decision:** The scripts read the repository and write the task state. They never write outside `aisdlc/docs/tasks/`. They never open a network connection. The script of the cleanup writes in the root working directory and in a temporary folder outside the repository. The record ADR-0013 names that exception.

**Consequences:** The blast radius of a bug in a script stays inside the task state.

## ADR-0005: The phases keep the layer direction

**Status:** accepted

**Context:** The context of a phase grows with the size of the task.

**Decision:** The domain logic never depends on the delivery layer. The rule ARCH-002 holds.

**Consequences:** The design stays portable. The judge checks the rule.

## ADR-0006: A public contract changes only with an ADR

**Status:** accepted

**Context:** A silent contract change breaks the consumer.

**Decision:** A change of a public contract needs an ADR and the approval of the user. The rule ARCH-003 holds.

**Consequences:** The reviewer checks the contract against the design.

## ADR-0007: The gates and the QA plan are protected from the agent

**Status:** accepted

**Context:** An agent optimises the metric that it can change.

**Decision:** The gate configuration, the thresholds, and the QA scenarios stay outside the write scope of the agent. The hook `phase-gate.sh protect` blocks the edit. The rule ARCH-005 holds.

**Consequences:** The quality of the gate does not depend on the agent.

## ADR-0008: The judge reads the architecture knowledge base

**Status:** accepted

**Context:** A judge without a knowledge base repeats the taste of its author.

**Decision:** The judge reads `docs/architecture/architecture-rules.md`. The file stays short. The rules that never fire become removal candidates.

**Consequences:** The judge is reproducible. Its accuracy still needs a calibration set.

## ADR-0009: The implementation runs in a worktree

**Status:** superseded by ADR-0020

**Context:** A long implementation touches many files. The main working directory must stay clean.

**Decision:** The command `task.py new` creates the branch `task/<TASK-ID>` and the worktree `.worktrees/<TASK-ID>`. The implementer runs in the worktree of the harness on the branch `worktree-agent-<id>`. The agent merges the branch of the task before the step. The parent moves the branch of the task to the branch of the agent after the step. The agent merges nothing.

**Consequences:** The parallel branches of the plan do not conflict. The steps of the task accumulate in one branch. The user merges.

## ADR-0010: The context of a phase stays clean

**Status:** accepted

**Context:** The quality of the work drops when the context window fills up.

**Decision:** Each phase runs in a fresh context. The artifact carries the state between the phases. The framework never clears the context mechanically.

**Consequences:** The cost of a phase rises. The reproducibility of a phase rises with it.

## ADR-0011: An armed phase waits for its trigger

**Status:** accepted

**Context:** The handover marked the next phase as `in_progress` before the user started it. The footer then read `Phase: design - in_progress` and `Next: /aisdlc:design`. The two lines contradicted each other.

**Decision:** The status `queued` means that the phase is armed. The phase waits for its trigger. The script `advance-state.py` arms the next phase with the flag `--arm-next`. The hook `skill-gate.py` marks the phase as running when the trigger fires. The script `reply.py` prints the two lines of the footer. The agent pastes the output of the script. The record ADR-0022 names the trigger of the phase that the agent starts.

**Consequences:** The two lines of the footer always agree. The status `in_progress` means that the phase runs now. The script holds the truth about the next command.

## ADR-0012: The branch of the task follows the trunk

**Status:** accepted

**Context:** The trunk moves while a task runs. The branch of the task drifts from it. The conflict grows with every step. The merge at the end meets a conflict that the task could have avoided. The conflict of the trunk against the work of the task needs the context of the task. The user has no such context at the end of the task.

**Decision:** The command `task.py prepare <TASK-ID>` merges the trunk into the branch of the task in the root working directory. The agent runs the command before the step. The conflict stays in the root working directory, so the agent resolves it where it works. The agent commits on the branch of the task. The command `task.py ff` goes away. The command `task.py sync <TASK-ID>` merges the trunk into the branch of the task before the review. The gate of the phase `verify` blocks a branch that lags behind the trunk. The user merges the branch of the task into the trunk. The agent never pushes. The command `task.py git <TASK-ID>` reads the state of the branch from the git. The file of the task holds no copy of that state.

**Consequences:** The step of the agent stands on the current trunk. The branch of the task holds the trunk after every step. The conflict of the trunk meets the agent, not the user. The review reads a branch that holds the trunk. The merge of the user is a fast-forward when the trunk stands still. The state of the branch never drifts from the git.

## ADR-0013: The cleanup of the task owns only the branch of the task

**Status:** accepted

**Context:** An implementation leaves files that must not reach master. The files are logs, cache folders, scratch scripts, and experiment files. The branch of the task is the only path from an implementation to master. The rule "the diff holds no unrelated change" lives in the prompt of the implementer, and a model reads it. The root working directory holds the branch of the task. A file of another task may sit there at the same time.

**Decision:** The command `task.py cleanup <TASK-ID>` runs the cleanup in four steps. The step 1 runs the check commands of the plan. The step 2 removes the junk of the branch and of the root working directory. The step 3 runs the check commands again and brings the removed files back when a command fails. The step 4 removes the files that the check commands made and reports the files that no plan declares. The script removes a file only when the branch of the task added it since the base commit of the task, when the name matches a junk pattern, and when no plan of the repository declares it. The script never touches another branch. The script writes outside the task directories. It writes only in the root working directory and in a temporary folder outside the repository. The script never merges a branch and never pushes.

**Consequences:** The junk of a task never reaches master. The cleanup of one task never touches the branch of another task. The removal waits for the check commands, so the cleanup cannot break the task. The amendment of ADR-0004 names the root working directory as the second place that a script writes.

## ADR-0014: The phase route prepares the project and the map of the paths

**Status:** superseded by ADR-0019

**Context:** The rule ADR-0004 says that the scripts write only inside the task directories. The command `init` writes the map of the paths of the project outside the task directories. The command `new` calls the same function of the layout, so it writes the map too. The rule names no amendment for the map. The user of the plugin must run a setup command before the first phase. The map of a new project describes no project, because it holds a generic template.

**Decision:** The command `task.py prepare-project` creates the folder `docs/tasks/` and the file `docs/architecture/domain-map.md` of the project. The command creates a path only when the path misses. It never overwrites a file of the project. The command `init` keeps its behaviour. It calls the same function of the layout. The phase `route` runs the command as its first step. The user confirms the classes of the paths. The gate blocks every phase except `route` while the map of the project misses or holds the marker of the template. The file `docs/architecture/domain-map.md` enters the index of the git of the repository of the framework.

**Consequences:** The amendment of the rule ADR-0004 names the map of the paths of the project. The rule names every place that a script writes. The list holds the task directories, the worktree of the task, the folder `.claude/aisdlc/` of the sessions, the locks, and the launcher, the map of the paths of the project, and the temporary folder outside the repository. The rule names no number for a place. The record ADR-0013 keeps its wording. The user runs no setup command before the phase `route`. The command `init` stays optional. It stays the way to get the launcher of the status line.

## ADR-0015: A gate that cannot check blocks the phase

**Status:** accepted

**Context:** The framework had two outcomes for a check. The validators returned a list of errors. An empty list meant that the check passed. A check that could not run returned an empty list too. The validator of the artifacts skipped the file of a phase whose status was `in_progress`. The validator of the traceability removed a missing file from the list of the missing files when the phase of that file was not terminal. The gate read the list and reported a pass. The defect stayed hidden because the gate of a phase ran only when the phase before it was terminal, so the artifact of that phase existed. The exit gate of a phase runs while the phase runs, so the defect would come alive.

**Decision:** Every validator returns two lists. The first holds the errors. The second holds the checks that the validator did not run. Each record names the phase of the check and the reason of the skip. The gate of a phase blocks when a validator skipped the check of a phase that runs before it. The gate also blocks when the artifact of such a phase is missing. The rule reads the routing of the task and not the status of the phase.

**Consequences:** The validator of the traceability splits its check into the chain of the QA plan and the chain of the plan. A check that could not run never passes. The exit code of a validator stays the same, so the pipeline of the CI keeps its meaning. The rule ARCH-009 holds.

## ADR-0016: The approval of a phase is the act of the user

**Status:** accepted

**Context:** The state of the status `approved` came from one command. The script `advance-state.py` refused the status only when the name of the approver was empty. The guard of the protected paths blocked a file whose content carried the word `approved`. It read the shell commands for their write targets, and a command that ran the script held none of them, so the guard let the command pass. An agent could write the status `approved` and the name of a person who never approved the phase.

**Decision:** The hook of the protected paths reads the command of the tools `Bash` and `PowerShell`. When the command runs `advance-state.py` with the status `approved`, the hook writes the request of the approval into the state of the task and returns the decision `ask`. The request holds the phase, the time, the hash of the artifact, the permission mode, the name of the script, the id of the call, the hash of the command, and the confirmation.

The request is written before the user answers. The event `PostToolUse` of the harness fires after a tool call that ran. The hook registers itself on it. It confirms the request when the id of the call matches the id that the request holds. The rule of the state needs that confirmation: a phase of the version 2 with the status `approved` holds a request that a call confirmed.

The script refuses the status `approved` when the state holds no request, when the request was already used, when the hash of the request differs from the hash of the artifact now, when the phase holds no artifact, or when the mode of the request leaves no user. The refusal holds for every version of the state.

The hook returns the decision `deny` and writes no request in the modes `bypassPermissions` and `dontAsk`.

**Consequences:** The framework cannot prove that the user said yes. It proves that the user was asked, with which artifact, and under which mode, and that the call that was asked about ran. The permission dialog of the harness does the asking. When the harness returns the reason to the agent instead of opening the dialog, the phase waits. The approval needs the harness: a command that runs outside the harness writes no request, and the script refuses the approval. The rule ARCH-005 stays: the user approves the gate configuration.

## ADR-0017: The state carries its version

**Status:** accepted

**Context:** The schema of the state closes on every new key. The request of the approval is a new key of a phase. A task that runs when the shape changes must keep working, and the validators must know which rules apply to it.

**Decision:** The state carries the key `schema_version`. The value 1 means the shape of the framework before the request of the approval. The value 2 means the shape that holds the request. A state without the key is a state of the version 1. The script `migrate-state.py` raises a task to the version 2. It gives every approved phase a request that names the mode `migrated`.

**Consequences:** The validator of the state checks the rule of the request only for the version 2. The tasks of the version 1 stay valid. The migration records that the approval came before the request existed. The mode `migrated` leaves no user, so the script never treats such an approval as a human approval.

## ADR-0018: The rule of the approval lives in the function that writes the status

**Status:** accepted

**Context:** The rule of the request of the approval lived in the script `advance-state.py`. The script is a wrapper around the state. A path that does not run the script skipped the rule. The path of the import of the module `store` wrote the status `approved` into the state file. The path of the shell wrote the file with `sed`, with `tee`, or with `python -c`. The validator of the state asked the phase for a request of the approval. A request that a forged state held with the time of the confirmation passed that check. The suite of the tests of the gate declared fourteen cases and ran ten. The message of a suite held the number of the cases in the text, so nothing compared it with the number of the executed cases.

**Decision:** The module `transition.py` holds the rule of the approval and the rule of the transition. The function `apply_phase_status` is the only path that changes the status of a phase. The script `advance-state.py` calls it. The function `write_state_atomic` of the module `store` calls the check `check_written_state` before every write. A path that writes the state without the script cannot hold an approval that no request backs.

The hook writes the id of the call into the journal of the request and into the journal of the confirmation. The validator of the state checks that the journal of the phase `approved` holds the transition to the status and the confirmation of the hook with the id of the call that the request holds. A direct write of the state file holds no such record. The check of the pipeline fails.

The module `runner.py` holds the rule of the suites of the tests. The number of the executed cases must match the number of the declared cases. A suite that declares a count that it does not run fails. The count of the message of a suite comes from the list of the cases.

**Consequences:** The rule of the approval holds against the accidental write and against the ordinary bypass. The script refuses the status. The import of the module `transition` refuses the status. The import of the module `store` refuses the write. The command of the shell, of the module, and of the folder of the scripts refuses the status. The command of the task refuses the status. The suite `tests/test-approval-bypass.py` holds the cases of these paths.

The rule does not hold against a hostile agent. The agent works as the user and reads every file of the user, so a key and a signature give nothing. A hostile agent that writes the state file and forges the record of the confirmation leaves a trace in the journal, and the check of the pipeline fails. The framework gives the detection after the fact and not the prevention. The record ADR-0016 keeps its meaning: the framework proves that the user was asked and not that the user said yes.

The harness 2.1.339 opens the dialog of the permission in the mode `default` and in the mode `acceptEdits`. The mode `bypassPermissions` skips the dialog, and the hook denies the command because no user can answer it. The phase of such a task waits for the user, who runs the command in a terminal. The run of the task TASK-003 holds the record of the observation.

## ADR-0019: The framework holds no map of the paths of the project

**Status:** accepted

**Context:** The record ADR-0014 created the file `docs/architecture/domain-map.md` of the target project. The file holds the class of each path of the project: Core, Supporting, or Generic. The class tells the user how often the user reviews a pull request. The record ADR-0014 blocked every phase except `route` while the file missed or held the marker of the template.

The user read the file and saw no use. The map of a new project holds the template of the plugin, and the rows of the template name the paths of another project. The hook of the quick checks applied the rows of the template to the paths of the project of the user, because the hook read the rows of the file without a check of the marker. No agent of the plugin reads the file. The class of a path never reached an agent and never reached a gate. The file took a place in the worktree of every task and a question of the user in the first phase of every project.

**Decision:** The framework holds no map of the paths of the project. The command `task.py prepare-project` creates the folder `aisdlc/docs/tasks/` only. The module `aisdlc` holds no constant of the map and no function that reads it. The gate of a phase holds no blocker of the map. The hook of the quick checks prints no class of a path. The phase `route` asks the user for the text of the request and for the type and the size. The plugin holds no template of the map. The repository of the framework holds no map of its paths.

The record ADR-0014 keeps its wording. The amendment of the rule ADR-0004 removes the map from the list of the places that a script writes. The file `docs/architecture/domain-map.md` of a project that used the plugin holds no meaning. The user may delete it.

**Consequences:** The first phase of a project asks one question fewer. The gate of a phase blocks only the moves that the state forbids. The file `docs/architecture/domain-map.md` never enters the directory of a task. The review of a pull request holds no level from the class of a path. The user reviews every pull request of the paths that the exceptions of the rules name.

## ADR-0020: The user chooses the branch of the task

**Status:** accepted

**Context:** The framework created the branch `task/<TASK-ID>` and the worktree `.worktrees/<TASK-ID>` on its own. The user never saw the decision. The commits of the task landed in a folder that the user did not open. The user asked for a checkout in the root working directory.

**Decision:** The skill `task` asks where the work happens. The user stays on the branch of the root working directory or names a new branch. The agent checks the new branch out in the root working directory. The plugin creates no worktree. The command `task.py current-branch` prints the branch of the root. The command `task.py branch <TASK-ID> --branch <NAME>` records the branch and the base commit in the state file. The state of the task holds the optional fields `branch` and `base_commit`. The base commit is the commit the branch started from. The cleanup and the review compare the branch of the task against the base commit. The command `task.py worktree` and the command `task.py ff` go away. The script `aisdlc/scripts/create-worktree.sh` goes away. The module `aisdlc/scripts/worktree.py` keeps the helpers of the git. The agent `aisdlc:implementer` works in the root working directory and commits on the branch of the task.

**Consequences:** The work happens where the user looks. The user sees every commit. The branch of the task carries the name that the user chose. Two tasks of one repository cannot run at the same time. The user needs a second clone for the second task. The review reads the work of the task only, because the diff starts at the base commit.

## ADR-0021: The documents of a task live in `aisdlc/docs/tasks/`

**Status:** accepted

**Context:** The framework wrote the documents of a task into the folder `docs/tasks/` of the project. The folder `docs/` of the project holds the documents of the project. The plugin and the project used the same name for two different things.

**Decision:** The documents of a task live in `aisdlc/docs/tasks/<TASK-ID>/` of the project root. The constant `TASKS_DIR` of the module `aisdlc` names that path. The function `find_project_root` looks for the folder `aisdlc/docs/tasks` beside the folder `.git`. The command `task.py prepare-project` creates `aisdlc/docs/tasks/`. The hook `protect-paths.py` reads the same folder. The policy of the project names the protected paths of the tasks with the new path.

**Consequences:** The project keeps its own `docs/` for its own documents. The path of the plugin and the path of the project read the same. The folder `aisdlc/docs/tasks/` never enters the git of the repository of the framework. Every rule that named a path of a task changes with it.

## ADR-0022: The agent starts the next phase

**Status:** accepted

**Context:** The task stopped at every phase. The user typed the command of the next phase by hand. The handover marked the next phase as armed, and the user had to notice it and read it.

**Decision:** The flag `disable-model-invocation` comes off every phase skill. The flag stays on the skill `task`. The skill `task` starts the phase `route` of a new task. The skill `route` starts the first phase of the routing. The skill `enrich` starts the phase `research`. The other phases wait for the user. The skill calls the tool `Skill` with the name of the skill of the next phase and the task id. The hook `skill-gate.py` checks the gate of the phase before it runs. The agent starts a phase. The agent never approves a phase.

**Consequences:** The user types no command to move the task forward. The gate still blocks every phase that the state forbids. The user sees the block in the chat. The harness asks the user for the permission of the call. The project may allow the skills of the plugin in the file `.claude/settings.json`.

## ADR-0023: The phase enrich holds the context of the user

**Status:** accepted

**Context:** The user described the task in the chat of the first phase. The agent asked the questions one by one. The description of the user lived in the chat and it was lost after the phase. The research phase knew the brief and not the words of the user.

**Decision:** The phase `enrich` writes two files. The file `00-context.md` holds the context of the user. The section `## Context` holds the text. The section `## Source` holds the path of the file, or the word `chat`. The file `00-enrich.md` holds the brief. The phase `research` reads the context before the brief. The agent prepares the questions from the context and asks them all in one message. The agent gives a recommended answer with every question.

**Consequences:** The chain from the requirement to the criterion to the scenario stays. The context of the user survives the phase. The brief of a task without the context holds the acceptance criteria only. The validator of the artifacts checks the sections of the context file.

## ADR-0024: The artifacts exist as templates from the start

**Status:** accepted

**Context:** The task directory held the state file and the artifacts of the phases that ran. A phase that did not run left no file. The reader of the task directory could not tell which artifacts the task still owed.

**Decision:** The command `task.py new` writes the directory of the task, the state file, and a template of every artifact of the framework. The templates live in the folder `aisdlc/templates/`. One file per artifact. The file carries the same name as the artifact. The template holds the front matter of the phase, the sections that the validator requires, and the marker `<!-- aisdlc:template -->`. The gate blocks the phase that follows when the artifact of the predecessor holds a template. The phase `route` removes the templates of the phases that the routing skips.

**Consequences:** The task directory shows the artifacts that the task owes. A template never counts as a written artifact. The validator reads a template as a draft. The contract of the sections changes, so the templates change with it. The script `tests/validate-plugin.py` checks that they match.
