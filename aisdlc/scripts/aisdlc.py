#!/usr/bin/env python3
"""Shared helpers for the AISDLC validators.

The module holds the phase order, the artifact contract, and the parsers.
The validators import it. It uses the standard library only.
"""

import json
import os
import re
from pathlib import Path

def find_project_root():
    """Return the root of the project of the user.

    The variable of the harness wins. Then the current directory and its
    parents. The scripts of the plugin run from the folder of the plugin, so
    they take the project of the user from the current directory. The tasks
    and the artifacts stay in the project of the user. The folder of the plugin
    never holds a task.
    """
    env = os.environ.get("CLAUDE_PROJECT_DIR", "").strip()
    if env and Path(env).is_dir():
        return Path(env)
    cwd = Path.cwd()
    for candidate in [cwd, *cwd.parents]:
        if (candidate / ".git").exists() or (candidate / "docs" / "tasks").is_dir():
            return candidate
    return cwd


ROOT = find_project_root()
TASKS_DIR = ROOT / "docs" / "tasks"
PLUGIN_ROOT = Path(__file__).resolve().parents[1]
DOMAIN_MAP_TEMPLATE = PLUGIN_ROOT / "docs" / "architecture" / "domain-map-template.md"


def ensure_project_layout():
    """Prepare the project of the user. Return the list of the created paths.

    The function creates the folder of the tasks and the domain map of the
    project. The plugin holds the template of the map. The map of the project
    wins over the template.
    """
    created = []
    if not TASKS_DIR.is_dir():
        TASKS_DIR.mkdir(parents=True, exist_ok=True)
        created.append(str(TASKS_DIR))
    target = ROOT / "docs" / "architecture" / "domain-map.md"
    if not target.is_file() and DOMAIN_MAP_TEMPLATE.is_file():
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(DOMAIN_MAP_TEMPLATE.read_text(encoding="utf-8"), encoding="utf-8")
        created.append(str(target))
    return created

PHASES = [
    "enrich",
    "research",
    "design",
    "qa-plan",
    "plan",
    "implement",
    "verify",
]

STATUSES = [
    "pending",
    "queued",
    "in_progress",
    "review_required",
    "approved",
    "rejected",
    "blocked",
    "completed",
    "skipped",
]

TERMINAL_STATUSES = ["approved", "completed", "skipped"]

TASK_STATUSES = ["active", "blocked", "completed", "cancelled"]

ARTIFACTS = {
    "enrich": ["00-enrich.md"],
    "research": ["01-questions.md", "02-research.md"],
    "design": ["03-design.md"],
    "qa-plan": ["04-qa-plan.md"],
    "plan": ["05-outline.md", "06-plan.md"],
    "implement": ["06-implement.md"],
    "verify": ["07-review.md"],
}

REQUIRED_SECTIONS = {
    "00-enrich.md": [
        "## Goal",
        "## Constraints",
        "## Out of scope",
        "## Acceptance criteria",
        "## Assumptions",
        "## Open questions",
    ],
    "01-questions.md": ["## Questions"],
    "02-research.md": ["## Facts", "## Constraints", "## Risks"],
    "03-design.md": [
        "## Current state",
        "## Target state",
        "## Diagrams",
        "## Contracts",
        "## Decisions",
        "## Open questions",
    ],
    "04-qa-plan.md": ["## Scenarios", "## Traceability", "## Coverage target"],
    "05-outline.md": ["## Phases", "## Checkpoints", "## Dependencies"],
    "06-plan.md": ["## Steps", "## Cross-step acceptance criteria"],
    "06-implement.md": ["## Steps", "## Commands and results"],
    "07-review.md": [
        "## Commands and results",
        "## Findings",
        "## Requirement coverage",
        "## Not covered",
    ],
}

REQ_PATTERN = re.compile(r"\bREQ-\d+\b")
AC_PATTERN = re.compile(r"\bAC-\d+\b")
TC_PATTERN = re.compile(r"\bTC-\d+\b")
STEP_PATTERN = re.compile(r"^###\s+Step\s+(\S+?):", re.MULTILINE)
SOURCE_PATTERN = re.compile(r"`([^`\n]+):(\d+)`")


def find_tasks():
    """Return the sorted task directories."""
    if not TASKS_DIR.is_dir():
        return []
    return sorted(p for p in TASKS_DIR.iterdir() if p.is_dir())


