#!/usr/bin/env python3
"""Manages the tasks and the sessions of the project.

The script lists the tasks, binds a session to a task, creates a task, and
opens a session for a task. The status line imports the flow helpers of it.

Usage:
    python ${CLAUDE_PLUGIN_ROOT}/scripts/task.py init
    python ${CLAUDE_PLUGIN_ROOT}/scripts/task.py prepare-project
    python ${CLAUDE_PLUGIN_ROOT}/scripts/task.py list [--json]
    python ${CLAUDE_PLUGIN_ROOT}/scripts/task.py current [--json]
    python ${CLAUDE_PLUGIN_ROOT}/scripts/task.py use <TASK-ID>
    python ${CLAUDE_PLUGIN_ROOT}/scripts/task.py unuse
    python ${CLAUDE_PLUGIN_ROOT}/scripts/task.py new "<the request>" [--type TYPE] [--size SIZE] [--branch NAME] [--current-branch]
    python ${CLAUDE_PLUGIN_ROOT}/scripts/task.py current-branch
    python ${CLAUDE_PLUGIN_ROOT}/scripts/task.py sync <TASK-ID>
    python ${CLAUDE_PLUGIN_ROOT}/scripts/task.py git <TASK-ID>
    python ${CLAUDE_PLUGIN_ROOT}/scripts/task.py prepare <TASK-ID>
    python ${CLAUDE_PLUGIN_ROOT}/scripts/task.py open <TASK-ID>
    python ${CLAUDE_PLUGIN_ROOT}/scripts/task.py start <TASK-ID>
    python ${CLAUDE_PLUGIN_ROOT}/scripts/task.py attach <TASK-ID>
    python ${CLAUDE_PLUGIN_ROOT}/scripts/task.py sessions [--json]
    python ${CLAUDE_PLUGIN_ROOT}/scripts/task.py prune [--days N]
"""

import argparse
import importlib.util
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aisdlc  # noqa: E402
import cleanup as cleanup_store  # noqa: E402
import session as session_store  # noqa: E402
import store  # noqa: E402
import worktree as worktree_store  # noqa: E402

PLUGIN_ROOT = Path(__file__).resolve().parents[1]
TASK_ID_PATTERN = re.compile(r"^TASK-(\d+)$")
STEP_PATTERN = re.compile(r"^###\s+Step\s+(\S+?):", re.MULTILINE)
LOG_ROW_PATTERN = re.compile(r"^\|\s*(S\d+)\s*\|(.*)$", re.MULTILINE)
DONE_STATUSES = ["done", "complete", "completed"]


def valid_task_id(task_id):
    """Return True when the id of the task holds the form of the framework."""
    return bool(TASK_ID_PATTERN.match(str(task_id or "")))

SKILL_OF_PHASE = {
    "route": "route",
    "enrich": "enrich",
    "research": "research",
    "design": "design",
    "qa-plan": "qa-plan",
    "plan": "plan",
    "implement": "implement",
    "verify": "verify",
}

PHASE_INPUTS = {
    "enrich": ["00-context.md"],
    "research": ["00-context.md", "00-enrich.md"],
    "design": ["00-context.md", "00-enrich.md", "02-research.md"],
    "qa-plan": ["03-design.md"],
    "plan": ["03-design.md", "04-qa-plan.md"],
    "implement": ["06-plan.md"],
    "verify": ["06-plan.md"],
}


