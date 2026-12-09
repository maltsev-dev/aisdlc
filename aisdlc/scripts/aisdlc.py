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
        if (candidate / ".git").exists() or (candidate / "aisdlc" / "docs" / "tasks").is_dir():
            return candidate
    return cwd


ROOT = find_project_root()
TASKS_DIR = ROOT / "aisdlc" / "docs" / "tasks"
PLUGIN_ROOT = Path(__file__).resolve().parents[1]
TEMPLATES_DIR = PLUGIN_ROOT / "templates"

TEMPLATE_MARKER = "<!-- aisdlc:template -->"


def ensure_project_layout():
    """Prepare the project of the user. Return the list of the created paths.

    The function creates the folder of the tasks. It creates nothing else.
    """
    created = []
    if not TASKS_DIR.is_dir():
        TASKS_DIR.mkdir(parents=True, exist_ok=True)
        created.append(str(TASKS_DIR))
    return created


def is_template(path):
    """Return True when the file holds the marker of a template.

    The template of an artifact holds no result yet. The gate of the phase
    that follows reads the marker. A phase that holds a template blocks the
    phase that follows it.
    """
    if path is None:
        return False
    path = Path(path)
    if not path.is_file():
        return False
    return TEMPLATE_MARKER in path.read_text(encoding="utf-8", errors="replace")


def artifact_is_template(task_dir, file_name):
    """Return True when the artifact of the task holds a template."""
    return is_template(Path(task_dir) / file_name)


def body_of(text):
    """Return the text of an artifact without its front matter."""
    if not text.startswith("---"):
        return text
    lines = text.splitlines()
    end = None
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            end = index
            break
    if end is None:
        return text
    return "\n".join(lines[end + 1:])


def artifact_is_untouched(task_dir, file_name):
    """Return True when the artifact of the task still holds the template of the plugin.

    The function reads the body of the artifact and the body of the template of
    the plugin. The bodies hold the marker of the template. The phase wrote
    nothing when the bodies match. The phase wrote its body and kept the
    marker when the bodies differ.
    """
    path = Path(task_dir) / file_name
    if not path.is_file():
        return True
    template = TEMPLATES_DIR / file_name
    if not template.is_file():
        return False
    return body_of(path.read_text(encoding="utf-8", errors="replace")) == body_of(
        template.read_text(encoding="utf-8", errors="replace")
    )

PHASES = [
    "enrich",
    "research",
    "design",
    "qa-plan",
    "plan",
    "implement",
    "verify",
]

ROUTE = "route"

FLOW = [ROUTE] + PHASES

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

HUMAN_GATE_PHASES = ["enrich", "design", "plan", "verify"]

WRITTEN_STATUSES = ["in_progress", "review_required", "approved", "completed"]

TASK_STATUSES = ["active", "blocked", "completed", "cancelled"]

ARTIFACTS = {
    "enrich": ["00-context.md", "00-enrich.md"],
    "research": ["01-questions.md", "02-research.md"],
    "design": ["03-design.md"],
    "qa-plan": ["04-qa-plan.md"],
    "plan": ["05-outline.md", "06-plan.md"],
    "implement": ["06-implement.md"],
    "verify": ["07-review.md"],
}

