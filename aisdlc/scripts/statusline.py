#!/usr/bin/env python3
"""Builds the status line of the Claude Code terminal.

The script reads the session JSON on stdin. It prints the header of the task,
the flow of the phases on the wrapped rows, and the state of the session.
"""

import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aisdlc  # noqa: E402
import session as session_store  # noqa: E402
import task as task_flow  # noqa: E402

ROOT = aisdlc.ROOT
TASKS_DIR = aisdlc.TASKS_DIR

RESET = "\033[0m"
GREEN = "\033[32m"
CYAN = "\033[36m"
YELLOW = "\033[33m"
RED = "\033[31m"
GRAY = "\033[90m"
DIM = "\033[2m"
BOLD = "\033[1m"

SPINNER = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"
SPINNER_ASCII = "|/-" + chr(92)

def read_width():
    """Return the width of the status line. Return 0 when the value is invalid."""
    try:
        return int(os.environ.get("AISDLC_WIDTH", "0") or 0)
    except (TypeError, ValueError):
        return 0


WIDTH = read_width()

PHASE_ORDER = aisdlc.FLOW
HUMAN_GATES = ["route", "enrich", "design", "plan"]
GLYPH_TASK = "\u2615\uFE0E"
GLYPH_FLOW = "\u2318"
GLYPH_SESSION = "\u2601"
ANSI_PATTERN = re.compile(r"\033\][^\007\033]*(\007|\033\\)|\033\[[0-9;]*m")


def glyphs():
    """Return the glyph set. The ASCII set serves the terminals without the symbols."""
    if os.environ.get("AISDLC_ASCII"):
        marks = {"ok": "+", "review": "!", "block": "x", "skip": "~", "wait": ".", "sep": "|",
                 "armed": ">", "tin": "v", "tout": "^", "tcache": "c"}
        return SPINNER_ASCII, marks
    marks = {"ok": "✔", "review": "◐", "block": "✖", "skip": "⊘", "wait": "○", "sep": "│",
             "armed": "▷", "tin": "▼", "tout": "▲", "tcache": "◕"}
    return SPINNER, marks


def link(text, url):
    """Return the text with the clickable escape sequence of the terminal."""
    if not url:
        return text
    return f"\033]8;;{url}\033\\{text}\033]8;;\033\\"


def file_uri(path):
    """Return the URI of a local file. The terminal opens the file on a click."""
    try:
        resolved = Path(path).resolve()
    except OSError:
        return ""
    text = str(resolved).replace(os.sep, "/")
    if not text.startswith("/"):
        text = "/" + text
    return "file://" + text


def visible_len(text):
    """Return the length of the text without the escape sequences."""
    return len(ANSI_PATTERN.sub("", text))


def fmt_tokens(count):
    """Return the count of tokens in a short form."""
    count = int(count or 0)
    if count >= 1000000:
        return f"{count / 1000000:.1f}M"
    if count >= 1000:
        return f"{count / 1000:.1f}k"
    return str(count)


def read_session():
    """Return the session data. Return an empty dict when the input is broken."""
    try:
        return json.load(sys.stdin)
    except Exception:
        return {}


def resolve_task(session):
    """Return the task directory of the task of this session. Return None when no task exists."""
    task_id = session_store.resolve_task(session.get("session_id"))
    if not task_id:
        return None
    task_dir = TASKS_DIR / task_id
    return task_dir if task_dir.is_dir() else None


def phase_flow(state):
    """Return the list of the phases of the task with their status."""
    routing = state.get("routing") or {}
    phases = routing.get("phases") or [name for name in PHASE_ORDER if name != "route"]
    states = state.get("phases", {})
    route_status = states.get("route", {}).get("status", "")
    if not route_status:
        route_status = "approved" if routing.get("phases") else "queued"
    flow = [("route", route_status)]
    for name in phases:
        flow.append((name, states.get(name, {}).get("status", "pending")))
    return flow


