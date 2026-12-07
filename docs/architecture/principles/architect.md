# Engineering Principles: architect

This file is generated. It holds the rules of this role only.
Change the canonical file or the mapping, then run the splitter.

## 4. SOLID and separation of concerns

- Give each module one clear responsibility.
- Keep the business logic apart from the infrastructure.
- Prefer the composition over the inheritance.
- Do not create an abstraction without a concrete need.
- Do not sacrifice the simplicity for a principle.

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

## 11. Repository awareness and architectural integrity

- Inspect the project before the change.
- Read the existing implementations and the tests before the new ones.
- Follow the architectural boundaries and the conventions of the project.
- Reuse the existing utilities, the services, and the infrastructure.
- Check whether the function already exists.
- Do not invent an API or a configuration option.
- Preserve the public contracts and the backward compatibility.
- Do not change the unrelated files.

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
