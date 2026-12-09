#!/usr/bin/env python3
"""Checks the artifacts of every task.

The script checks the front-matter, the required sections, and the source links.
Every message carries the rule that it breaks and the form that passes.
"""

import ntpath
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aisdlc  # noqa: E402

HEADER_KEYS = ["phase", "task", "inputs", "status", "approved_by"]


def normalize(value):
    """Return the name of the approver. Return None when the value holds no name."""
    if value is None:
        return None
    text = str(value).strip().strip("'\"")
    if text in ["", "null", "None"]:
        return None
    return text


def check_task(task_dir):
    errors = []
    skipped = []
    state = aisdlc.load_state(task_dir)
    if state is None:
        return (
            [f"{task_dir.name}: the file state.json is missing or invalid. The rule: the task holds a readable state.json"],
            [],
        )

    phases = state.get("phases", {})
    for phase_name, file_names in aisdlc.ARTIFACTS.items():
        phase = phases.get(phase_name, {})
        status = phase.get("status")
        files = phase.get("artifacts") or list(file_names)

        if status == "skipped":
            continue

        missing = []
        for file_name in files:
            path = aisdlc.artifact_path(task_dir, file_name)
            if status in ["pending", "queued", "blocked", "in_progress"]:
                if path.is_file() and path.stat().st_size == 0:
                    errors.append(
                        f"{task_dir.name}: the file '{file_name}' is empty. "
                        f"The rule: a phase in progress holds a draft of its artifact"
                    )
                if not path.is_file():
                    missing.append(file_name)
                    continue
            elif not path.is_file():
                errors.append(
                    f"{task_dir.name}: the file '{file_name}' is missing. "
                    f"The rule: the phase '{phase_name}' owns the file '{file_name}'. "
                    f"It must exist when the phase leaves the status 'pending'"
                )
                continue

            text = path.read_text(encoding="utf-8")
            meta = aisdlc.read_front_matter(path)
            if not meta:
                errors.append(
                    f"{task_dir.name}: the file '{file_name}' has no front-matter. "
                    f"The header holds the keys {', '.join(HEADER_KEYS)}"
                )
                continue

            if (
                status in aisdlc.WRITTEN_STATUSES
                and aisdlc.TEMPLATE_MARKER in text
                and not aisdlc.artifact_is_untouched(task_dir, file_name)
            ):
                errors.append(
                    f"{task_dir.name}: the file '{file_name}' holds the marker of the template. "
                    f"The rule: the phase '{phase_name}' wrote its artifact. "
                    f"The file holds no marker. The marker is '{aisdlc.TEMPLATE_MARKER}'"
                )

            if status in ["approved", "completed"] and aisdlc.TEMPLATE_MARKER in text:
                errors.append(
                    f"{task_dir.name}: the file '{file_name}' holds the marker of the template "
                    f"while the phase '{phase_name}' holds the status '{status}'. "
                    f"The rule: a closed phase wrote its artifact. "
                    f"The file holds no marker. The marker is '{aisdlc.TEMPLATE_MARKER}'"
                )

            if meta.get("phase") != phase_name:
                errors.append(
                    f"{task_dir.name}: the file '{file_name}' declares the phase '{meta.get('phase')}'. "
                    f"The rule: the header names the phase that owns the file. The phase is '{phase_name}'"
                )
            if meta.get("task") != task_dir.name:
                errors.append(
                    f"{task_dir.name}: the file '{file_name}' declares the task '{meta.get('task')}'. "
                    f"The rule: the header names the task of the directory. The task is '{task_dir.name}'"
                )

            front_status = meta.get("status")
            expected_status = "approved" if status in ["approved", "completed"] else "draft"
            if front_status not in ["draft", "approved"]:
                errors.append(
                    f"{task_dir.name}: the file '{file_name}' has the unknown status '{front_status}'. "
                    f"The rule: the status of the header is 'draft' or 'approved'"
                )
            elif front_status != expected_status:
                errors.append(
                    f"{task_dir.name}: the file '{file_name}' holds the status '{front_status}'. "
                    f"The phase '{phase_name}' has the status '{status}'. "
                    f"The rule: the header mirrors the status of the phase. The test expects '{expected_status}'"
                )
            expected_by = normalize(phase.get("approved_by"))
            if normalize(meta.get("approved_by")) != expected_by:
                errors.append(
                    f"{task_dir.name}: the file '{file_name}' holds the approved_by "
                    f"'{meta.get('approved_by')}'. The phase '{phase_name}' holds '{expected_by}'. "
                    f"The rule: the header names the approver of the phase"
                )

            sections = aisdlc.find_sections(text)
            required_sections = aisdlc.REQUIRED_SECTIONS.get(file_name, [])
            for required in required_sections:
                if required not in sections:
                    errors.append(
                        f"{task_dir.name}: the file '{file_name}' lacks '{required}'. "
                        f"The rule: the file holds the sections {', '.join(required_sections)}"
                    )

        if missing:
            skipped.append(
                aisdlc.skipped_check(
                    phase_name, f"the file {', '.join(missing)} is missing"
                )
            )

    return errors, skipped


