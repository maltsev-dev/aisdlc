# Engineering Principles: operator

This file is generated. It holds the rules of this role only.
Change the canonical file or the mapping, then run the splitter.

## 9. Continuous refactoring and scope control

- Improve the code that you touch. Keep the refactoring near the task.
- Preserve the existing behaviour unless the task changes it.
- Do not make an unrelated architectural change.
- Do not change the working code to match a personal preference.
- Never introduce an unrequested breaking change.

## 11. Repository awareness and architectural integrity

- Inspect the project before the change.
- Read the existing implementations and the tests before the new ones.
- Follow the architectural boundaries and the conventions of the project.
- Reuse the existing utilities, the services, and the infrastructure.
- Check whether the function already exists.
- Do not invent an API or a configuration option.
- Preserve the public contracts and the backward compatibility.
- Do not change the unrelated files.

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
