# Domain Model

## Task

A task is one unit of work. It has an id, a title, a status, and a current phase.

| Field | Type | Meaning |
|---|---|---|
| `task_id` | string | The id of the task. It matches the directory name. |
| `title` | string | The short goal of the task. It holds the request of the user. |
| `status` | string | `active`, `blocked`, `completed`, or `cancelled`. |
| `current_phase` | string | The phase that runs now. |
| `branch` | string | The branch where the work happens. The name comes from the user. The field is optional. |
| `base_commit` | string | The commit the branch started from. The cleanup and the review compare against it. The field is optional. |
| `phases` | object | The state of each phase. |
| `routing` | object | The task type, the size, and the phase list of the task. |
| `journal` | list | One entry per transition. |

The task directory lives in `aisdlc/docs/tasks/<TASK-ID>/` of the project root.

## Routing

The phase `/aisdlc:route` sets the routing before the first phase.

| Field | Type | Meaning |
|---|---|---|
| `type` | string | The task type: feature, bugfix, refactor, tests, docs, chore, or spike. |
| `size` | string | The size: trivial, small, medium, or large. |
| `phases` | list | The phases of the task. The list keeps the phase order. |
| `skipped_phases` | list | The phases that do not run. Their status is `skipped`. |
| `specialization` | string | The specialization of the task: backend, frontend, or generic. |
| `phase_notes` | object | The extra rule of a phase for this task type. |
| `label` | string | The name of the type of the task. |
| `scores` | object | The number of the hits of every type. |
| `decided_at` | string | The time of the decision of the router. |

## Phase state

| Field | Type | Meaning |
|---|---|---|
| `status` | string | The state of the phase. |
| `artifact` | string | The file that holds the result. |
| `inputs` | list | The artifacts that the phase reads. |
| `depends_on` | list | The phases that must finish first. |
| `approved_by` | string | The person who approved the phase. |
| `approved_at` | string | The time of the approval. |
| `content_hash` | string | The hash of the artifact at the approval. |
| `commit` | string | The commit slice of the implementation. |
| `approval_request` | object | The request of the user: the time, the hash of the artifact, the permission mode, and the name of the script. |

## Phase status

| Status | Meaning |
|---|---|
| `pending` | The phase does not start yet. |
| `queued` | The phase is armed. The agent calls the phase with the tool `Skill`. The user may call it by hand. |
| `in_progress` | The phase runs now. |
| `review_required` | The gate rejected the artifact. The task returns to the phase. |
| `approved` | The user approved the artifact. |
| `completed` | The gate of the phase passed. The phase needs no decision of the user. |
| `rejected` | The user rejected the artifact. |
| `blocked` | The phase cannot run. |
| `skipped` | The routing leaves the phase out. |

```mermaid
stateDiagram-v2
    [*] --> pending
    pending --> queued
    queued --> in_progress
    in_progress --> review_required
    review_required --> approved
    review_required --> rejected
    approved --> completed
    pending --> blocked
    in_progress --> blocked
    blocked --> pending
```

## The transition rules

1. The agent creates the artifact and proposes the transition.
2. The script checks the artifact and the criteria.
3. The human gate sets `approved` for the phases that need the decision. The phases `enrich`, `design`, `plan`, and `verify` need the decision.
4. The status `completed` closes the phases `research`, `qa-plan`, and `implement`. The script refuses it for every other phase.
5. A phase may not be skipped.
6. A change of an approved artifact invalidates the dependent phases.
7. Every transition adds a journal entry.

## Artifact

An artifact is the output of a phase. The next phase reads it. The front-matter holds the phase, the task, the inputs, the status, and the approver.

| Phase | Files |
|---|---|
| enrich | `00-context.md`, `00-enrich.md` |
| research | `01-questions.md`, `02-research.md` |
| design | `03-design.md` |
| qa-plan | `04-qa-plan.md` |
| plan | `05-outline.md`, `06-plan.md` |
| implement | `06-implement.md` |
| verify | `07-review.md` |

The file `00-context.md` holds the context of the user. The file `00-enrich.md` holds the brief.

## Template

A template is the empty form of an artifact. The command `task.py new` writes one template per artifact into the task directory.

| Property | Meaning |
|---|---|
| The marker | The line `<!-- aisdlc:template -->`. It sits under the front matter. |
| The status | The header holds `draft` and the approver `null`. |
| The gate | A phase whose predecessor holds a template stays blocked. |

The phase `route` removes the templates of the phases that the routing skips.

## Id

| Id | Meaning | Where |
|---|---|---|
| `REQ-001` | A requirement from the enrich phase. | `00-enrich.md` |
| `AC-1` | An acceptance criterion. | `06-plan.md`, `04-qa-plan.md` |
| `TC-01` | A test scenario. | `04-qa-plan.md` |
| `S1` | A step of the plan. | `06-plan.md` |
| `ARCH-001` | An architecture rule. | `docs/architecture/architecture-rules.md` |

The chain is `REQ` to `AC` to `TC`. The script `validate-traceability.py` checks it.
