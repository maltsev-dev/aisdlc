#!/usr/bin/env python3
"""Checks the dependency graph of the plan and the order of the phase states.

Every message carries the rule that it breaks and the form that passes.
"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aisdlc  # noqa: E402

DEPENDS_PATTERN = re.compile(r"^-\s*depends_on:\s*\[(.*?)\]\s*$", re.MULTILINE)
CHECK_PATTERN = re.compile(r"^-\s*check:\s*(.+)$", re.MULTILINE)

STEP_FORMAT = "### Step <ID>: <name>"


def parse_steps(text):
    """Return the plan steps. Each step holds the id, the dependencies, and the check."""
    section = aisdlc.section_text(text, "## Steps")
    steps = []
    matches = list(aisdlc.STEP_PATTERN.finditer(section))
    for index, match in enumerate(matches):
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(section)
        body = section[start:end]
        depends = []
        dep_match = DEPENDS_PATTERN.search(body)
        if dep_match:
            depends = [item.strip() for item in dep_match.group(1).split(",") if item.strip()]
        check_match = CHECK_PATTERN.search(body)
        steps.append(
            {
                "id": match.group(1),
                "depends_on": depends,
                "check": check_match.group(1).strip() if check_match else "",
                "criteria": aisdlc.ids_in(body, aisdlc.AC_PATTERN),
            }
        )
    return steps


def has_cycle(steps):
    """Return True when the dependency graph has a cycle."""
    graph = {step["id"]: step["depends_on"] for step in steps}
    visiting = set()
    done = set()

    def walk(node):
        if node in visiting:
            return True
        if node in done:
            return False
        visiting.add(node)
        for parent in graph.get(node, []):
            if parent in graph and walk(parent):
                return True
        visiting.discard(node)
        done.add(node)
        return False

    return any(walk(step["id"]) for step in steps)


def check_graph(task_dir):
    errors = []
    skipped = []
    state = aisdlc.load_state(task_dir)
    routing = (state or {}).get("routing") or {}
    active = routing.get("phases", [])
    if active and "plan" not in active:
        return errors, skipped
    order = aisdlc.active_phases(state or {})
    current = (state or {}).get("current_phase", "")
    if "plan" in order and aisdlc.is_before(state or {}, current, "plan"):
        skipped.append(aisdlc.skipped_check("plan", "the phase plan did not start yet"))
        return errors, skipped

    plan_path = task_dir / "06-plan.md"
    if not plan_path.is_file():
        if aisdlc.artifact_required(state or {}, "plan"):
            return (
                [
                    f"{task_dir.name}: the file 06-plan.md is missing. "
                    f"The rule: the phase 'plan' owns the files '05-outline.md' and '06-plan.md'"
                ],
                skipped,
            )
        reason = "the file 06-plan.md is missing" if active else "the task holds no routing"
        skipped.append(aisdlc.skipped_check("plan", reason))
        return errors, skipped

    if aisdlc.is_template(plan_path):
        skipped.append(aisdlc.skipped_check("plan", "the phase wrote no plan yet"))
        return errors, skipped

    text = plan_path.read_text(encoding="utf-8")
    steps = parse_steps(text)
    if not steps:
        return (
            [
                f"{task_dir.name}: the plan has no step. "
                f"The rule: the section '## Steps' holds at least one step in the format '{STEP_FORMAT}'"
            ],
            skipped,
        )

    ids = [step["id"] for step in steps]
    if len(ids) != len(set(ids)):
        errors.append(
            f"{task_dir.name}: the step ids are not unique. "
            f"The rule: every step of the plan has its own id"
        )

    for step in steps:
        if not step["check"]:
            errors.append(
                f"{task_dir.name}: the step '{step['id']}' has no check command. "
                f"The rule: every step carries the line '- check: <the command that proves the step>'"
            )
        if not step["criteria"]:
            errors.append(
                f"{task_dir.name}: the step '{step['id']}' has no acceptance criterion. "
                f"The rule: every step carries the line '- covers: AC-n'"
            )
        for parent in step["depends_on"]:
            if parent not in ids:
                errors.append(
                    f"{task_dir.name}: the step '{step['id']}' depends on the unknown step '{parent}'. "
                    f"The rule: a dependency names a step of the plan"
                )

    if has_cycle(steps):
        errors.append(
            f"{task_dir.name}: the dependency graph has a cycle. "
            f"The rule: the graph of the steps holds no cycle"
        )

    return errors, skipped


def check_states(task_dir):
    errors = []
    state = aisdlc.load_state(task_dir)
    if state is None:
        return [
            f"{task_dir.name}: the file state.json is missing or invalid. "
            f"The rule: every task holds a readable state.json"
        ]

    phases = state.get("phases", {})
    order = aisdlc.active_phases(state)
    for name in order:
        phase = phases.get(name, {})
        status = phase.get("status")
        if status in ["approved", "completed"]:
            for previous in aisdlc.predecessors(name, state):
                prev_status = phases.get(previous, {}).get("status")
                if prev_status not in ["approved", "completed", "skipped"]:
                    errors.append(
                        f"{task_dir.name}: the phase '{name}' is approved but the phase "
                        f"'{previous}' is '{prev_status}'. "
                        f"The rule: a phase starts after its predecessor is approved, completed, or skipped"
                    )
    return errors


def check_all():
    """Check every task. Return the errors and the skipped checks."""
    errors = []
    skipped = []
    for task_dir in aisdlc.find_tasks():
        task_errors, task_skipped = check_graph(task_dir)
        errors.extend(task_errors)
        errors.extend(check_states(task_dir))
        for record in task_skipped:
            record["task"] = task_dir.name
        skipped.extend(task_skipped)
    return errors, skipped


def main():
    tasks = aisdlc.find_tasks()
    if not tasks:
        print("validate-phase-graph: no task found")
        return 0

    errors = []
    skipped = []
    for task_dir in tasks:
        task_errors, task_skipped = check_graph(task_dir)
        errors.extend(task_errors)
        errors.extend(check_states(task_dir))
        for record in task_skipped:
            record["task"] = task_dir.name
        skipped.extend(task_skipped)

    for error in errors:
        print(f"ERROR: {error}")

    for record in skipped:
        print(f"SKIPPED: {record.get('task', '?')} {record['phase']} - {record['reason']}")

    if errors:
        print(f"validate-phase-graph: FAILED ({len(errors)} errors)")
        return 1

    print(f"validate-phase-graph: OK ({len(tasks)} tasks)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
