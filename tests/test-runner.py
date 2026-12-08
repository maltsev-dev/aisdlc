#!/usr/bin/env python3
"""Checks the runner of the suites of the tests.

The runner holds the rule that the number of the executed cases must match the
number of the declared cases. The cases below check the rule itself.

It uses the standard library only.
"""

import sys
from pathlib import Path

TESTS = Path(__file__).resolve().parent

sys.path.insert(0, str(TESTS))
import runner  # noqa: E402

CASES = 2


def no_error():
    """Return an empty list of errors."""
    return []


def check_match():
    """Check TC-53. The runner passes a suite that runs the declared cases."""
    errors = []
    code = runner.run("test-runner-probe", [no_error, no_error], 2)
    if code != 0:
        errors.append(
            f"TC-53: the runner returned the code {code} for a suite that runs the declared cases. "
            f"The test expects the code 0"
        )
    return errors


def check_mismatch():
    """Check TC-54. The runner fails a suite that declares more cases than it runs."""
    errors = []
    code = runner.run("test-runner-probe", [no_error, no_error], 3)
    if code != 1:
        errors.append(
            f"TC-54: the runner returned the code {code} for a suite that declares three cases "
            f"and runs two. The test expects the code 1"
        )
    return errors


def main():
    code = runner.run(
        "test-runner",
        [
            check_match,
            check_mismatch,
        ],
        CASES,
    )
    return code


if __name__ == "__main__":
    sys.exit(main())