SUGGESTION_PATTERN = re.compile(
    r"\b(should|recommend|propose|suggest|better to|ought to|we can|let us)\b", re.IGNORECASE
)

def looks_like_path(value):
    """Return True when the text names a path of a file.

    The rule of the sources reads a backticked text that ends with a number.
    The text `postgres:5432` holds no path. The rule reads a path only when
    the text holds a separator or a point, and holds no space.
    """
    text = str(value).strip()
    if not text or " " in text:
        return False
    return "/" in text or "." in text


def check_research_blindness(task_dir):
    """Check that the research artifact holds facts and no proposals."""
    errors = []
    path = task_dir / "02-research.md"
    if not path.is_file():
        return errors
    text = path.read_text(encoding="utf-8")
    for heading in aisdlc.find_sections(text):
        body = aisdlc.section_text(text, heading)
        for line in body.splitlines():
            match = SUGGESTION_PATTERN.search(line)
            if match:
                errors.append(
                    f"{task_dir.name}: the research artifact holds a proposal in the word "
                    f"'{match.group(0)}' in the section '{heading}'. "
                    f"The rule: the report holds the facts of the live code. It never proposes a solution"
                )
    return errors


def check_sources(task_dir):
    errors = []
    research = task_dir / "02-research.md"
    if not research.is_file():
        return errors
    text = research.read_text(encoding="utf-8")
    for rel_path, line in aisdlc.SOURCE_PATTERN.findall(text):
        if not looks_like_path(rel_path):
            continue
        source = Path(rel_path)
        # The term 'ntpath.isabs' catches an absolute Windows path on a POSIX system.
        # The check then behaves the same on every platform.
        if source.is_absolute() or source.drive or source.root or ntpath.isabs(rel_path):
            errors.append(
                f"{task_dir.name}: the source '{rel_path}' sits outside the project. "
                f"The rule: every fact carries a `path:line` link to a file of the project"
            )
            continue
        target = (aisdlc.ROOT / source).resolve()
        root = aisdlc.ROOT.resolve()
        if not target.is_relative_to(root):
            errors.append(
                f"{task_dir.name}: the source '{rel_path}' sits outside the project. "
                f"The rule: every fact carries a `path:line` link to a file of the project"
            )
            continue
        if not target.is_file():
            errors.append(
                f"{task_dir.name}: the source '{rel_path}' does not exist. "
                f"The rule: every fact carries a `path:line` link to a live file"
            )
            continue
        lines = target.read_text(encoding="utf-8", errors="replace").splitlines()
        number = int(line)
        if number < 1 or number > len(lines):
            errors.append(
                f"{task_dir.name}: the source '{rel_path}:{number}' has no such line. "
                f"The file holds {len(lines)} lines"
            )
    return errors


def check_review_findings(task_dir):
    """Check that the review artifact names the count of the open findings."""
    errors = []
    path = aisdlc.artifact_path(task_dir, "07-review.md")
    if not path.is_file():
        return errors
    if aisdlc.open_findings(path) is None:
        errors.append(
            f"{task_dir.name}: the file '07-review.md' holds no count of the open findings. "
            f"The rule: the section '## Findings' holds the line 'open-findings: <count>'"
        )
    return errors


def check_all():
    """Check every task. Return the errors and the skipped checks."""
    errors = []
    skipped = []
    for task_dir in aisdlc.find_tasks():
        task_errors, task_skipped = check_task(task_dir)
        errors.extend(task_errors)
        errors.extend(check_research_blindness(task_dir))
        errors.extend(check_sources(task_dir))
        errors.extend(check_review_findings(task_dir))
        for record in task_skipped:
            record["task"] = task_dir.name
        skipped.extend(task_skipped)
    return errors, skipped


def main():
    tasks = aisdlc.find_tasks()
    if not tasks:
        print("validate-artifacts: no task found")
        return 0

    errors, skipped = check_all()

    for error in errors:
        print(f"ERROR: {error}")

    for record in skipped:
        print(f"SKIPPED: {record.get('task', '?')} {record['phase']} - {record['reason']}")

    if errors:
        print(f"validate-artifacts: FAILED ({len(errors)} errors)")
        return 1

    print(f"validate-artifacts: OK ({len(tasks)} tasks)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
