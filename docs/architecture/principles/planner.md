# Engineering Principles: planner

This file is generated. It holds the rules of this role only.
Change the canonical file or the mapping, then run the splitter.

## 6. Balanced abstraction and complexity

- Add an interface when it gives a real benefit: the replaceability or the isolation.
- Avoid the wrappers, the factories, and the adapter layers without a need.
- Do not build a generic framework for one use case.
- Prefer the simplest design that does not block the foreseeable change.

## 9. Continuous refactoring and scope control

- Improve the code that you touch. Keep the refactoring near the task.
- Preserve the existing behaviour unless the task changes it.
- Do not make an unrelated architectural change.
- Do not change the working code to match a personal preference.
- Never introduce an unrequested breaking change.

## 12. Production readiness and operational reliability

- Consider the behaviour under the load, the partial failure, and the outage.
- Define the timeout, the retry, the cancellation, and the resource behaviour.
- Make the distributed operations safe against the duplicate execution.
- Use the idempotency for the operations that may repeat.
- Define the transaction boundaries and the consistency guarantees.
- Log the structured context. Add the metrics where they give an operational value.
- Never log the sensitive data.
- Keep the health checks and the graceful shutdown correct.
- Plan the backward-compatible migrations and the deployment order.

## Final priorities

When the principles conflict, use this order.

1. Correctness over cleverness.
2. Security over convenience.
3. Reliability over superficial simplicity.
4. Explicit behaviour over hidden assumptions.
5. The consistency with the existing architecture over the personal preferences.
6. The minimal change over the unnecessary refactoring.
7. The verified result over the confident claim.
8. The maintainability over the premature optimization.

## Definition of done

The code is complete when it satisfies the requirements, respects the existing architecture, handles the relevant failure paths, has the appropriate tests, passes the available checks, and introduces no known regression.
