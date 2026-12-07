# Engineering Principles

These principles apply to every agent of the framework. The agents name the rules that matter for their phase.

The agents read one extract per role. The extract lives in `principles/<role>.md`. The mapping of the roles lives in `principles-roles.json`. The script `split-principles.py` generates the extracts. Run it with `--write` after a change here.

The agents read one extract per role. The extract lives in `principles/<role>.md`. The mapping of the roles lives in `principles-roles.json`. The script `split-principles.py` generates the extracts. Run it with `--write` after a change here.

## 1. Code quality and consistency

- Follow the conventions and the style guide of the language.
- Respect the naming, the formatting, and the directory structure of the project.
- Prefer the readable and the explicit over the clever and the compact.
- Use the existing formatters, linters, and static analysis tools.

## 2. Self-documenting code and meaningful comments

- Let the structure and the names explain the behaviour.
- Write the reason, not the restatement of the code.
- Document the business rules, the constraints, and the trade-offs.
- Remove the outdated and the misleading comments.
- Update the documentation when the change invalidates it.

## 3. Defensive programming and reliability

- Validate the input at the system boundaries.
- Use guard clauses and explicit preconditions.
- Handle the expected errors. Propagate the unexpected errors with the context.
- Never swallow an exception. Never return a misleading success.
- Release the resources. Apply the timeouts. Retry only the transient failures.
- Do not retry a non-idempotent operation without a proven safety.

## 4. SOLID and separation of concerns

- Give each module one clear responsibility.
- Keep the business logic apart from the infrastructure.
- Prefer the composition over the inheritance.
- Do not create an abstraction without a concrete need.
- Do not sacrifice the simplicity for a principle.

## 5. Testability by design

- Design the components so that the behaviour is testable alone.
- Make the dependencies explicit and replaceable.
- Test the observable behaviour, not the implementation details.
- Cover the business rules, the edge cases, and the failure paths.
- Treat a flaky test as a defect.

## 6. Balanced abstraction and complexity

- Add an interface when it gives a real benefit: the replaceability or the isolation.
- Avoid the wrappers, the factories, and the adapter layers without a need.
- Do not build a generic framework for one use case.
- Prefer the simplest design that does not block the foreseeable change.

## 7. Design patterns and established solutions

- Use a pattern only when it solves a named problem.
- Prefer the established library over the custom implementation.
- Do not reinvent the infrastructure of the project.
- Do not add a dependency without a clear justification.
- Follow the architectural patterns that the project already uses.

## 8. Explicit dependencies and state management

- Avoid the global mutable state and the hidden dependencies.
- Pass the dependencies explicitly. Keep the configuration apart from the logic.
- Make the state transitions explicit and predictable.
- Watch the concurrency, the shared state, and the race conditions.
- Define the ownership and the lifecycle of the long-lived resources.

## 9. Continuous refactoring and scope control

- Improve the code that you touch. Keep the refactoring near the task.
- Preserve the existing behaviour unless the task changes it.
- Do not make an unrelated architectural change.
- Do not change the working code to match a personal preference.
- Never introduce an unrequested breaking change.

## 10. Security by default

- Treat every external input as untrusted.
- Validate the data at the trust boundaries with an explicit schema.
- Use the parameterized queries and the safe ORM operations.
- Apply the context-appropriate output encoding.
- Enforce the authentication and the authorization separately.
- Apply the least privilege to the users, the services, the agents, and the tools.
- Never hardcode a credential, a key, or a token.
- Never expose a secret in a log, an error, or a response.
- Fail closed when a security decision cannot be verified.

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

## 13. Verification and evidence-based completion

- Never assume that the code is correct because it compiles.
- Run the relevant tests after the implementation.
- Run the formatting, the linting, the type check, and the static analysis.
- Verify the integration points and the affected workflows.
- Read the final diff for the unintended changes and the regressions.
- Investigate a failure instead of ignoring it.
- State the reason when a test cannot run.
- Never claim that the tests passed without the evidence of a run.
- Report the remaining limitations and the unverified assumptions.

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