REQUIRED_SECTIONS = {
    "00-context.md": ["## Context", "## Source"],
    "00-enrich.md": [
        "## Goal",
        "## Constraints",
        "## Out of scope",
        "## Acceptance criteria",
        "## Assumptions",
        "## Open questions",
    ],
    "01-questions.md": ["## Questions"],
    "02-research.md": [
        "## Executive summary",
        "## Repository map",
        "## Conventions",
        "## End-to-end trace",
        "## Facts",
        "## Constraints",
        "## Risks",
    ],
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
        "## Cleanup",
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
FILES_PATTERN = re.compile(r"^-\s*files:\s*\[(.*?)\]\s*$", re.MULTILINE)
CHECK_PATTERN = re.compile(r"^-\s*check:\s*`(.+)`\s*$", re.MULTILINE)

DEFAULT_JUNK_PATTERNS = [
    "*.log",
    "*.tmp",
    "*.temp",
    "*.bak",
    "*.orig",
    "*.rej",
    "*~",
    "*.pyc",
    "*.pyo",
    "*.class",
    "*.o",
    "*.swp",
    "*.swo",
    "__pycache__/",
    ".pytest_cache/",
    ".mypy_cache/",
    ".ruff_cache/",
    ".tox/",
    "node_modules/",
    "coverage/",
    ".coverage",
    "coverage.xml",
    ".DS_Store",
    "Thumbs.db",
    "scratch*",
    "scratchpad*",
    "experiment*",
    "tmp_*",
    "temp_*",
    "debug_*",
    "probe*",
]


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


OPEN_FINDINGS_PATTERN = re.compile(r"^open-findings:\s*(\d+)\s*$", re.MULTILINE)


def open_findings(path):
    """Return the number of the open findings of a review artifact.

    The function returns None when the file misses or holds no count.
    The count sits in the section '## Findings' of the file.
    """
    if path is None:
        return None
    path = Path(path)
    if not path.is_file():
        return None
    text = path.read_text(encoding="utf-8", errors="replace")
    section = section_text(text, "## Findings")
    match = OPEN_FINDINGS_PATTERN.search(section)
    if not match:
        return None
    return int(match.group(1))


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


def routed_phases(state):
    """Return the phases of the routing. Return an empty list when the router did not run."""
    routing = (state or {}).get("routing") or {}
    phases = routing.get("phases")
    if isinstance(phases, list) and phases:
        return [phase for phase in PHASES if phase in phases]
    return []


def active_phases(state):
    """Return the phases of the routing. Return the full phase list without a routing."""
    phases = routed_phases(state)
    return phases if phases else list(PHASES)


def allowed_transition(current, target, state=None):
    """Return True when the task may move from the current phase to the target phase.

    The task moves forward to the next phase of the routing. The task moves back
    when the gate of the current phase is red. The red phase gives the work back
    to the phase that must change.

    The phase 'route' runs before the routing exists. The router may run at any
    time. The task leaves the phase 'route' for the first phase of the routing.
    """
    if target == ROUTE:
        return True
    if current == ROUTE:
        phases = routed_phases(state)
        return bool(phases) and phases[0] == target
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
    route_status = (state.get("phases") or {}).get(ROUTE, {}).get("status")
    if route_status == "review_required":
        return ROUTE
    return ""


def predecessors(phase, state=None):
    """Return the phases that must finish before the phase starts."""
    if phase == ROUTE:
        return []
    order = active_phases(state) if state else list(PHASES)
    if phase not in order:
        return []
    previous = order[: order.index(phase)]
    if state and ROUTE in (state.get("phases") or {}):
        if order and phase == order[0]:
            previous = [ROUTE] + previous
    return previous


def first_open_phase(state):
    """Return the first phase of the routing that has not finished. Return an empty string."""
    for name in routed_phases(state):
        status = ((state or {}).get("phases") or {}).get(name, {}).get("status", "")
        if status not in TERMINAL_STATUSES:
            return name
    return ""


def next_phase(phase, state=None):
    """Return the phase that follows the phase in the routing. Return an empty string."""
    if phase == ROUTE:
        return first_open_phase(state)
    order = active_phases(state) if state else list(PHASES)
    if phase not in order:
        return ""
    index = order.index(phase)
    if index + 1 >= len(order):
        return ""
    return order[index + 1]


def is_before(state, phase, other):
    """Return True when the phase runs before the other phase.

    The phase 'route' runs before every other phase. The phase runs before the
    other phase only when both phases belong to the routing.
    """
    order = active_phases(state)
    if phase == ROUTE:
        return other != ROUTE
    if other == ROUTE:
        return False
    if phase not in order or other not in order:
        return False
    return order.index(phase) < order.index(other)


def artifact_required(state, phase):
    """Return True when the artifact of the phase must exist.

    The artifact of a phase appears while the phase runs. The file must exist
    when the phase leaves the status 'pending'.
    """
    status = ((state or {}).get("phases") or {}).get(phase, {}).get("status", "")
    return status in ["approved", "completed", "review_required", "rejected"]


def human_gate(phase):
    """Return True when the phase closes with the decision of the user.

    The phases of the list hold the status 'approved'. The phase 'route' holds
    the status 'approved' too. The other phases close with the status
    'completed'. The status 'completed' never closes a phase of the human gate.
    """
    return phase == ROUTE or phase in HUMAN_GATE_PHASES


STATE_VERSION = 2


def schema_version(state):
    """Return the version of the shape of the state.

    The function returns 1 when the state holds no version. A state of the
    version 1 keeps the shape of the framework before the request of the
    approval.
    """
    try:
        return int((state or {}).get("schema_version", 1))
    except (TypeError, ValueError):
        return 1


def artifact_must_exist(state, phase):
    """Return True when the artifact of the phase must exist.

    The function reads the routing of the task and not the status of the phase.
    The phase belongs to the routing and the routing did not skip it. A phase
    that runs holds a draft of its artifact, so the gate of the phase that
    follows it needs the file.
    """
    routing = (state or {}).get("routing") or {}
    phases = routing.get("phases")
    if not isinstance(phases, list) or phase not in phases:
        return False
    status = ((state or {}).get("phases") or {}).get(phase, {}).get("status")
    return status != "skipped"


def skipped_check(phase, reason):
    """Return the record of a check that a validator did not run.

    The record holds the phase of the check and the reason of the skip. The
    gate of a phase blocks when a validator skipped the check of a phase that
    runs before it.
    """
    return {"phase": phase, "reason": reason}


MIGRATED_MODE = "migrated"

MODES_WITHOUT_USER = ["bypassPermissions", "dontAsk", MIGRATED_MODE]


def mode_leaves_no_user(mode):
    """Return True when the permission mode leaves no user to answer.

    The mode 'bypassPermissions' and the mode 'dontAsk' skip the checks of the
    permissions. The mode 'migrated' marks an approval that came before the
    request of the approval existed.
    """
    return str(mode or "") in MODES_WITHOUT_USER


def artifact_of(task_dir, phase, record):
    """Return the path of the artifact of the phase.

    The function prefers the artifact that the state names. It falls back to
    the last artifact of the phase that exists. The last artifact is the main
    artifact of the phase. The function returns None when the phase holds no
    artifact.
    """
    names = []
    if isinstance(record, dict) and record.get("artifact"):
        names.append(record["artifact"])
    names.extend(reversed(ARTIFACTS.get(phase, [])))
    for name in names:
        path = task_dir / name
        if path.is_file():
            return path
    return None