def phase_duration(state):
    """Return the time since the current phase started. Return an empty string."""
    current = state.get("current_phase", "")
    journal = state.get("journal") or []
    start = None
    for entry in journal:
        if entry.get("phase") != current:
            continue
        if entry.get("to") in ["in_progress", "review_required"]:
            start = entry.get("timestamp")
    if not start:
        return ""
    try:
        moment = datetime.fromisoformat(str(start).replace("Z", "+00:00"))
    except ValueError:
        return ""
    seconds = int((datetime.now(timezone.utc) - moment).total_seconds())
    if seconds < 0:
        return ""
    if seconds < 60:
        return f"{seconds}s"
    if seconds < 3600:
        return f"{seconds // 60}m"
    return f"{seconds // 3600}h{(seconds % 3600) // 60:02d}m"


def wrap_items(items, width, joiner="   "):
    """Return the rows of the items. The row holds the items that fit the width.

    The width 0 keeps every block on one row.
    """
    if width <= 0:
        return [items]

    rows = []
    row = []
    length = 0
    for item in items:
        size = visible_len(item)
        gap = visible_len(joiner) if row else 0
        if row and length + gap + size > width:
            rows.append(row)
            row = []
            length = 0
            gap = 0
        row.append(item)
        length += gap + size
    if row:
        rows.append(row)
    return rows


def mark_rows(rows, glyph):
    """Return the rows with the glyph of the block and three spaces at the start."""
    return [f"{glyph}   {row}" for row in rows]


def join_rows(rows, joiner="   ", prefix=""):
    """Return the text of the rows. Every row starts with the prefix."""
    return [prefix + joiner.join(row) for row in rows]


def render_header(state, task_dir, session):
    """Return the first row. It holds the task, the phase, the timer, and the command."""
    _, mark = glyphs()
    routing = state.get("routing") or {}
    task_id = state.get("task_id", "?")
    label = routing.get("type", "")
    size = routing.get("size", "")
    current = state.get("current_phase", "")
    current_status = (state.get("phases", {}).get(current, {}) or {}).get("status", "")

    repo = (session.get("workspace") or {}).get("repo") or {}
    host = repo.get("host", "")
    owner = repo.get("owner", "")
    name = repo.get("name", "")
    repo_url = f"https://{host}/{owner}/{name}" if host and owner and name else ""

    task_uri = file_uri(task_dir / "state.json")
    head = f"{BOLD}{link(task_id, task_uri or repo_url)}{RESET}"
    if label:
        head += f" {DIM}{label}/{size}{RESET}"

    now = f"{GRAY}now:{RESET} {CYAN}{current}{RESET}"
    duration = phase_duration(state)
    if duration:
        now += f" {GRAY}timer{RESET} {duration}"
    if current in HUMAN_GATES and current_status in ["in_progress", "review_required"]:
        now += f" {YELLOW}awaiting you{RESET}"

    command = task_flow.next_command(state, task_dir)
    items = [head, now]
    if command:
        items.append(f"{GRAY}next:{RESET} {DIM}{command}{RESET}")

    rows = wrap_items(items, WIDTH, joiner=f" {mark['sep']} ")
    return join_rows(rows, joiner=f" {mark['sep']} ")


def render_flow(state, frame):
    """Return the rows of the flow of the phases. Every row holds the phases that fit."""
    frames, mark = glyphs()
    items = []
    for phase_name, status in phase_flow(state):
        text = phase_name
        if status in ["approved", "completed"]:
            items.append(f"{GREEN}{mark['ok']} {text}{RESET}")
        elif status == "in_progress":
            items.append(f"{CYAN}{frames[frame]} {text}{RESET}")
        elif status == "queued":
            items.append(f"{YELLOW}{mark['armed']} {text}{RESET}")
        elif status == "review_required":
            items.append(f"{YELLOW}{mark['review']} {text}{RESET}")
        elif status == "blocked":
            items.append(f"{GRAY}{mark['wait']} {text}{RESET}")
        elif status == "rejected":
            items.append(f"{RED}{mark['block']} {text}{RESET}")
        elif status == "skipped":
            items.append(f"{DIM}{mark['skip']} {text}{RESET}")
        else:
            items.append(f"{GRAY}{mark['wait']} {text}{RESET}")

    rows = wrap_items(items, WIDTH)
    return join_rows(rows)


