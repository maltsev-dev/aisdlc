# Engineering Principles: researcher

This file is generated. It holds the rules of this role only.
Change the canonical file or the mapping, then run the splitter.

## 11. Repository awareness and architectural integrity

- Inspect the project before the change.
- Read the existing implementations and the tests before the new ones.
- Follow the architectural boundaries and the conventions of the project.
- Reuse the existing utilities, the services, and the infrastructure.
- Check whether the function already exists.
- Do not invent an API or a configuration option.
- Preserve the public contracts and the backward compatibility.
- Do not change the unrelated files.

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
