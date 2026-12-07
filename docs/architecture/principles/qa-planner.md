# Engineering Principles: qa-planner

This file is generated. It holds the rules of this role only.
Change the canonical file or the mapping, then run the splitter.

## 5. Testability by design

- Design the components so that the behaviour is testable alone.
- Make the dependencies explicit and replaceable.
- Test the observable behaviour, not the implementation details.
- Cover the business rules, the edge cases, and the failure paths.
- Treat a flaky test as a defect.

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