def context_bar(used, size):
    """Return the bar of the context and its color."""
    if not size:
        return "", GRAY
    ratio = max(0.0, min(1.0, used / size))
    width = 20
    filled = int(ratio * width)
    if ratio < 0.4:
        color = GREEN
    elif ratio < 0.6:
        color = YELLOW
    else:
        color = RED
    bar = f"{color}{'█' * filled}{GRAY}{'░' * (width - filled)}{RESET}"
    return bar, color


def render_session(session):
    """Return the last row. It holds the model, the context, the effort, and the cost."""
    _, mark = glyphs()
    model = (session.get("model") or {}).get("display_name", "?")
    context = session.get("context_window") or {}
    used = context.get("total_input_tokens") or 0
    size = context.get("context_window_size") or 0
    percent = context.get("used_percentage")
    if percent is None and size:
        percent = round(used * 100 / size, 1)

    bar, color = context_bar(used, size)
    effort = (session.get("effort") or {}).get("level")
    usage = context.get("current_usage") or {}
    token_in = usage.get("input_tokens", used)
    token_out = usage.get("output_tokens", context.get("total_output_tokens") or 0)
    token_cache = usage.get("cache_read_input_tokens", 0)

    repo = (session.get("workspace") or {}).get("repo") or {}
    owner = repo.get("owner", "")
    name = repo.get("name", "")
    host = repo.get("host", "")
    repo_url = f"https://{host}/{owner}/{name}" if host and owner and name else ""

    parts = [f"{GRAY}model{RESET} {model}"]
    if bar:
        parts.append(f"{GRAY}ctx{RESET} {bar} {color}{percent}%{RESET}")
    if effort:
        parts.append(f"{GRAY}effort{RESET} {effort}")
    tokens = f"{GRAY}{mark['tin']}{RESET} {fmt_tokens(token_in)}"
    tokens += f" {GRAY}{mark['tout']}{RESET} {fmt_tokens(token_out)}"
    if token_cache:
        tokens += f" {GRAY}{mark['tcache']}{RESET} {fmt_tokens(token_cache)}"
    parts.append(tokens)
    if owner and name:
        parts.append(f"{GRAY}repo{RESET} {link(f'{owner}/{name}', repo_url)}")
    rows = wrap_items(parts, WIDTH, joiner=f" {GRAY}{mark['sep']}{RESET} ")
    return join_rows(rows, joiner=f" {GRAY}{mark['sep']}{RESET} ")


def render_no_task():
    """Return the row of a session that holds no task. The row names the tasks to pick."""
    active = session_store.active_task_ids()
    items = [f"{GRAY}no task{RESET}"]
    if active:
        names = ", ".join(active[:3])
        if len(active) > 3:
            names += f", +{len(active) - 3}"
        items.append(names)
    items.append(f"{DIM}/aisdlc:task{RESET}")
    return f" {mark_sep()} ".join(items)


def mark_sep():
    """Return the separator of the blocks of the row."""
    _, mark = glyphs()
    return mark["sep"]


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    session = read_session()
    frames, _ = glyphs()
    frame = int(time.time() * 2) % len(frames)

    task_dir = resolve_task(session)
    lines = []
    if task_dir is not None:
        try:
            state = json.loads((task_dir / "state.json").read_text(encoding="utf-8"))
            lines.extend(mark_rows(render_header(state, task_dir, session), GLYPH_TASK))
            lines.extend(mark_rows(render_flow(state, frame), GLYPH_FLOW))
        except Exception:
            pass
    else:
        lines.extend(mark_rows([render_no_task()], GLYPH_TASK))

    lines.extend(mark_rows(render_session(session), GLYPH_SESSION))
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
