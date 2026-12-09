# Contributing

Thank you for the work on the framework. This file holds the practical rules of a contribution. The code of conduct holds the rules of the behavior. The security policy holds the report of a defect.

## The parts of the repository

| Path | Content |
|---|---|
| `aisdlc/` | The plugin. It holds the skills, the agents, the hooks, the scripts, the templates, and the schemas. |
| `docs/` | The documentation of the framework. `docs/ARCHITECTURE.md` is the entry point. |
| `aisdlc/docs/` | The policy and the knowledge base of the framework. |
| `tests/` | The checks of the framework. Every suite builds its fixture in a temporary directory. |
| `tests/mutation/` | The harness of the mutation testing. It finds the weak places of the coverage. |
| `.github/workflows/` | The pipeline. It runs the checks on every pull request. |

The framework holds no task of its own. The tasks of the users live in their own repository.

## The requirements

| Requirement | Note |
|---|---|
| Python 3.12 | The pipeline uses this version. The scripts use the standard library only. |
| Git Bash or a POSIX shell | The wrappers in `aisdlc/hooks/` and the scripts in `tests/` run under Bash. |
| Claude Code | The plugin loads with `claude --plugin-dir aisdlc`. |

The project adds no dependency. A pull request that adds a library needs a discussion before the work starts.

## The first run

Clone the repository and run the checks:

```bash
git clone https://github.com/maltsev-dev/aisdlc.git
cd aisdlc
bash tests/run-checks.sh
```

The script prints one line per check. It runs the validators and the test suites. It writes no file of the repository. The script fixes the root of the project, so a run from another folder checks the same project.

The script `tests/pre-commit.sh` runs the same checks. It also checks the whitespace of the diff. Run it before every commit.

The harness of the mutation testing lives under `tests/mutation/`. The pipeline does not run it. The developer runs it when the coverage of the checks needs a new look:

```bash
bash tests/mutation/run-mutation.sh
```

The harness changes one place of the source at a time and runs the checks against the change. A change that no check sees names a weak place of the coverage. The run holds 1524 mutants over the core of the plugin and takes hours. The run fails when the score of the mutation sits under the limit.

## The way of work

The repository maintains itself with the framework that it holds. A contributor uses the same workflow.

1. Open an issue. The form for a defect and the form for a proposal sit in `.github/ISSUE_TEMPLATE/`.
2. Create a branch. The name holds the topic, for example `feat/router-size` or `fix/hook-path`.
3. Run the phase of the framework that matches the change. Load the plugin with `claude --plugin-dir aisdlc` and start the skill `/aisdlc:task`.
4. Run the checks. Commit each step of the plan on the branch.
5. Open a pull request. Fill the template.

A small change needs no task. A change of a skill, an agent, a hook, a script, a schema, or a template needs a design before the code.

## The rules of the code

The rules live in [aisdlc/docs/architecture/engineering-principles.md](aisdlc/docs/architecture/engineering-principles.md). The file holds the rules of the engineers of the framework. The agents read the same file.

The rules that matter most in the day to day work:

- Solve the task with the smallest change. Do not refactor the project.
- Read the code, the tests, and the conventions before the change.
- Never claim that something works without the result of a command.
- Treat every external input as untrusted. Never read a credential file unless the user agrees.
- The agent must not change the configuration of a gate or the QA scenarios.

The code of Python uses the standard library only. The code of the shell stays POSIX. The wrappers `aisdlc/hooks/*.sh` must run under `sh` on macOS and on Linux.

## The rules of the documentation

- The contract of the framework lives in the code. The file `aisdlc/scripts/aisdlc.py` holds the phases, the statuses, the artifacts, and the required sections. Do not repeat the contract in the Markdown.
- The documentation follows the phase contract in `aisdlc/docs/phase-contract.md`.
- One sentence holds one idea. The text names one term for each concept.
- The English text of the framework follows the rules of [asd-ste100](https://www.asd-ste100.org/). One sentence holds one idea. Prefer the active voice. The text names no marketing adjective.

## The generated files

Three files hold generated content. Never change them by hand.

| File | The command that regenerates it |
|---|---|
| `aisdlc/docs/architecture/principles/*.md` | `python tests/split-principles.py --write` |
| `aisdlc/docs/tasks/*/traceability.md` | `python aisdlc/scripts/validate-traceability.py --write` |
| `aisdlc/docs/tasks/*/state.json` | `python aisdlc/scripts/advance-state.py` |

The pipeline regenerates the files and fails when the diff shows a change. Change the source of the file, then run the command.

## The protected paths

These paths carry the trust of the framework. The user reviews every change of them.

| Path | Why it is protected |
|---|---|
| `.claude/settings.json` | The file holds the permissions of the harness. |
| `.claude/aisdlc-policy.json` | The file holds the list of the protected paths. |
| `.github/workflows/` | The pipeline runs on every push. |
| `aisdlc/docs/architecture/engineering-principles.md` | The agents read this file. It holds their policy. |
| `aisdlc/docs/tasks/*/04-qa-plan.md` | The bar of the test scenarios. |
| `aisdlc/docs/tasks/*/state.json` | The state of a task. |
| `aisdlc/docs/tasks/*/traceability.md` | The matrix of the traceability. |

A pull request that changes a protected path needs a note in the pull request. The maintainer reviews it by hand.

## The commits

The subject line names the change in the imperative. The body explains what changed and why.

```text
Fix the path of the state file in the hook

The hook searched for the state file in the folder of the plugin. The
task of the user lives in the project of the user. The script of the
project root finds the file now.
```

The body holds the reason for the change. A commit that fixes a defect names the defect. A commit that adds a feature names the behavior of the feature.

An agent adds this trailer to the commit:

```text
Co-Authored-By: Claude Code <noreply@anthropic.com>
```

## The pull requests

- One pull request holds one topic. A pull request that mixes a fix and a refactoring makes the review longer.
- Fill the template. The maintainer reads the summary, the type of the change, and the result of the checks.
- The pipeline must pass. The maintainer merges the pull request. A contributor never merges their own work.
- The maintainer reviews every pull request of this repository by hand.
- The maintainer writes the commit message of a merge. A contributor never writes it.

## The reports of a defect

Use the issue form for a defect. The form holds the version, the area, the steps to reproduce, and the output. Remove every credential and every personal data from the output.

Read [SECURITY.md](SECURITY.md) before you report a defect that touches the permissions of an agent or the code that runs on every event.

## The license

The project holds the MIT license. See [LICENSE](LICENSE). A contribution uses the same license.
