#!/usr/bin/env python3
"""Routes the task to a phase sequence.

Usage:
    python ${CLAUDE_PLUGIN_ROOT}/scripts/route-task.py --text "<the request>" [--task TASK-001] [--type bugfix] [--size small] [--write]
"""

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aisdlc  # noqa: E402
import store  # noqa: E402

PROFILES_DIR = Path(__file__).resolve().parents[1] / "profiles"

SIZE_PHASES = {
    "small": ["enrich", "plan", "implement", "verify"],
    "medium": ["enrich", "research", "plan", "implement", "verify"],
    "large": list(aisdlc.PHASES),
}

SIZE_KEYWORDS = {
    "trivial": ["typo", "one line", "single line", "опечатка", "одна строка"],
    "small": ["small", "one file", "single file", "local change", "маленьк", "одном файле"],
    "large": [
        "migrate",
        "migration",
        "rewrite",
        "redesign",
        "new service",
        "across the codebase",
        "whole project",
        "миграц",
        "переписать",
        "редизайн",
        "по всему проекту",
    ],
}

TASK_ID_PATTERN = re.compile(r"^TASK-\d+$")


def load_profiles():
    """Return the profiles of the task types."""
    profiles = {}
    for path in sorted(PROFILES_DIR.glob("*.json")):
        profiles[path.stem] = json.loads(path.read_text(encoding="utf-8"))
    return profiles


def keyword_pattern(keyword):
    """Return the regex of a keyword.

    The regex matches the keyword at the boundary of a word. The word `prefix`
    holds no keyword `fix`, and the word `explicit` holds no keyword `ci`. The
    regex accepts the plural of an English keyword, so the keyword `test`
    matches the word `tests`. The regex of a Russian keyword accepts up to
    three letters of the ending, so the keyword `зависимост` matches the word
    `зависимости`.
    """
    escaped = re.escape(keyword)
    if re.search(r"[а-яё]", keyword):
        return r"(?<!\w)" + escaped + r"[^\W\d_]{0,3}(?!\w)"
    if keyword.endswith("y"):
        return r"(?<!\w)" + re.escape(keyword[:-1]) + r"(?:y|ies)(?!\w)"
    return r"(?<!\w)" + escaped + r"(?:s|es|ies)?(?!\w)"


def hits(text, keywords):
    """Return the number of the keyword hits.

    The function counts every keyword of the list that the text holds. The
    keyword must stand at the boundary of a word.
    """
    count = 0
    for keyword in keywords:
        if re.search(keyword_pattern(keyword), text):
            count += 1
    return count


def classify_type(text, profiles):
    """Return the task type and the score of every type."""
    lowered = text.lower()
    scores = {name: hits(lowered, profile["keywords"]) for name, profile in profiles.items()}
    best = max(scores, key=lambda name: (scores[name], name == "feature"))
    return best, scores


def classify_size(text, explicit=None):
    """Return the size of the task.

    The size `trivial` has no phase list of its own. A task of that size runs
    the phases of the size `small`. The task keeps a brief and a plan, so that
    the phase `implement` holds a step.
    """
    if explicit:
        return "small" if explicit == "trivial" else explicit
    lowered = text.lower()
    for size in ["trivial", "large", "small"]:
        if hits(lowered, SIZE_KEYWORDS[size]):
            return "small" if size == "trivial" else size
    return "medium"


def classify_specialization(text, profile):
    """Return the specialization of the task. Return an empty string when it stays generic."""
    lowered = text.lower()
    scores = {name: hits(lowered, words) for name, words in profile.get("specializations", {}).items()}
    if not scores:
        return ""
    best = max(scores, key=lambda name: scores[name])
    return best if scores[best] > 0 else ""


def compute_phases(profile, size):
    """Return the phase list and the skipped phase list.

    The list `required_phases` of the profile holds the phases that the type
    of the task needs. The list `skipped_phases` holds the phases that the type
    of the task never runs. The size holds the minimum of the work. The
    routing holds the union of the list of the profile and the list of the
    size. The rule holds for every size, so a large task of the type `bugfix`
    never runs the phase `design`.
    """
    required = set(profile["required_phases"])
    skipped = set(profile["skipped_phases"])
    phases = []
    for phase in aisdlc.PHASES:
        if phase in skipped:
            continue
        if phase in required or phase in SIZE_PHASES[size]:
            phases.append(phase)
    skipped_list = [phase for phase in aisdlc.PHASES if phase not in phases]
    return phases, skipped_list