def load_state(task_dir):
    """Return the parsed state.json. Return None when the file is missing or broken."""
    path = task_dir / "state.json"
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None


def read_front_matter(path):
    """Return the front-matter of a Markdown file. Return an empty dict when it has none."""
    if not path.is_file():
        return {}
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---"):
        return {}
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    meta = {}
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if ":" not in line:
            continue
        key, _, value = line.partition(":")
        meta[key.strip()] = value.strip().strip("'\"")
    return meta


def parse_list(value):
    """Parse a front-matter list value. Return a list of strings."""
    value = value.strip()
    if value.startswith("[") and value.endswith("]"):
        inner = value[1:-1].strip()
        if not inner:
            return []
        return [item.strip().strip("'\"") for item in inner.split(",") if item.strip()]
    return [value] if value else []


def find_sections(text):
    """Return the level-two headings of a Markdown text. Each heading keeps its marks."""
    return re.findall(r"^##\s+.+$", text, re.MULTILINE)


def section_text(text, heading):
    """Return the text under a level-two heading. Return an empty string when it is missing."""
    lines = text.splitlines()
    start = None
    for index, line in enumerate(lines):
        if line.strip() == heading:
            start = index + 1
            break
    if start is None:
        return ""
    body = []
    for line in lines[start:]:
        if line.startswith("## "):
            break
        body.append(line)
    return "\n".join(body)


def table_rows(text):
    """Return the rows of every Markdown table. Each row is a list of cells."""
    rows = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|"):
            continue
        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        if all(set(cell) <= set("-: ") for cell in cells):
            continue
        rows.append(cells)
    return rows


def ids_in(text, pattern):
    """Return the sorted unique ids of a pattern."""
    return sorted(set(pattern.findall(text)))


def artifact_path(task_dir, file_name):
    return task_dir / file_name


def content_hash(path):
    """Return the SHA-256 prefix of a file. Return None when the file is missing."""
    import hashlib

    if not path.is_file():
        return None
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    return digest[:16]


def phase_index(name):
    """Return the position of a phase. Return -1 when the phase is unknown."""
    if name in PHASES:
        return PHASES.index(name)
    return -1


def active_phases(state):
    """Return the phases of the routing. Return the full phase list without a routing."""
    routing = state.get("routing") or {}
    phases = routing.get("phases")
    if isinstance(phases, list) and phases:
        return [phase for phase in PHASES if phase in phases]
    return list(PHASES)


def allowed_transition(current, target, state=None):
    """Return True when the task may move from the current phase to the target phase.

    The task moves forward to the next phase of the routing. The task moves back
    when the gate of the current phase is red. The red phase gives the work back
    to the phase that must change.
    """
    if target not in PHASES:
        return False
    if current == target:
        return True
    order = active_phases(state) if state else list(PHASES)
    if current not in order or target not in order:
        return False
    if order.index(target) == order.index(current) + 1:
        return True
    phases = (state or {}).get("phases") or {}
    current_status = (phases.get(current) or {}).get("status")
    if current_status == "review_required":
        return order.index(target) < order.index(current)
    return False


MAX_ATTEMPTS = 3


def attempts_of(state, phase):
    """Return the number of the attempts of the phase."""
    phase_state = (state.get("phases") or {}).get(phase) or {}
    try:
        return int(phase_state.get("attempts", 0))
    except (TypeError, ValueError):
        return 0


def return_phase(state, phase):
    """Return the phase that produced the artifact of the phase. Return an empty string."""
    order = active_phases(state)
    if phase not in order:
        return ""
    previous = order[: order.index(phase)]
    for name in reversed(previous):
        status = (state.get("phases") or {}).get(name, {}).get("status")
        if status == "review_required":
            return name
    return ""


def predecessors(phase, state=None):
    """Return the phases that must finish before the phase starts."""
    order = active_phases(state) if state else list(PHASES)
    if phase not in order:
        return []
    return order[: order.index(phase)]


def next_phase(phase, state=None):
    """Return the phase that follows the phase in the routing. Return an empty string."""
    order = active_phases(state) if state else list(PHASES)
    if phase not in order:
        return ""
    index = order.index(phase)
    if index + 1 >= len(order):
        return ""
    return order[index + 1]
