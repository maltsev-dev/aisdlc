# Architecture Rules

This file is the knowledge base of the agent `arch-judge`. The file stays short. Every rule changes the behaviour of the agent.

## Rule format

| Field | Content |
|---|---|
| Id | The stable id of the rule. |
| Statement | One checkable statement. |
| Good | The example that passes. |
| Bad | The example that fails. |
| Check | The deterministic check or the judge. |
| Owner | The person who keeps the rule current. |
| Source | The ADR, the incident, or the review that produced the rule. |

A rule that never fires within a quarter becomes a removal candidate. A fact that the code already shows does not belong here.

## Rules

| Id | Statement | Check | Owner | Source |
|---|---|---|---|---|
| ARCH-001 | A module never imports the private part of another module. | Judge | architecture owner | ADR-0005 |
| ARCH-002 | The dependency direction follows the layers. The domain never depends on the delivery. | Judge | architecture owner | ADR-0005 |
| ARCH-003 | A public contract changes only with an ADR. | Judge | architecture owner | ADR-0006 |
| ARCH-004 | The framework scripts never write outside the task directories, the root working directory on the branch of the task, the folder `.claude/aisdlc/` of the sessions, the locks, and the launcher, and the temporary folder outside the repository. | Deterministic | framework owner | ADR-0004, ADR-0013, ADR-0014 |
| ARCH-005 | The gate configuration and the QA plan never change without the user approval. | Deterministic | framework owner | ADR-0007 |
| ARCH-006 | A phase artifact holds no implementation code. Only the interface signatures. | Judge | framework owner | ADR-0003 |
| ARCH-007 | The agents read the architecture knowledge base before the change. | Judge | architecture owner | ADR-0008 |
| ARCH-008 | The cleanup removes only the files that the branch of the task added since its base commit. | Deterministic | framework owner | ADR-0013, ADR-0020 |
| ARCH-009 | A gate that could not check blocks the phase. | Deterministic | framework owner | ADR-0015 |
| ARCH-010 | The status `approved` needs a request. The request names the mode of the session and the confirmation. | Deterministic | framework owner | ADR-0016 |
| ARCH-011 | An artifact that holds the marker of a template blocks the phase that follows it. | Deterministic | framework owner | ADR-0024 |
| ARCH-012 | The work happens on the branch of the task in the root working directory. The plugin creates no worktree. | Deterministic | framework owner | ADR-0020 |
| ARCH-013 | The agent starts the next phase with the call of the tool `Skill`. The agent never approves a phase. | Judge | framework owner | ADR-0022 |

## Good and bad examples

### ARCH-001

```python
# good
from billing.public import Invoice

# bad
from billing.internal.ledger import post_entry
```

### ARCH-002

```python
# good
class OrderService:
    def __init__(self, repository: OrderRepository) -> None: ...

# bad
class OrderService:
    def __init__(self, psycopg_pool: ConnectionPool) -> None: ...
```

### ARCH-011

```text
# good
the phase research wrote 02-research.md. The file holds no marker of a template.

# bad
the file 02-research.md still holds the marker <!-- aisdlc:template -->. The phase design must not start.
```

### ARCH-012

```text
# good
the agent runs in the root working directory on the branch task/TASK-001.

# bad
the agent runs in the worktree .worktrees/TASK-001. The plugin creates no worktree.
```

## Known gaps

- The framework ships no deterministic architecture test. The rules ARCH-001 and ARCH-002 rest on the judge.
- The judge has no calibration set yet. The accuracy of the judge is unmeasured.
- The gate of a phase checks the phases that run before it. The exit gate of a phase, which checks the phase itself, is not built yet.
- The rule ARCH-012 has no check of the harness. The framework cannot prove that the agent stayed in the root working directory.
