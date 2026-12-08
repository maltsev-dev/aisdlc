#!/usr/bin/env python3
"""Checks the traceability chain: requirement, acceptance criterion, test scenario.

Every message carries the rule that it breaks and the form that passes.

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


def check_task(task_dir, write=False):
    errors = []
    state = aisdlc.load_state(task_dir)
    routing = (state or {}).get("routing") or {}
    active = routing.get("phases", [])
    if active and ("enrich" not in active or "plan" not in active):
        return errors, []
    order = aisdlc.active_phases(state or {})
    current = (state or {}).get("current_phase", "")
    if "plan" in order and aisdlc.is_before(state or {}, current, "plan"):
        return errors, []
    needs_qa = not active or "qa-plan" in active

    enrich = read(task_dir, "00-enrich.md")
    plan = read(task_dir, "06-plan.md")
    qa_plan = read(task_dir, "04-qa-plan.md")

    missing = []
    if enrich is None:
        missing.append("00-enrich.md")
    if plan is None:
        missing.append("06-plan.md")
    if needs_qa and qa_plan is None:
        missing.append("04-qa-plan.md")

    if missing:
        for name, phase in [("00-enrich.md", "enrich"), ("06-plan.md", "plan"), ("04-qa-plan.md", "qa-plan")]:
            if name in missing and not aisdlc.artifact_required(state or {}, phase):
                missing.remove(name)
        if missing:
            return (
                [
                    f"{task_dir.name}: the traceable artifacts are missing. "
                    f"The rule: the chain reads '00-enrich.md', '06-plan.md', and '04-qa-plan.md'"
                ],
                [],
            )
        return errors, []

    requirements = aisdlc.ids_in(enrich, aisdlc.REQ_PATTERN)
    plan_map = parse_plan_map(plan)
    if needs_qa:
        qa_map = parse_qa_map(qa_plan)
        scenario_ids = aisdlc.ids_in(
            aisdlc.section_text(qa_plan, "## Scenarios"), aisdlc.TC_PATTERN
        )
    else:
        qa_map = {}
        scenario_ids = []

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
        if not needs_qa:
            continue
        if ac not in qa_map:
            errors.append(
                f"{task_dir.name}: the QA plan does not cover {ac}. "
                f"The rule: the section '## Traceability' maps every criterion of the plan to its scenarios. "
                f"The form that passes: | {ac} | TC-01, TC-02 |"
            )
            continue
        if not qa_map[ac]:
            errors.append(
                f"{task_dir.name}: the criterion {ac} has no test scenario. "
                f"The rule: every criterion has at least one scenario"
            )
        for tc in qa_map[ac]:
            if tc not in scenario_ids:
                errors.append(
                    f"{task_dir.name}: the scenario {tc} does not exist in the QA plan. "
                    f"The rule: every id of the traceability table names a scenario of the section '## Scenarios'"
                )

    for ac in (qa_map if needs_qa else {}):
        if ac not in plan_map:
            errors.append(
                f"{task_dir.name}: the QA plan covers the unknown criterion {ac}. "
                f"The rule: the criteria of the QA plan come from the plan"
            )

    matrix = []
    for ac in sorted(plan_map):
        row = {"ac": ac, "reqs": plan_map[ac], "tcs": qa_map.get(ac, [])}
        status = "Covered" if row["tcs"] else "Missing"
        row["status"] = status
        matrix.append(row)

    if write and matrix:
        write_matrix(task_dir, matrix)

    return errors, matrix


def write_matrix(task_dir, matrix):
    lines = [
        "---",
        f"phase: qa-plan",
        f"task: {task_dir.name}",
        "inputs: [00-enrich.md, 06-plan.md]",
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


def main():
    write = "--write" in sys.argv
    tasks = aisdlc.find_tasks()
    if not tasks:
        print("validate-traceability: no task found")
        return 0

    errors = []
    for task_dir in tasks:
        task_errors, _ = check_task(task_dir, write)
        errors.extend(task_errors)

    for error in errors:
        print(f"ERROR: {error}")

    if errors:
        print(f"validate-traceability: FAILED ({len(errors)} errors)")
        return 1

    print(f"validate-traceability: OK ({len(tasks)} tasks)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
