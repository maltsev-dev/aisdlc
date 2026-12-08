#!/usr/bin/env python3
"""Runs the cases of a suite of the tests.

The runner holds one rule: the number of the executed cases must match the
number of the declared cases. A suite that declares a count that it does not
run fails. The rule keeps a green suite honest.

Every case returns a list of errors. An empty list means that the case passed.
The runner prints the errors of every case and the number of the executed
cases.

It uses the standard library only.
"""


def run(name, cases, declared):
    """Run the cases of a suite. Return the exit code of the suite.

    The function runs every case of the list. It fails when the number of the
    executed cases differs from the number of the declared cases.
    """
    errors = []
    executed = 0
    for check in cases:
        executed += 1
        errors.extend(check())

    if executed != declared:
        errors.append(
            f"the suite declares {declared} cases and runs {executed} cases. "
            f"The rule: the number of the executed cases must match the number of the declared cases"
        )

    for error in errors:
        print(f"ERROR: {error}")

    if errors:
        print(f"{name}: FAILED ({len(errors)} errors)")
        return 1

    print(f"{name}: OK ({executed} cases)")
    return 0
