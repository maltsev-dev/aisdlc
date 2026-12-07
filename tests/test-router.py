#!/usr/bin/env python3
"""Checks the router. The script holds the cases of the task types and the sizes."""

import sys
from pathlib import Path

TESTS = Path(__file__).resolve().parent
PLUGIN_ROOT = TESTS.parent / "aisdlc"
SCRIPTS = PLUGIN_ROOT / "scripts"

sys.path.insert(0, str(SCRIPTS))
import aisdlc  # noqa: E402
import importlib.util  # noqa: E402

ROUTER = SCRIPTS / "route-task.py"
spec = importlib.util.spec_from_file_location("route_task", ROUTER)
router = importlib.util.module_from_spec(spec)
spec.loader.exec_module(router)

PROFILES = router.load_profiles()

CASES = [
    ("fix the crash in the login form", "bugfix", "medium", "research"),
    ("add an export endpoint for the report", "feature", "medium", "qa-plan"),
    ("refactor the payment module to split the layers", "refactor", "medium", "design"),
    ("write tests for the config parser", "tests", "medium", "qa-plan"),
    ("update the readme with the install steps", "docs", "medium", "enrich"),
    ("bump the dependency to the next release", "chore", "medium", "enrich"),
    ("compare the queue providers for the report", "spike", "medium", "research"),
]


def check_type():
    """Check the type of every case."""
    errors = []
    for text, expected, _, _ in CASES:
        actual, _ = router.classify_type(text, PROFILES)
        if actual != expected:
            errors.append(f"the text '{text}' has the type '{actual}'. The test expects '{expected}'")
    return errors


def check_phases():
    """Check the phase list of every case."""
    errors = []
    for text, expected_type, expected_size, expected_phase in CASES:
        profile = PROFILES[expected_type]
        phases, _ = router.compute_phases(profile, expected_size)
        if expected_phase not in phases:
            errors.append(f"the type '{expected_type}' lacks the phase '{expected_phase}'")
        order = [phase for phase in aisdlc.PHASES if phase in phases]
        if order != phases:
            errors.append(f"the type '{expected_type}' has a phase list out of order")
    return errors


def check_size():
    """Check the size of every text."""
    errors = []
    cases = [
        ("typo in the header", "trivial"),
        ("change one file of the parser", "small"),
        ("migrate the database to the new engine", "large"),
        ("add an endpoint to the report", "medium"),
    ]
    for text, expected in cases:
        actual = router.classify_size(text)
        if actual != expected:
            errors.append(f"the text '{text}' has the size '{actual}'. The test expects '{expected}'")
    return errors


def check_specialization():
    """Check the specialization of a text."""
    errors = []
    profile = PROFILES["feature"]
    actual = router.classify_specialization("add a ui component for the checkout", profile)
    if actual != "frontend":
        errors.append(f"the text has the specialization '{actual}'. The test expects 'frontend'")
    actual = router.classify_specialization("add the database migration", profile)
    if actual != "backend":
        errors.append(f"the text has the specialization '{actual}'. The test expects 'backend'")
    return errors


def main():
    errors = []
    for check in [check_type, check_phases, check_size, check_specialization]:
        errors.extend(check())

    for error in errors:
        print(f"ERROR: {error}")

    if errors:
        print(f"test-router: FAILED ({len(errors)} errors)")
        return 1

    print(f"test-router: OK ({len(CASES)} cases)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
