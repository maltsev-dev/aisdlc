# Domain Map

This file classifies the paths of the repository. The review policy uses the class.

## Classes

| Class | Meaning | Human review | Automation |
|---|---|---|---|
| Core | The code that gives the business its advantage. | Every PR | All gates, the architecture judge, the agent review |
| Supporting | The code that supports the Core. | About half of the PRs | All gates, the judge, the agent review |
| Generic | The code that everyone needs. | About 15% of the PRs | All gates, the agent review as the first line |

## The map

| Path | Class | Why |
|---|---|---|
| `scripts/` | Core | The gate logic decides the quality of every task. |
| `hooks/` | Core | The hooks run on every event of the agent. |
| `skills/` | Core | The skills define the phase contract. |
| `agents/` | Core | The agents define the permissions. |
| `schemas/` | Supporting | The schema holds the state contract. |
| `docs/architecture/` | Supporting | The knowledge base feeds the judge. |
| `docs/tasks/` | Generic | The task artifacts live until the end of the task. |
| `.github/workflows/` | Core | The pipeline is the last technical instance. |

## The exceptions

The user reviews these changes in every class.

- The authentication and the access rights.
- The payments and the money.
- The personal data.
- The data migrations.
- The public API and the contracts.
- The infrastructure as code.
- The configuration of the CI and of the gates.
- The PR with a red gate or a bypassed gate.

## The rule for the review level

The review level of a PR is the highest class among the changed paths. Core wins over Supporting. Supporting wins over Generic.
