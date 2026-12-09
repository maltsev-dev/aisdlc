# Security Policy

## The supported versions

The project publishes one line of releases. The maintainer backports a fix to the last released version when the fix protects the users of that version.

| Version | Supported |
|---|---|
| 0.10.x | Yes |
| < 0.10 | No |

The branch `main` holds the next release. A report against `main` is valid. A report against an old tag is valid only when the defect still holds in the current release.

## The report of a defect

Do not open a public issue for a security defect. A public issue tells everyone about the defect before the fix exists.

Use one of these channels:

- The private advisory of GitHub. Open the page [Security Advisories](https://github.com/maltsev-dev/aisdlc/security/advisories/new) and use the button `Report a vulnerability`.
- The email `chemyl.inc@gmail.com`. Use the subject `security`.

Both channels reach the same maintainer. The advisory channel keeps the conversation inside the access control of GitHub. The email channel stays open for a report that has no GitHub account.

## The content of a report

A report holds these items:

- The type of the defect. For example, a command injection, a path traversal, a forged approval, or a secret that the scripts print.
- The affected version. The version of the plugin and the commit of the repository.
- The description of the defect. The step that the defect needs.
- The steps that reproduce the defect. The commands and the expected input.
- The impact. The action that an attacker gains.
- The log or the output. Remove every credential and every personal data first.

A report without the steps to reproduce still helps. The maintainer asks for the missing items.

## The response

The maintainer follows these steps.

1. The maintainer acknowledges the report within 3 days.
2. The maintainer sends the first assessment within 7 days. The assessment names the severity and the affected paths.
3. The maintainer publishes a fix or names the date of the fix. The fix goes into the next release.
4. The maintainer credits the reporter in the release notes, unless the reporter asks not to be named.

The maintainer does not promise a date of the fix before the assessment.

## The disclosure

The maintainer controls the moment of the public disclosure. The rule holds:

- The defect stays private until the fix ships.
- The reporter may publish at any time after the fix ships. The maintainer does not object to that publication.
- The maintainer never asks the reporter to keep the defect secret after the fix ships.

## The scope

The following parts of the project hold a security risk.

| Part | Why it matters |
|---|---|
| `aisdlc/hooks/` | The hooks run on every event of the agent. They act with the permissions of the user. |
| `aisdlc/scripts/` | The scripts read the repository and write the state of a task. |
| `aisdlc/skills/` | The skills instruct the agent. A wrong instruction changes the work of the agent. |
| `aisdlc/agents/` | The agents write files and run commands. |
| `.github/workflows/` | The pipeline runs on every push and on every pull request. |
| `.claude/settings.json` | The file holds the permissions of the harness. |

The following parts do not hold a security risk:

- The documentation under `docs/` and under `aisdlc/docs/`.
- The templates under `aisdlc/templates/`. They hold text.

## The security model of the framework

The framework holds a security model in [aisdlc/docs/architecture/security-model.md](aisdlc/docs/architecture/security-model.md). It names the trust boundaries, the protections, and the known gaps. Read it before you report a defect that concerns the permissions of an agent.

## The report of a broken gate

A gate of the framework that accepts a broken artifact is a defect. Report it as a defect. It is not a security defect unless it lets a party bypass an approval that only the user may give.
