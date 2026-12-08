#!/usr/bin/env python3
"""Checks the runner of the suites of the tests.

The runner holds the rule that the number of the executed cases must match the
number of the declared cases. The cases below check the rule itself.

It uses the standard library only.
"""

import contextlib
import io
import sys
from pathlib import Path

TESTS = Path(__file__).resolve().parent

sys.path.insert(0, str(TESTS))
import runner  # noqa: E402

CASES = 2


def no_error():
    """Return an empty list of errors."""
    return []


def run_probe(declared):
    """Run a probe suite of the runner. Return the code and the output.

    The function holds the output of the probe, so the log of the repository
    shows the result of the suite and not the result of the probe.
    """
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        code = runner.run("test-runner-probe", [no_error, no_error], declared)
    return code, buffer.getvalue()


def check_match():
    """Check TC-53. The runner passes a suite that runs the declared cases."""
    errors = []
    code, _ = run_probe(2)
    if code != 0:
        errors.append(
            f"TC-53: the runner returned the code {code} for a suite that runs the declared cases. "
            f"The test expects the code 0"
        )
    return errors


def check_mismatch():
    """Check TC-54. The runner fails a suite that declares more cases than it runs."""
    errors = []
    code, output = run_probe(3)
    if code != 1:
        errors.append(
            f"TC-54: the runner returned the code {code} for a suite that declares three cases "
            f"and runs two. The test expects the code 1"
        )
    if "the number of the executed cases must match" not in output:
        errors.append(
            f"TC-54: the runner reported '{output.strip()}'. "
            f"The test expects a report that names the rule"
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
