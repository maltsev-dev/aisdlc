#!/usr/bin/env python3
"""Checks the router. The script holds the cases of the task types and the sizes."""

import json
import os
import subprocess
import sys
from pathlib import Path

TESTS = Path(__file__).resolve().parent
PLUGIN_ROOT = TESTS.parent / "aisdlc"
SCRIPTS = PLUGIN_ROOT / "scripts"

sys.path.insert(0, str(SCRIPTS))
import aisdlc  # noqa: E402
import runner  # noqa: E402
import importlib.util  # noqa: E402

ROUTER = SCRIPTS / "route-task.py"
spec = importlib.util.spec_from_file_location("route_task", ROUTER)
router = importlib.util.module_from_spec(spec)
spec.loader.exec_module(router)

PROFILES = router.load_profiles()

CHECKS = 8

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
        ("typo in the header", "small"),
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


def check_empty_request():
    """Check TC-05. The router refuses a task that holds no request."""
    errors = []
    import tempfile

    with tempfile.TemporaryDirectory() as temp:
        env = dict(os.environ, CLAUDE_PROJECT_DIR=temp)
        result = subprocess.run(
            [sys.executable, str(SCRIPTS / "task.py"), "new", "TASK-001"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            cwd=temp, env=env,
        )
        if result.returncode != 0:
            return [f"TC-05: the script task.py failed ({result.stderr.strip()})"]

        result = subprocess.run(
            [sys.executable, str(ROUTER), "--text", "", "--task", "TASK-001"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            cwd=temp, env=env,
        )
        if result.returncode != 2:
            errors.append(
                f"TC-05: the router returned the code {result.returncode} for a task with no request. "
                "The test expects the code 2"
            )
        if "request text is empty" not in result.stderr:
            errors.append(
                f"TC-05: the router reported '{result.stderr.strip()}'. "
                "The test expects the report 'request text is empty'"
            )
    return errors


def check_request_becomes_the_title():
    """Check TC-06. The router stores the request as the title of the task."""
    errors = []
    import tempfile

    with tempfile.TemporaryDirectory() as temp:
        env = dict(os.environ, CLAUDE_PROJECT_DIR=temp)
        result = subprocess.run(
            [sys.executable, str(SCRIPTS / "task.py"), "new", "TASK-001"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            cwd=temp, env=env,
        )
        if result.returncode != 0:
            return [f"TC-06: the script task.py failed ({result.stderr.strip()})"]

        result = subprocess.run(
            [sys.executable, str(ROUTER), "--text", "fix the login crash",
             "--task", "TASK-001", "--write"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            cwd=temp, env=env,
        )
        if result.returncode != 0:
            return [f"TC-06: the script route-task failed ({result.stderr.strip()})"]

        state_path = Path(temp) / "aisdlc" / "docs" / "tasks" / "TASK-001" / "state.json"
        state = json.loads(state_path.read_text(encoding="utf-8"))
        if state.get("title") != "fix the login crash":
            errors.append(
                f"TC-06: the title of the task is '{state.get('title')}'. "
                "The test expects 'fix the login crash'"
            )
    return errors


def check_word_boundary():
    """Check TC-07. The router matches a keyword at the boundary of a word.

    The word `explicit` holds no keyword `ci`, and the word `prefix` holds no
    keyword `fix`. The keyword `test` matches the word `tests`.
    """
    errors = []
    cases = [
        ("add an explicit decision to the parser", "feature"),
        ("write tests for the config parser", "tests"),
        ("update the dependency of the project", "chore"),
        ("document the readme of the plugin", "docs"),
    ]
    for text, expected in cases:
        actual, _ = router.classify_type(text, PROFILES)
        if actual != expected:
            errors.append(
                f"TC-07: the text '{text}' has the type '{actual}'. The test expects '{expected}'"
            )
    return errors


def check_routing():
    """Check TC-08. The routing holds a phase for every size and every type.

    The rules of the framework hold for every size. The list of the required
    phases of the profile and the list of the skipped phases act at every
    size. A large task of the type `bugfix` never runs the phase `design`. A
    task of the type `spike` never runs an empty phase list. A task of the type
    `refactor` runs the phase `qa-plan`.
    """
    errors = []
    phases, _ = router.compute_phases(PROFILES["bugfix"], "large")
    if "design" in phases:
        errors.append(
            f"TC-08: a large task of the type 'bugfix' runs the phase 'design'. "
            f"The test expects the phases {phases}"
        )
    if "research" not in phases or "qa-plan" not in phases:
        errors.append(
            f"TC-08: a large task of the type 'bugfix' lost a required phase. "
            f"The test expects the phases {phases}"
        )
    for size in ["small", "medium", "large"]:
        for name, profile in PROFILES.items():
            phases, _ = router.compute_phases(profile, size)
            if not phases:
                errors.append(
                    f"TC-08: the type '{name}' holds no phase at the size '{size}'. "
                    f"The test expects a phase list"
                )
            if "enrich" not in phases:
                errors.append(
                    f"TC-08: the type '{name}' holds no brief at the size '{size}'. "
                    f"The test expects the phase 'enrich'"
                )
    phases, _ = router.compute_phases(PROFILES["refactor"], "medium")
    if "qa-plan" not in phases:
        errors.append(
            f"TC-08: a task of the type 'refactor' runs no phase 'qa-plan'. "
            f"The test expects the phases {phases}"
        )
    return errors


def main():
    code = runner.run(
        "test-router",
        [
            check_type,
            check_phases,
            check_size,
            check_specialization,
            check_empty_request,
            check_request_becomes_the_title,
            check_word_boundary,
            check_routing,
        ],
        CHECKS,
    )
    return code


if __name__ == "__main__":
    sys.exit(main())