def load_router():
    """Return the module of the router. The router holds the classification of a task."""
    path = Path(__file__).resolve().parent / "route-task.py"
    spec = importlib.util.spec_from_file_location("route_task", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def plan_steps(task_dir):
    """Return the ids of the steps of the plan in order."""
    path = Path(task_dir) / "06-plan.md"
    if not path.is_file():
        return []
    return STEP_PATTERN.findall(path.read_text(encoding="utf-8"))


def row_is_done(cells):
    """Return True when the row of a step holds a status of a finished step.

    The row holds the status in the second cell. The row may hold a name
    before the status. The function reads every cell of the row.
    """
    for cell in cells:
        if cell.strip().strip("`").lower() in DONE_STATUSES:
            return True
    return False


def current_step(task_dir):
    """Return the id of the step that runs now and the count of the steps."""
    steps = plan_steps(task_dir)
    total = len(steps)
    log = Path(task_dir) / "06-implement.md"
    if not log.is_file():
        return None, total
    text = log.read_text(encoding="utf-8")
    section = aisdlc.section_text(text, "## Steps")
    for match in LOG_ROW_PATTERN.finditer(section):
        step_id = match.group(1)
        cells = [cell for cell in match.group(2).split("|") if cell.strip()]
        if not row_is_done(cells):
            return step_id, total
    return None, total


def phase_status(state, phase):
    """Return the status of the phase. Return an empty string."""
    return ((state.get("phases") or {}).get(phase) or {}).get("status", "")


def phase_command(phase, task_id, task_dir):
    """Return the command that starts the phase. Return an empty string."""
    skill = SKILL_OF_PHASE.get(phase, "")
    if not skill:
        return ""
    if phase == "implement":
        step, _ = current_step(task_dir)
        if step:
            return f"/aisdlc:implement {task_id} {step}"
    return f"/aisdlc:{skill} {task_id}"


def route_command(task_id, state):
    """Return the command that starts the phase route. The command carries the request text."""
    title = (state.get("title") or "").strip()
    if title and title != task_id:
        title = " ".join(title.split())
        return f"/aisdlc:route {task_id} {title}"
    return f"/aisdlc:route {task_id}"


def next_command(state, task_dir):
    """Return the command that moves the task forward. Return an empty string at the end."""
    routing = state.get("routing") or {}
    task_id = Path(task_dir).name
    current = state.get("current_phase", "")
    if current == aisdlc.ROUTE:
        return route_command(task_id, state)
    if not routing.get("phases"):
        return route_command(task_id, state)
    phases = routing["phases"]
    if current not in phases:
        return ""
    status = phase_status(state, current)
    if current == "implement":
        return phase_command(current, task_id, task_dir)
    if status in ["queued", "review_required"]:
        return phase_command(current, task_id, task_dir)
    target = aisdlc.next_phase(current, state)
    if target:
        return phase_command(target, task_id, task_dir)
    return ""


def next_task_id():
    """Return the id of the next task. The number follows the highest id."""
    highest = 0
    for task_dir in aisdlc.find_tasks():
        match = TASK_ID_PATTERN.match(task_dir.name)
        if match:
            highest = max(highest, int(match.group(1)))
    return f"TASK-{highest + 1:03d}"


def artifact_of(phase):
    """Return the main artifact of the phase. Return an empty string when it has none."""
    files = aisdlc.ARTIFACTS.get(phase, [])
    return files[-1] if files else ""


def branch_of_task(task_id):
    """Return the branch of the task. The state holds the name. The default serves as the fallback."""
    state = aisdlc.load_state(aisdlc.TASKS_DIR / task_id) or {}
    return state.get("branch") or worktree_store.branch_of(task_id)


def write_templates(task_dir, task_id):
    """Write the template of every artifact of the framework. Return the written paths.

    The template holds the front matter of the phase and the sections that the
    validator requires. The marker of the template tells the gate that the
    artifact holds no result yet.
    """
    written = []
    for files in aisdlc.ARTIFACTS.values():
        for file_name in files:
            template = aisdlc.TEMPLATES_DIR / file_name
            if not template.is_file():
                continue
            text = template.read_text(encoding="utf-8").replace("<TASK-ID>", task_id)
            path = task_dir / file_name
            path.write_text(text, encoding="utf-8")
            written.append(str(path))
    return written


def create_task(title=None, task_type=None, size=None, branch=None):
    """Create the task directory, the state file, and the templates.

    The function returns the path of the state file. It returns None when the
    branch of the task could not be created. The title of a new task is the id
    of the task when the caller holds no title. The work happens in the root
    working directory. The function creates no worktree.
    """
    root = aisdlc.find_project_root()
    branch_name = branch or worktree_store.current_branch(root)
    if branch and branch != worktree_store.current_branch(root):
        result = worktree_store.create_branch_checkout(branch, root)
        if result["status"] == "failed":
            print(f"task: the branch '{branch}' failed ({result['message']})", file=sys.stderr)
            return None

    aisdlc.ensure_project_layout()
    task_id = next_task_id()
    task_dir = aisdlc.TASKS_DIR / task_id
    task_dir.mkdir(parents=True, exist_ok=True)
    if not title:
        title = task_id

    base_commit = worktree_store.head_commit(root)

    phases = {
        aisdlc.ROUTE: {
            "status": "queued",
            "artifact": None,
            "inputs": [],
            "depends_on": [],
            "approved_by": None,
            "approved_at": None,
            "content_hash": None,
            "commit": None,
            "notes": "",
            "attempts": 0,
        }
    }
    previous = aisdlc.ROUTE
    for name in aisdlc.PHASES:
        inputs = list(PHASE_INPUTS.get(name, []))
        phases[name] = {
            "status": "pending",
            "artifact": artifact_of(name),
            "artifacts": list(aisdlc.ARTIFACTS.get(name, [])),
            "inputs": inputs,
            "depends_on": [previous],
            "approved_by": None,
            "approved_at": None,
            "content_hash": None,
            "commit": None,
            "notes": "",
            "attempts": 0,
        }
        previous = name

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    state = {
        "schema_version": aisdlc.STATE_VERSION,
        "task_id": task_id,
        "title": title,
        "status": "active",
        "current_phase": aisdlc.ROUTE,
        "created_at": today,
        "updated_at": today,
        "branch": branch_name,
        "base_commit": base_commit,
        "phases": phases,
        "journal": [],
    }

    state_path = task_dir / "state.json"
    store.write_state_atomic(state_path, state)

    write_templates(task_dir, task_id)

    if task_type or size:
        args = [sys.executable, str(Path(__file__).resolve().parent / "route-task.py")]
        args += ["--text", title, "--task", task_id]
        if task_type:
            args += ["--type", task_type]
        if size:
            args += ["--size", size]
        args.append("--write")
        subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace")

    return state_path


def task_rows():
    """Return one row per task. Every row holds the state and the sessions of the task."""
    bindings = session_store.list_bindings()
    sessions_by_task = {}
    for session_id, task in bindings.items():
        sessions_by_task.setdefault(task, []).append(session_id)

    rows = []
    for task_dir in aisdlc.find_tasks():
        state = aisdlc.load_state(task_dir)
        if state is None:
            rows.append({
                "task": task_dir.name,
                "title": "",
                "status": "broken",
                "phase": "",
                "sessions": sessions_by_task.get(task_dir.name, []),
                "next": "",
            })
            continue
        routing = state.get("routing") or {}
        rows.append({
            "task": task_dir.name,
            "title": state.get("title", ""),
            "status": state.get("status", ""),
            "type": routing.get("type", ""),
            "size": routing.get("size", ""),
            "phase": state.get("current_phase", ""),
            "sessions": sessions_by_task.get(task_dir.name, []),
            "next": next_command(state, task_dir),
        })
    return rows


def print_table(rows):
    """Print the rows of the tasks. Every row holds the id, the status, the phase, and the next command."""
    if not rows:
        print("task: the repository holds no task")
        return
    print(f"{'TASK':<12} {'STATUS':<10} {'PHASE':<12} {'SESSIONS':<10} TITLE")
    for row in rows:
        sessions = ",".join(sid[:8] for sid in row["sessions"]) if row["sessions"] else "-"
        title = row["title"]
        if row.get("next"):
            title = f"{title}  ->  {row['next']}"
        print(f"{row['task']:<12} {row['status']:<10} {row['phase']:<12} {sessions:<10} {title}")


def claude_sessions():
    """Return the sessions of Claude Code. Return an empty list when the command fails."""
    try:
        result = subprocess.run(
            ["claude", "agents", "--json"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
    except OSError:
        return []
    if result.returncode != 0:
        return []
    try:
        data = json.loads(result.stdout or "[]")
    except json.JSONDecodeError:
        return []
    return data if isinstance(data, list) else []


def sessions_of_project():
    """Return the sessions of Claude Code that run in the project."""
    root = str(session_store.ROOT).lower().replace("/", "\\").rstrip("\\")
    result = []
    for item in claude_sessions():
        cwd = str(item.get("cwd") or "").lower().replace("/", "\\").rstrip("\\")
        if cwd != root:
            continue
        result.append(item)
    return result


def find_session(task_id):
    """Return the session that works on the task. Return None when no session works on it."""
    sessions = sessions_of_project()
    for item in sessions:
        if item.get("name") == task_id:
            return item
    bindings = session_store.list_bindings()
    for session_id, task in bindings.items():
        if task != task_id:
            continue
        for item in sessions:
            if item.get("sessionId") == session_id:
                return item
    return None


def start_session(task_id, background=False):
    """Start a Claude Code session for the task. Return the exit code of the command."""
    environment = dict(os.environ)
    environment["AISDLC_TASK"] = task_id
    command = ["claude", "--name", task_id, "--plugin-dir", str(PLUGIN_ROOT)]
    if background:
        command.append("--bg")
    try:
        return subprocess.run(command, env=environment).returncode
    except OSError as exc:
        print(f"task: the command 'claude' failed ({exc})", file=sys.stderr)
        return 2


def attach_session(task_id):
    """Open the session of the task in this terminal. Return the exit code of the command."""
    item = find_session(task_id)
    if item is None:
        print(f"task: no session works on the task '{task_id}'", file=sys.stderr)
        return 2
    try:
        return subprocess.run(["claude", "attach", str(item.get("sessionId"))]).returncode
    except OSError as exc:
        print(f"task: the command 'claude attach' failed ({exc})", file=sys.stderr)
        return 2


def bind_current_session(task_id):
    """Bind the session of the terminal to the task. Return the id of the session."""
    session_id = session_store.current_session_id()
    if not session_id:
        return ""
    session_store.write_binding(session_id, task_id)
    return session_id


def command_list(args):
    """List the tasks of the repository."""
    rows = task_rows()
    if args.json:
        print(json.dumps(rows, indent=2, ensure_ascii=False))
        return 0
    print_table(rows)
    return 0


def command_current(args):
    """Print the task of the session of the terminal."""
    task_id = session_store.resolve_task()
    if args.json:
        print(json.dumps({"task": task_id, "session": session_store.current_session_id()}, ensure_ascii=False))
        return 0
    if not task_id:
        print("task: the session holds no task. Run 'task.py use <TASK-ID>'")
        return 1
    state = aisdlc.load_state(aisdlc.TASKS_DIR / task_id) or {}
    print(f"task: {task_id}")
    print(f"phase: {state.get('current_phase', '')}")
    command = next_command(state, aisdlc.TASKS_DIR / task_id)
    if command:
        print(f"next: {command}")
    return 0


def command_use(args):
    """Bind the session of the terminal to the task."""
    task_dir = aisdlc.TASKS_DIR / args.task_id
    if not task_dir.is_dir():
        print(f"task: the task '{args.task_id}' does not exist", file=sys.stderr)
        return 2
    session_id = bind_current_session(args.task_id)
    if not session_id:
        print("task: the session id is unknown. Start the session with 'task.py open'")
        return 2
    state = aisdlc.load_state(task_dir) or {}
    print(f"task: the session '{session_id}' works on the task '{args.task_id}'")
    print(f"phase: {state.get('current_phase', '')}")
    command = next_command(state, task_dir)
    if command:
        print(f"next: {command}")
    return 0


def command_status(args):
    """Print one line about the task of the session. Print nothing when no task exists."""
    task_id = session_store.resolve_task()
    if not task_id:
        return 0
    task_dir = aisdlc.TASKS_DIR / task_id
    state = aisdlc.load_state(task_dir) or {}
    command = next_command(state, task_dir)
    parts = [task_id, state.get("current_phase", "")]
    if command:
        parts.append(f"next: {command}")
    print("  |  ".join(parts))
    return 0


def command_unuse(args):
    """Remove the binding of the session of the terminal."""
    session_id = session_store.current_session_id()
    if not session_id:
        print("task: the session id is unknown")
        return 2
    if session_store.remove_binding(session_id):
        print(f"task: the session '{session_id}' holds no task")
        return 0
    print(f"task: the session '{session_id}' held no task")
    return 0


def command_init(args):
    """Prepare the project of the user. Create the folders of the tasks."""
    created = aisdlc.ensure_project_layout()
    print(f"task: the project root is '{aisdlc.ROOT}'")
    for path in created:
        print(f"task: created '{path}'")
    if not created:
        print("task: the project holds the layout already")

    launcher = aisdlc.ROOT / ".claude" / "aisdlc" / "statusline.sh"
    template = Path(__file__).resolve().parent / "statusline-launcher.sh"
    if not launcher.is_file() and template.is_file():
        launcher.parent.mkdir(parents=True, exist_ok=True)
        launcher.write_text(template.read_text(encoding="utf-8"), encoding="utf-8")
        print(f"task: created '{launcher}'")
    print("task: add the status line to the settings of the project:")
    print('  "statusLine": {')
    print('    "type": "command",')
    print(f'    "command": "bash \\"{launcher}\\"",')
    print('    "padding": 0,')
    print('    "refreshInterval": 1')
    print('  }')
    return 0


def relative_paths(created):
    """Return the created paths relative to the root of the project.

    The function uses the separator of the plugin. The path of a folder ends
    with a slash. The function returns the path as it stands when the path
    leaves the root of the project.
    """
    paths = []
    for path in created:
        absolute = Path(path)
        try:
            relative = absolute.relative_to(aisdlc.ROOT)
        except ValueError:
            relative = absolute
        text = relative.as_posix()
        if absolute.is_dir() and not text.endswith("/"):
            text += "/"
        paths.append(text)
    return paths


def command_prepare_project(args):
    """Create the missing paths of the project. Print one line about the result."""
    created = aisdlc.ensure_project_layout()
    if not created:
        print("task: the project holds the layout already")
        return 0
    print(f"task: the project is prepared. Created: {', '.join(relative_paths(created))}")
    return 0


def command_new(args):
    """Create a task and print the command that routes it."""
    branch = args.branch
    if branch is None and args.current_branch:
        branch = worktree_store.current_branch(aisdlc.find_project_root())
    state_path = create_task(args.title, args.type, args.size, branch)
    if state_path is None:
        print("task: the task was not created. The branch of the task failed", file=sys.stderr)
        return 1
    state = json.loads(state_path.read_text(encoding="utf-8"))
    task_id = state["task_id"]
    print(f"task: {task_id} created")
    print(f"title: {state['title']}")
    print(f"branch: {state.get('branch', '')}")
    print(f"documents: {aisdlc.TASKS_DIR / task_id}")
    if args.type or args.size:
        routing = state.get("routing") or {}
        print(f"type: {routing.get('type', '')}")
        print(f"size: {routing.get('size', '')}")
        print(f"phases: {', '.join(routing.get('phases', []))}")
    print(f"next: {route_command(task_id, state)}")
    return 0


def command_current_branch(args):
    """Print the branch of the root working directory."""
    branch = worktree_store.current_branch(aisdlc.find_project_root())
    if not branch:
        print("task: the root working directory holds no branch", file=sys.stderr)
        return 1
    print(branch)
    return 0


def command_branch(args):
    """Set the branch of the task. The command checks the branch out in the root.

    The command records the branch and the base commit in the state of the task.
    The plugin creates no worktree. The command takes the lock of the task, so
    that it never loses a write of another session.
    """
    task_dir = aisdlc.TASKS_DIR / args.task_id
    if not task_dir.is_dir():
        print(f"task: the task '{args.task_id}' does not exist", file=sys.stderr)
        return 2

    root = aisdlc.find_project_root()
    state_path = task_dir / "state.json"

    try:
        with store.task_lock(args.task_id):
            state = aisdlc.load_state(task_dir) or {}

            if args.branch:
                result = worktree_store.create_branch_checkout(args.branch, root)
                if result["status"] == "failed":
                    print(
                        f"task: the branch '{args.branch}' failed ({result['message']})",
                        file=sys.stderr,
                    )
                    return 1
                branch = args.branch
            else:
                branch = worktree_store.current_branch(root)

            state["branch"] = branch
            if not state.get("base_commit"):
                state["base_commit"] = worktree_store.head_commit(root)
            store.write_state_atomic(state_path, state)
    except TimeoutError as exc:
        print(f"task: the task is locked ({exc})", file=sys.stderr)
        return 1

    print(f"task: the branch of the task '{args.task_id}' is '{branch}'")
    print(f"branch: {branch}")
    return 0


def command_sync(args):
    """Merge the trunk branch into the branch of the task."""
    result = worktree_store.sync(args.task_id, branch=branch_of_task(args.task_id))
    if result["status"] == "conflict":
        print(f"task: the trunk '{result['trunk']}' and the task '{args.task_id}' conflict", file=sys.stderr)
        for name in result["conflicts"]:
            print(f"  {name}", file=sys.stderr)
        print("task: the agent resolves the conflict and records the resolution", file=sys.stderr)
        return 3
    if result["status"] == "failed":
        print(f"task: the sync of the task '{args.task_id}' failed ({result['message']})", file=sys.stderr)
        return 1
    print(f"task: the branch of the task '{args.task_id}' holds the trunk '{result['trunk']}'")
    if result["remote_ahead"]:
        print(
            f"task: the remote holds {result['remote_ahead']} commit(s) that the local trunk lacks. "
            "Run git pull before the merge.",
            file=sys.stderr,
        )
    return 0


def command_git(args):
    """Print the git state of the task."""
    info = worktree_store.state(args.task_id, branch=branch_of_task(args.task_id))
    print(f"branch: {info['branch']}")
    print(f"trunk: {info['trunk']}")
    print(f"ahead: {info['ahead']}")
    print(f"behind: {info['behind']}")
    if info["remote_ahead"]:
        print(f"remote ahead: {info['remote_ahead']}")
    if info["merge_in_progress"]:
        print("merge: in progress")
    for name in info["conflicts"]:
        print(f"conflict: {name}")
    return 0


def command_prepare(args):
    """Bring the branch of the task up to date before a step."""
    result = worktree_store.prepare(args.task_id, branch=branch_of_task(args.task_id))
    if result["status"] == "conflict":
        print(
            f"task: the root and the task '{args.task_id}' conflict",
            file=sys.stderr,
        )
        for name in result["conflicts"]:
            print(f"  {name}", file=sys.stderr)
        print("task: the agent resolves the conflict in the root working directory", file=sys.stderr)
        return 3
    if result["status"] == "failed":
        print(
            f"task: the prepare of the task '{args.task_id}' failed ({result['message']})",
            file=sys.stderr,
        )
        return 1
    print(f"task: the root holds the task '{args.task_id}' and the trunk '{result['trunk']}'")
    if result["fetched"] and "up to date" not in result["fetched"]:
        print(f"task: the fetch failed ({result['fetched']}). The trunk may be stale.", file=sys.stderr)
    return 0


def command_cleanup(args):
    """Run the cleanup of the task. The command runs the four steps."""
    if args.check:
        verdict = cleanup_store.check_task(args.task_id)
        if verdict["status"] == "junk":
            for path in verdict["paths"]:
                print(f"task: the branch of the task '{args.task_id}' holds the junk '{path}'")
            return 1
        if verdict["status"] == "skipped":
            print(f"task: the cleanup of the task '{args.task_id}' is skipped. {verdict['reason']}")
            return 0
        print(f"task: the branch of the task '{args.task_id}' holds no junk")
        return 0

    report = cleanup_store.run_cleanup(args.task_id)
    print(cleanup_store.format_report(report))
    return 0 if report["status"] in ["passed", "skipped"] else 1


def command_open(args):
    task_dir = aisdlc.TASKS_DIR / args.task_id
    if not task_dir.is_dir():
        print(f"task: the task '{args.task_id}' does not exist", file=sys.stderr)
        return 2
    return start_session(args.task_id, background=False)


def command_start(args):
    """Start a background session for the task."""
    task_dir = aisdlc.TASKS_DIR / args.task_id
    if not task_dir.is_dir():
        print(f"task: the task '{args.task_id}' does not exist", file=sys.stderr)
        return 2
    return start_session(args.task_id, background=True)


def command_attach(args):
    """Open the session of the task in this terminal."""
    return attach_session(args.task_id)


def command_sessions(args):
    """List the sessions of Claude Code that run in the project."""
    bindings = session_store.list_bindings()
    rows = []
    for item in sessions_of_project():
        session_id = str(item.get("sessionId") or "")
        name = str(item.get("name") or "")
        task = bindings.get(session_id, "")
        if not task and (aisdlc.TASKS_DIR / name).is_dir():
            task = name
        rows.append({
            "session": session_id,
            "name": name,
            "status": item.get("status") or "",
            "kind": item.get("kind") or "",
            "task": task,
        })
    if args.json:
        print(json.dumps(rows, indent=2, ensure_ascii=False))
        return 0
    if not rows:
        print("task: the project holds no session")
        return 0
    print(f"{'SESSION':<38} {'TASK':<12} {'STATUS':<10} NAME")
    for row in rows:
        print(f"{row['session']:<38} {row['task'] or '-':<12} {row['status']:<10} {row['name']}")
    return 0


def command_prune(args):
    """Delete the bindings that are old."""
    deleted = session_store.prune_bindings(args.days)
    print(f"task: {len(deleted)} binding(s) deleted")
    return 0


def utf8_output():
    """Return the stdout of the script in UTF-8. The console of Windows uses a narrow code page."""
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def main():
    utf8_output()
    parser = argparse.ArgumentParser(description="Manage the tasks and the sessions.")
    subparsers = parser.add_subparsers(dest="command")

    initializer = subparsers.add_parser("init", help="Prepare the project of the user.")
    initializer.set_defaults(func=command_init)

    preparer = subparsers.add_parser(
        "prepare-project", help="Create the missing paths of the project."
    )
    preparer.set_defaults(func=command_prepare_project)

    listing = subparsers.add_parser("list", help="List the tasks of the repository.")
    listing.add_argument("--json", action="store_true")
    listing.set_defaults(func=command_list)

    current = subparsers.add_parser("current", help="Print the task of the session.")
    current.add_argument("--json", action="store_true")
    current.set_defaults(func=command_current)

    use = subparsers.add_parser("use", help="Bind the session to a task.")
    use.add_argument("task_id")
    use.set_defaults(func=command_use)

    status = subparsers.add_parser("status", help="Print one line about the task of the session.")
    status.set_defaults(func=command_status)

    unuse = subparsers.add_parser("unuse", help="Remove the binding of the session.")
    unuse.set_defaults(func=command_unuse)

    new = subparsers.add_parser("new", help="Create a task.")
    new.add_argument("title", nargs="?", default=None)
    new.add_argument("--type", default=None)
    new.add_argument("--size", default=None)
    new.add_argument("--branch", default=None, help="Create the branch and check it out in the root.")
    new.add_argument(
        "--current-branch", action="store_true", help="Keep the branch of the root working directory."
    )
    new.set_defaults(func=command_new)

    branch_parser = subparsers.add_parser(
        "current-branch", help="Print the branch of the root working directory."
    )
    branch_parser.set_defaults(func=command_current_branch)

    branch_setter = subparsers.add_parser(
        "branch", help="Set the branch of the task and check it out in the root."
    )
    branch_setter.add_argument("task_id")
    branch_setter.add_argument("--branch", default=None, help="Create the branch and check it out.")
    branch_setter.add_argument(
        "--current-branch", action="store_true", help="Keep the branch of the root working directory."
    )
    branch_setter.set_defaults(func=command_branch)

    sync_parser = subparsers.add_parser("sync", help="Merge the trunk branch into the branch of the task.")
    sync_parser.add_argument("task_id")
    sync_parser.set_defaults(func=command_sync)

    git_parser = subparsers.add_parser("git", help="Print the git state of the task.")
    git_parser.add_argument("task_id")
    git_parser.set_defaults(func=command_git)

    prepare_parser = subparsers.add_parser(
        "prepare", help="Bring the branch of the task up to date before a step."
    )
    prepare_parser.add_argument("task_id")
    prepare_parser.set_defaults(func=command_prepare)

    cleanup_parser = subparsers.add_parser(
        "cleanup", help="Remove the junk that the branch of the task must not carry."
    )
    cleanup_parser.add_argument("task_id")
    cleanup_parser.add_argument(
        "--check", action="store_true", help="Report the junk without removing it."
    )
    cleanup_parser.set_defaults(func=command_cleanup)

    opener = subparsers.add_parser("open", help="Start a session for a task.")
    opener.add_argument("task_id")
    opener.set_defaults(func=command_open)

    starter = subparsers.add_parser("start", help="Start a background session for a task.")
    starter.add_argument("task_id")
    starter.set_defaults(func=command_start)

    attacher = subparsers.add_parser("attach", help="Open the session of a task.")
    attacher.add_argument("task_id")
    attacher.set_defaults(func=command_attach)

    sessions = subparsers.add_parser("sessions", help="List the sessions of the project.")
    sessions.add_argument("--json", action="store_true")
    sessions.set_defaults(func=command_sessions)

    prune = subparsers.add_parser("prune", help="Delete the old bindings.")
    prune.add_argument("--days", type=int, default=7)
    prune.set_defaults(func=command_prune)

    args = parser.parse_args()
    if not getattr(args, "func", None):
        parser.print_help()
        return 2

    task_id = getattr(args, "task_id", None)
    if task_id is not None and not valid_task_id(task_id):
        print(
            f"task: the task id '{task_id}' is invalid. "
            f"The rule: the id of a task holds the form 'TASK-001'",
            file=sys.stderr,
        )
        return 2

    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