def remove_templates(task_dir, routing):
    """Remove the templates of the phases that the routing skips.

    The function removes a file only when the file holds the marker of a
    template. A file that the phase wrote stays.
    """
    removed = []
    for name in aisdlc.PHASES:
        if name in routing["phases"]:
            continue
        for file_name in aisdlc.ARTIFACTS.get(name, []):
            path = task_dir / file_name
            if not path.is_file():
                continue
            if not aisdlc.is_template(path):
                continue
            path.unlink()
            removed.append(file_name)
    return removed


def write_routing(task_dir, routing, request=""):
    """Store the routing decision in the state file and mark the skipped phases.

    The function stores the request text as the title of the task when the
    title holds no request. The title is the request of the task. The function
    takes the lock of the task, so that it never loses a write of another
    session.
    """
    state_path = task_dir / "state.json"
    task_id = Path(task_dir).name

    with store.task_lock(task_id):
        state = json.loads(state_path.read_text(encoding="utf-8"))
        state["routing"] = routing
        if aisdlc.schema_version(state) < aisdlc.STATE_VERSION:
            state["schema_version"] = aisdlc.STATE_VERSION
        state["updated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%d")

        title = (state.get("title") or "").strip()
        if request and title == state.get("task_id", ""):
            state["title"] = request

        phases = state.setdefault("phases", {})
        for name in aisdlc.PHASES:
            phase = phases.setdefault(name, {"artifact": None, "inputs": [], "depends_on": []})
            if name in routing["phases"]:
                if phase.get("status") == "skipped":
                    phase["status"] = "pending"
            else:
                if phase.get("status") in [None, "pending", "in_progress", "blocked"]:
                    phase["status"] = "skipped"

        route = phases.setdefault(
            aisdlc.ROUTE,
            {
                "status": "in_progress",
                "artifact": None,
                "inputs": [],
                "depends_on": [],
                "approved_by": None,
                "approved_at": None,
                "content_hash": None,
                "commit": None,
                "notes": "",
                "attempts": 0,
            },
        )
        if route.get("status") not in ["in_progress", "review_required"]:
            route["status"] = "in_progress"

        state["current_phase"] = aisdlc.ROUTE

        store.write_state_atomic(state_path, state)

    remove_templates(task_dir, routing)


def main():
    parser = argparse.ArgumentParser(description="Route the task to a phase sequence.")
    parser.add_argument("--text", default="")
    parser.add_argument("--task", default=None)
    parser.add_argument("--type", default=None)
    parser.add_argument("--size", default=None, choices=list(SIZE_PHASES) + ["trivial"])
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()

    profiles = load_profiles()
    if args.type and args.type not in profiles:
        print(f"route-task: the type '{args.type}' is unknown", file=sys.stderr)
        return 2

    if args.task and not TASK_ID_PATTERN.match(str(args.task)):
        print(
            f"route-task: the task id '{args.task}' is invalid. "
            f"The rule: the id of a task holds the form 'TASK-001'",
            file=sys.stderr,
        )
        return 2

    text = args.text
    title = ""
    if args.task:
        state = aisdlc.load_state(aisdlc.TASKS_DIR / args.task)
        if state is None:
            print(f"route-task: the task '{args.task}' has no valid state.json", file=sys.stderr)
            return 2
        title = state.get("title", "")
        if title == args.task:
            title = ""
        text = f"{title} {text}".strip()

    if not text:
        print(
            "route-task: the request text is empty. "
            "The router needs the request of the user. "
            "Give the text with the flag --text.",
            file=sys.stderr,
        )
        return 2

    task_type, scores = classify_type(text, profiles)
    if args.type:
        task_type = args.type
    size = classify_size(text, args.size)
    profile = profiles[task_type]
    phases, skipped = compute_phases(profile, size)
    specialization = classify_specialization(text, profile)

    routing = {
        "type": task_type,
        "label": profile["label"],
        "size": size,
        "phases": phases,
        "skipped_phases": skipped,
        "specialization": specialization,
        "phase_notes": profile.get("phase_notes", {}),
        "scores": scores,
        "decided_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }

    if args.write:
        if not args.task:
            print("route-task: the flag --write needs the flag --task", file=sys.stderr)
            return 2
        write_routing(aisdlc.TASKS_DIR / args.task, routing, args.text.strip())

    print(f"type: {task_type} ({profile['label']})")
    print(f"size: {size}")
    print(f"phases: {', '.join(phases)}")
    print(f"skipped: {', '.join(skipped) if skipped else 'none'}")
    print(f"specialization: {specialization if specialization else 'generic'}")
    for phase, note in profile.get("phase_notes", {}).items():
        if phase in phases:
            print(f"note {phase}: {note}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
