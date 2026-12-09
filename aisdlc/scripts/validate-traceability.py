#!/usr/bin/env python3
"""Checks the traceability chain: requirement, acceptance criterion, test scenario.

Every message carries the rule that it breaks and the form that passes.
The validator splits the chain in two. The chain of the QA plan runs from the
criterion to the test scenario. The chain of the plan runs from the
requirement to the criterion and to the step. A check that could not run
reports the phase of the check and the reason.

Usage:
    python aisdlc/scripts/validate-traceability.py
    python aisdlc/scripts/validate-traceability.py --write
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aisdlc  # noqa: E402


def read(task_dir, file_name):
    path = task_dir / file_name
    if not path.is_file():
        return None
    return path.read_text(encoding="utf-8")


def parse_plan_map(text):
    """Return the map AC -> list of REQ from the cross-step criteria table."""
    mapping = {}
    section = aisdlc.section_text(text, "## Cross-step acceptance criteria")
    for row in aisdlc.table_rows(section):
        if len(row) < 3:
            continue
        ac = row[0]
        if not aisdlc.AC_PATTERN.fullmatch(ac):
            continue
        reqs = [item.strip() for item in aisdlc.REQ_PATTERN.findall(row[2])]
        mapping[ac] = sorted(set(reqs))
    return mapping


def parse_qa_map(text):
    """Return the map AC -> list of TC from the traceability table."""
    mapping = {}
    section = aisdlc.section_text(text, "## Traceability")
    for row in aisdlc.table_rows(section):
        if len(row) < 2:
            continue
        ac = row[0]
        if not aisdlc.AC_PATTERN.fullmatch(ac):
            continue
        tcs = [item.strip() for item in aisdlc.TC_PATTERN.findall(row[1])]
        mapping[ac] = sorted(set(tcs))
    return mapping


def check_qa_chain(task_dir, state):
    """Check the chain of the QA plan: the criterion to the test scenario.

    Return the errors and the skipped checks.
    """
    errors = []
    skipped = []
    active = ((state or {}).get("routing") or {}).get("phases") or []
    if active and "qa-plan" not in active:
        return errors, skipped

    qa_plan = read(task_dir, "04-qa-plan.md")
    if qa_plan is None:
        reason = (
            "the file 04-qa-plan.md is missing"
            if active
            else "the task holds no routing"
        )
        skipped.append(aisdlc.skipped_check("qa-plan", reason))
        return errors, skipped

    if aisdlc.artifact_is_template(task_dir, "04-qa-plan.md"):
        skipped.append(aisdlc.skipped_check("qa-plan", "the phase wrote no QA plan yet"))
        return errors, skipped

    qa_map = parse_qa_map(qa_plan)
    scenario_ids = aisdlc.ids_in(
        aisdlc.section_text(qa_plan, "## Scenarios"), aisdlc.TC_PATTERN
    )
    used = set()
    for ac, tcs in qa_map.items():
        if not tcs:
            errors.append(
                f"{task_dir.name}: the criterion {ac} has no test scenario. "
                f"The rule: every criterion has at least one scenario"
            )
        for tc in tcs:
            used.add(tc)
            if tc not in scenario_ids:
                errors.append(
                    f"{task_dir.name}: the scenario {tc} does not exist in the QA plan. "
                    f"The rule: every id of the traceability table names a scenario of the section '## Scenarios'"
                )
    for tc in scenario_ids:
        if tc not in used:
            errors.append(
                f"{task_dir.name}: the scenario {tc} covers no criterion. "
                f"The rule: every scenario of the section '## Scenarios' names a criterion of the table"
            )
    return errors, skipped


def check_full_chain(task_dir, state):
    """Check the chain of the plan: the requirement to the criterion.

    Return the errors and the skipped checks.
    """
    errors = []
    skipped = []
    active = ((state or {}).get("routing") or {}).get("phases") or []
    if active and ("enrich" not in active or "plan" not in active):
        return errors, skipped

    plan = read(task_dir, "06-plan.md")
    if plan is None:
        reason = "the file 06-plan.md is missing" if active else "the task holds no routing"
        skipped.append(aisdlc.skipped_check("plan", reason))
        return errors, skipped
    if aisdlc.artifact_is_template(task_dir, "06-plan.md"):
        skipped.append(aisdlc.skipped_check("plan", "the phase wrote no plan yet"))
        return errors, skipped
    enrich = read(task_dir, "00-enrich.md")
    if enrich is None:
        reason = "the file 00-enrich.md is missing" if active else "the task holds no routing"
        skipped.append(aisdlc.skipped_check("enrich", reason))
        return errors, skipped
    if aisdlc.artifact_is_template(task_dir, "00-enrich.md"):
        skipped.append(aisdlc.skipped_check("enrich", "the phase wrote no brief yet"))
        return errors, skipped

    requirements = aisdlc.ids_in(enrich, aisdlc.REQ_PATTERN)
    plan_map = parse_plan_map(plan)
    if not requirements:
        errors.append(
            f"{task_dir.name}: the enrich artifact has no REQ id. "
            f"The rule: every acceptance criterion of the enrich artifact gets the id 'REQ-001'"
        )
    for req in requirements:
        covering = [ac for ac, reqs in plan_map.items() if req in reqs]
        if not covering:
            errors.append(
                f"{task_dir.name}: the plan does not cover {req}. "
                f"The rule: the section '## Cross-step acceptance criteria' maps every criterion to its requirements. "
                f"The form that passes: | AC-1 | The statement of the criterion | {req} | S1 |"
            )
    for ac, reqs in plan_map.items():
        if not reqs:
            errors.append(
                f"{task_dir.name}: the criterion {ac} covers no requirement. "
                f"The rule: every row of the criteria table names the requirements of the criterion"
            )

    if not active or "qa-plan" in active:
        qa_plan = read(task_dir, "04-qa-plan.md")
        if qa_plan is not None:
            qa_map = parse_qa_map(qa_plan)
            for ac in plan_map:
                if ac not in qa_map:
                    errors.append(
                        f"{task_dir.name}: the QA plan does not cover {ac}. "
                        f"The rule: the section '## Traceability' maps every criterion of the plan to its scenarios. "
                        f"The form that passes: | {ac} | TC-01, TC-02 |"
                    )
            for ac in qa_map:
                if ac not in plan_map:
                    errors.append(
                        f"{task_dir.name}: the QA plan covers the unknown criterion {ac}. "
                        f"The rule: the criteria of the QA plan come from the plan"
                    )
    return errors, skipped


def build_matrix(task_dir):
    """Return the rows of the traceability matrix. Return an empty list when it misses."""
    state = aisdlc.load_state(task_dir)
    active = ((state or {}).get("routing") or {}).get("phases") or []
    if active and "plan" not in active:
        return []
    enrich = read(task_dir, "00-enrich.md")
    plan = read(task_dir, "06-plan.md")
    qa_plan = read(task_dir, "04-qa-plan.md")
    if enrich is None or plan is None:
        return []
    plan_map = parse_plan_map(plan)
    qa_map = parse_qa_map(qa_plan) if qa_plan is not None else {}
    matrix = []
    for ac in sorted(plan_map):
        row = {"ac": ac, "reqs": plan_map[ac], "tcs": qa_map.get(ac, [])}
        row["status"] = "Covered" if row["tcs"] else "Missing"
        matrix.append(row)
    return matrix


def check_task(task_dir, write=False):
    """Check the task. Return the errors and the skipped checks."""
    state = aisdlc.load_state(task_dir)
    errors, skipped = check_qa_chain(task_dir, state)
    more_errors, more_skipped = check_full_chain(task_dir, state)
    errors.extend(more_errors)
    skipped.extend(more_skipped)

    matrix = build_matrix(task_dir)
    if write and matrix:
        write_matrix(task_dir, matrix)

    return errors, skipped


def write_matrix(task_dir, matrix):
    lines = [
        "---",
        f"phase: plan",
        f"task: {task_dir.name}",
        "inputs: [00-enrich.md, 04-qa-plan.md, 06-plan.md]",
        "status: draft",
        "approved_by: null",
        "---",
        "",
        "# Traceability Matrix",
        "",
        "| Criterion | Requirements | Test scenarios | Status |",
        "|---|---|---|---|",
    ]
    for row in matrix:
        reqs = ", ".join(row["reqs"]) or "-"
        tcs = ", ".join(row["tcs"]) or "-"
        lines.append(f"| {row['ac']} | {reqs} | {tcs} | {row['status']} |")
    lines.append("")
    (task_dir / "traceability.md").write_text("\n".join(lines), encoding="utf-8")


def check_all():
    """Check every task. Return the errors and the skipped checks."""
    errors = []
    skipped = []
    for task_dir in aisdlc.find_tasks():
        task_errors, task_skipped = check_task(task_dir)
        errors.extend(task_errors)
        for record in task_skipped:
            record["task"] = task_dir.name
        skipped.extend(task_skipped)
    return errors, skipped


def main():
    write = "--write" in sys.argv
    tasks = aisdlc.find_tasks()
    if not tasks:
        print("validate-traceability: no task found")
        return 0

    errors = []
    skipped = []
    for task_dir in tasks:
        task_errors, task_skipped = check_task(task_dir, write)
        errors.extend(task_errors)
        for record in task_skipped:
            record["task"] = task_dir.name
        skipped.extend(task_skipped)

    for error in errors:
        print(f"ERROR: {error}")

    for record in skipped:
        print(f"SKIPPED: {record.get('task', '?')} {record['phase']} - {record['reason']}")

    if errors:
        print(f"validate-traceability: FAILED ({len(errors)} errors)")
        return 1

    print(f"validate-traceability: OK ({len(tasks)} tasks)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
