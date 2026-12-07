# Engineering Principles: arch-judge

This file is generated. It holds the rules of this role only.
Change the canonical file or the mapping, then run the splitter.

## 4. SOLID and separation of concerns

- Give each module one clear responsibility.
- Keep the business logic apart from the infrastructure.
- Prefer the composition over the inheritance.
- Do not create an abstraction without a concrete need.
- Do not sacrifice the simplicity for a principle.

## 8. Explicit dependencies and state management

- Avoid the global mutable state and the hidden dependencies.
- Pass the dependencies explicitly. Keep the configuration apart from the logic.
- Make the state transitions explicit and predictable.
- Watch the concurrency, the shared state, and the race conditions.
- Define the ownership and the lifecycle of the long-lived resources.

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
