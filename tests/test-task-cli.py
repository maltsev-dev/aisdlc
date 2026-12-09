#!/usr/bin/env python3
"""Checks the task CLI and the session store.

The script copies the project to a temporary directory.
It builds the fixture task there.
It never touches the tasks of the repository.
It holds the cases TC-01 to TC-22 of the file. The cases of the command
`prepare-project` and of the command `init` carry the ids of the QA plan.
It uses the standard library only.
"""

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

TESTS = Path(__file__).resolve().parent
REPO_ROOT = TESTS.parent
PLUGIN_ROOT = REPO_ROOT / "aisdlc"
SCRIPTS = PLUGIN_ROOT / "scripts"
HOOKS = PLUGIN_ROOT / "hooks"

import runner  # noqa: E402

CASES = 32

TEMP = Path(tempfile.mkdtemp(prefix="aisdlc-test-"))
SKIP_NAMES = {".git", ".worktrees", "__pycache__"}
SKIP_PATHS = {".claude/aisdlc", ".claude/aisdlc-dev-mode", "docs/tasks", "aisdlc/docs/tasks"}


def ignore_entry(path, names):
    """Return the names that the copy leaves out."""
    ignored = set()
    for name in names:
        relative = os.path.relpath(os.path.join(path, name), REPO_ROOT).replace("\\", "/")
        if name in SKIP_NAMES or relative in SKIP_PATHS:
            ignored.add(name)
    return ignored


shutil.copytree(REPO_ROOT, TEMP, dirs_exist_ok=True, ignore=ignore_entry)
os.environ["CLAUDE_PROJECT_DIR"] = str(TEMP)
os.environ.pop("AISDLC_TASK", None)

sys.path.insert(0, str(TESTS))
sys.path.insert(0, str(SCRIPTS))
import aisdlc  # noqa: E402
import fixture  # noqa: E402
import session as session_store  # noqa: E402
import store  # noqa: E402
import task as task_cli  # noqa: E402

spec = importlib.util.spec_from_file_location("skill_gate", HOOKS / "skill-gate.py")
skill_gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(skill_gate)

spec = importlib.util.spec_from_file_location("phase_gate", SCRIPTS / "phase-gate.py")
phase_gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(phase_gate)

spec = importlib.util.spec_from_file_location("advance_state", SCRIPTS / "advance-state.py")
advance_state = importlib.util.module_from_spec(spec)
spec.loader.exec_module(advance_state)

FIRST_TASK = fixture.TASK_ID
CREATED = ""


def run_the_hook(command, event):
    """Run the hook of the protected paths with the command on stdin.

    The function returns the exit code of the hook.
    """
    payload = json.dumps({
        "tool_name": "Bash",
        "tool_input": {"command": command},
        "permission_mode": "default",
        "hook_event_name": event,
        "tool_use_id": "call-1",
    })
    result = subprocess.run(
        [sys.executable, str(HOOKS / "protect-paths.py")],
        input=payload,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=dict(os.environ),
    )
    return result.returncode


def ask_the_user(command):
    """Ask the user through the hook. The hook writes the request."""
    return run_the_hook(command, "PreToolUse")


def confirm_the_user(command):
    """Confirm the request through the hook. The call that was asked about ran."""
    return run_the_hook(command, "PostToolUse")


def run_validator(name):
    """Run a validator script. Return the exit code."""
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), SCRIPTS / name)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.main()


def check_binding():
    """Check TC-01. The store keeps the binding of every session."""
    errors = []
    session_store.write_binding("session-one", FIRST_TASK, name="one")
    session_store.write_binding("session-two", FIRST_TASK, name="two")

    if session_store.read_binding("session-one") != FIRST_TASK:
        errors.append("TC-01: the store lost the binding of the first session")
    if session_store.read_binding("session-two") != FIRST_TASK:
        errors.append("TC-01: the store lost the binding of the second session")
    if session_store.read_binding("session-three") != "":
        errors.append("TC-01: the store returned a binding for an unknown session")

    bindings = session_store.list_bindings()
    if bindings.get("session-one") != FIRST_TASK or bindings.get("session-two") != FIRST_TASK:
        errors.append(f"TC-01: the list of the bindings holds {bindings}. The test expects two sessions")

    session_store.remove_binding("session-two")
    if session_store.read_binding("session-two") != "":
        errors.append("TC-01: the store kept a binding of a deleted session")

    return errors


def check_resolution():
    """Check TC-02. The order of the resolution holds."""
    errors = []
    session_store.write_binding("session-one", FIRST_TASK)
    task_cli.create_task("The second task of the resolution")

    os.environ["AISDLC_TASK"] = "TASK-404"
    if session_store.resolve_task("session-one") != FIRST_TASK:
        errors.append("TC-02: the resolution used a task of the environment that does not exist")

    os.environ["AISDLC_TASK"] = FIRST_TASK
    if session_store.resolve_task("session-one") != FIRST_TASK:
        errors.append("TC-02: the resolution did not use the task of the environment")

    os.environ.pop("AISDLC_TASK", None)
    if session_store.resolve_task("session-one") != FIRST_TASK:
        errors.append("TC-02: the resolution did not use the binding of the session")

    states = []
    for task_dir in aisdlc.find_tasks():
        state = aisdlc.load_state(task_dir)
        states.append((task_dir, state))
        if task_dir.name != FIRST_TASK:
            state["status"] = "completed"
            store.write_state_atomic(task_dir / "state.json", state)

    if session_store.resolve_task("session-unknown") != FIRST_TASK:
        errors.append("TC-02: the resolution did not use the only active task of the repository")

    for task_dir, state in states:
        state["status"] = "active"
        store.write_state_atomic(task_dir / "state.json", state)

    if session_store.resolve_task("session-unknown") != "":
        errors.append("TC-02: the resolution returned a task when the repository holds several active tasks")

    return errors


def check_new_task():
    """Check TC-03. The command creates a task that the validators accept."""
    global CREATED
    errors = []
    expected_id = task_cli.next_task_id()
    state_path = task_cli.create_task("The task CLI creates a task")
    if not state_path.is_file():
        return ["TC-03: the command created no state file"]

    state = json.loads(state_path.read_text(encoding="utf-8"))
    task_id = state["task_id"]
    CREATED = task_id
    if task_id != expected_id:
        errors.append(f"TC-03: the command created the task '{task_id}'. The test expects '{expected_id}'")
    if state.get("current_phase") != "route":
        errors.append("TC-03: the new task does not start at the phase 'route'")
    if state.get("phases", {}).get("route", {}).get("status") != "queued":
        errors.append("TC-03: the phase 'route' of the new task is not armed")

    if run_validator("validate-state.py") != 0:
        errors.append("TC-03: the state validator rejects the new task")
    if run_validator("validate-artifacts.py") != 0:
        errors.append("TC-03: the artifact validator rejects the new task")
    if run_validator("validate-traceability.py") != 0:
        errors.append("TC-03: the traceability validator rejects the new task")
    if run_validator("validate-phase-graph.py") != 0:
        errors.append("TC-03: the phase graph validator rejects the new task")

    default_path = task_cli.create_task()
    default_state = json.loads(default_path.read_text(encoding="utf-8"))
    if default_state["title"] != default_state["task_id"]:
        errors.append(
            f"TC-03: the task without a title holds the title '{default_state['title']}'. "
            f"The test expects '{default_state['task_id']}'"
        )

    for name in ["00-context.md", "00-enrich.md", "07-review.md"]:
        path = aisdlc.TASKS_DIR / CREATED / name
        if not path.is_file():
            errors.append(f"TC-03: the command created no template for the artifact '{name}'")
            continue
        if aisdlc.TEMPLATE_MARKER not in path.read_text(encoding="utf-8"):
            errors.append(f"TC-03: the template '{name}' holds no marker")

    return errors


def check_gate_with_two_tasks():
    """Check TC-04. The gate keeps the other task out of the transition."""
    errors = []
    blockers = phase_gate.check_transition(FIRST_TASK, "verify")
    expected = "the phase 'implement' has the status 'in_progress'"
    if not any(expected in blocker for blocker in blockers):
        errors.append(f"TC-04: the gate returned the blockers {blockers}. The test expects the blocker '{expected}'")

    blockers = phase_gate.check_transition(CREATED, "enrich")
    expected = "the task waits for the router"
    if not any(expected in blocker for blocker in blockers):
        errors.append(
            f"TC-04: the gate returned the blockers {blockers} for the new task. "
            f"The test expects the blocker '{expected}'"
        )
    return errors


def check_router_opens_the_gate():
    """Check TC-11. The router opens the gate of the first phase of the routing."""
    errors = []
    state_path = aisdlc.TASKS_DIR / CREATED / "state.json"

    result = subprocess.run(
        [sys.executable, str(SCRIPTS / "route-task.py"), "--text", "change one line of the readme",
         "--task", CREATED, "--write"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        env=dict(os.environ),
    )
    if result.returncode != 0:
        return [f"TC-11: the script route-task failed ({result.stderr.strip()})"]

    state = json.loads(state_path.read_text(encoding="utf-8"))
    if state.get("current_phase") != "route":
        errors.append(
            f"TC-11: the current phase is '{state.get('current_phase')}'. The test expects 'route'"
        )

    command = (
        f"python aisdlc/scripts/advance-state.py {CREATED} route approved "
        f"--actor test --approved-by demo-user --arm-next"
    )
    ask_the_user(command)
    result = subprocess.run(
        [sys.executable, str(SCRIPTS / "advance-state.py"), CREATED, "route", "approved",
         "--actor", "test", "--approved-by", "demo-user", "--arm-next"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        env=dict(os.environ),
    )
    if result.returncode != 0:
        return [f"TC-11: the script advance-state failed ({result.stderr.strip()})"]
    confirm_the_user(command)

    state = json.loads(state_path.read_text(encoding="utf-8"))
    phases = state.get("routing", {}).get("phases", [])
    first = phases[0] if phases else ""
    if state.get("current_phase") != first:
        errors.append(
            f"TC-11: the current phase is '{state.get('current_phase')}'. The test expects '{first}'"
        )
    if state.get("phases", {}).get(first, {}).get("status") != "queued":
        errors.append(f"TC-11: the phase '{first}' waits for no trigger")

    blockers = phase_gate.check_transition(CREATED, first)
    if blockers:
        errors.append(f"TC-11: the gate returned the blockers {blockers} for the phase '{first}'")
    return errors


def check_skill_gate():
    """Check TC-05. The gate reads the task of the session."""
    errors = []
    session_store.write_binding("session-one", FIRST_TASK)
    os.environ["CLAUDE_CODE_SESSION_ID"] = "session-one"
    try:
        if skill_gate.resolve_task_id([FIRST_TASK]) != FIRST_TASK:
            errors.append("TC-05: the gate ignored the task of the arguments")

        if skill_gate.resolve_task_id(["some raw request"]) != FIRST_TASK:
            errors.append("TC-05: the gate did not fall back to the task of the session")

        if skill_gate.resolve_task_id(["TASK-404"]) != FIRST_TASK:
            errors.append("TC-05: the gate did not fall back to the task of the session")
    finally:
        os.environ.pop("CLAUDE_CODE_SESSION_ID", None)
    return errors


def check_use():
    """Check TC-06. The command binds the session to the task."""
    errors = []
    os.environ["CLAUDE_CODE_SESSION_ID"] = "session-use"
    try:
        session_id = task_cli.bind_current_session(FIRST_TASK)
        if session_id != "session-use":
            errors.append(f"TC-06: the command bound the session '{session_id}'. The test expects 'session-use'")
        if session_store.read_binding("session-use") != FIRST_TASK:
            errors.append("TC-06: the command stored no binding")
    finally:
        os.environ.pop("CLAUDE_CODE_SESSION_ID", None)
    return errors


def check_lock():
    """Check TC-07. The lock keeps the state of the task safe."""
    errors = []
    task_dir = aisdlc.TASKS_DIR / FIRST_TASK
    state_path = task_dir / "state.json"

    with store.task_lock(FIRST_TASK):
        if not (store.LOCK_DIR / f"{FIRST_TASK}.lock").is_file():
            errors.append("TC-07: the lock created no file")
    if (store.LOCK_DIR / f"{FIRST_TASK}.lock").is_file():
        errors.append("TC-07: the lock kept the file after the release")

    state = json.loads(state_path.read_text(encoding="utf-8"))
    state["notes"] = "the lock test"
    store.write_state_atomic(state_path, state)
    restored = json.loads(state_path.read_text(encoding="utf-8"))
    if restored.get("notes") != "the lock test":
        errors.append("TC-07: the atomic write lost the state")
    if list(task_dir.glob("*.tmp")):
        errors.append("TC-07: the atomic write left a temporary file")

    return errors


def check_front_matter():
    """Check TC-09. The front matter of the artifact holds the status of the phase."""
    errors = []
    state_path = aisdlc.TASKS_DIR / FIRST_TASK / "state.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    state["current_phase"] = "enrich"
    state["phases"]["enrich"]["status"] = "pending"
    state["phases"]["enrich"]["approved_by"] = None
    state_path.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    command = (
        f"python aisdlc/scripts/advance-state.py {FIRST_TASK} enrich approved "
        f"--actor test --approved-by demo-user"
    )
    ask_the_user(command)
    result = subprocess.run(
        [sys.executable, str(SCRIPTS / "advance-state.py"), FIRST_TASK, "enrich", "approved",
         "--actor", "test", "--approved-by", "demo-user"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    if result.returncode != 0:
        return [f"TC-09: the script advance-state failed ({result.stderr.strip()})"]
    confirm_the_user(command)

    meta = aisdlc.read_front_matter(aisdlc.TASKS_DIR / FIRST_TASK / "00-enrich.md")
    if meta.get("status") != "approved":
        errors.append(f"TC-09: the artifact holds the status '{meta.get('status')}'. The test expects 'approved'")
    if meta.get("approved_by") != "demo-user":
        errors.append(f"TC-09: the artifact holds the approved_by '{meta.get('approved_by')}'. The test expects 'demo-user'")
    return errors


def check_list():
    """Check TC-08. The command lists every task of the repository."""
    errors = []
    rows = task_cli.task_rows()
    names = [row["task"] for row in rows]
    if FIRST_TASK not in names:
        errors.append(f"TC-08: the list of the tasks holds {names}. The test expects '{FIRST_TASK}'")
    if CREATED not in names:
        errors.append(f"TC-08: the list of the tasks holds {names}. The test expects '{CREATED}'")
    for row in rows:
        if row["task"] == FIRST_TASK and not row["next"]:
            errors.append("TC-08: the first task holds no next command")
    return errors


def check_project_root():
    """Check TC-10. The scripts find the project of the user through the current directory."""
    errors = []
    project = Path(tempfile.mkdtemp(prefix="aisdlc-project-"))
    environment = dict(os.environ)
    environment.pop("CLAUDE_PROJECT_DIR", None)

    result = subprocess.run(
        [sys.executable, str(SCRIPTS / "task.py"), "init"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(project),
        env=environment,
    )
    if result.returncode != 0:
        shutil.rmtree(project, ignore_errors=True)
        return [f"TC-10: the script init failed ({result.stderr.strip()})"]

    if str(project) not in result.stdout:
        errors.append(
            f"TC-10: the script wrote the layout outside the project. The output: {result.stdout.strip()}"
        )
    if not (project / "aisdlc" / "docs" / "tasks").is_dir():
        errors.append("TC-10: the script created no folder for the tasks in the project")

    shutil.rmtree(project, ignore_errors=True)
    return errors


def git_run(args, cwd):
    """Run a git command in the folder. Return the result of the command."""
    return subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def make_git_project():
    """Create a git project with one commit. Return the path of the project."""
    project = Path(tempfile.mkdtemp(prefix="aisdlc-git-"))
    git_run(["init", "-q"], project)
    git_run(["symbolic-ref", "HEAD", "refs/heads/main"], project)
    git_run(["config", "user.name", "test"], project)
    git_run(["config", "user.email", "test@example.com"], project)
    (project / "README.md").write_text("first\n", encoding="utf-8")
    git_run(["add", "."], project)
    git_run(["-c", "user.email=test@example.com", "-c", "user.name=test",
             "commit", "-q", "-m", "first"], project)
    return project


def run_task_cli(args, cwd):
    """Run the task CLI in the folder. Return the result of the command."""
    environment = dict(os.environ)
    environment.pop("CLAUDE_PROJECT_DIR", None)
    return subprocess.run(
        [sys.executable, str(SCRIPTS / "task.py"), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(cwd),
        env=environment,
    )


def read_state(project, task_id):
    """Return the state of a task of the project."""
    path = project / "aisdlc" / "docs" / "tasks" / task_id / "state.json"
    return json.loads(path.read_text(encoding="utf-8"))


def branch_of(project):
    """Return the branch of the root working directory."""
    return git_run(["rev-parse", "--abbrev-ref", "HEAD"], project).stdout.strip()


def commit_here(project, files, message):
    """Write the files in the root working directory and commit them."""
    for name, text in files.items():
        path = project / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    git_run(["add", "-A"], project)
    git_run(["-c", "user.email=test@example.com", "-c", "user.name=test",
             "commit", "-q", "-m", message], project)


def commit_on_the_trunk(project, files, message):
    """Commit the files on the trunk branch. Return to the branch of the task."""
    branch = branch_of(project)
    git_run(["checkout", "-q", "main"], project)
    commit_here(project, files, message)
    git_run(["checkout", "-q", branch], project)


def point_at_project(project):
    """Point the framework at the project. Return the previous root and the previous folder."""
    previous_root = os.environ.get("CLAUDE_PROJECT_DIR")
    previous_tasks = aisdlc.TASKS_DIR
    os.environ["CLAUDE_PROJECT_DIR"] = str(project)
    aisdlc.TASKS_DIR = project / "aisdlc" / "docs" / "tasks"
    return previous_root, previous_tasks


def restore_project(previous_root, previous_tasks):
    """Return the framework to the previous project."""
    if previous_root:
        os.environ["CLAUDE_PROJECT_DIR"] = previous_root
    else:
        os.environ.pop("CLAUDE_PROJECT_DIR", None)
    aisdlc.TASKS_DIR = previous_tasks


def check_new_with_branch():
    """Check TC-12. The command new creates the branch and checks it out in the root."""
    errors = []
    project = make_git_project()

    result = run_task_cli(["new", "The task with a branch", "--branch", "task/TASK-001"], project)
    if result.returncode != 0:
        shutil.rmtree(project, ignore_errors=True)
        return [f"TC-12: the command new failed ({result.stderr.strip()})"]

    branch = branch_of(project)
    if branch != "task/TASK-001":
        errors.append(f"TC-12: the root holds the branch '{branch}'. The test expects 'task/TASK-001'")

    listing = git_run(["worktree", "list"], project).stdout.strip().splitlines()
    if len(listing) != 1:
        errors.append(f"TC-12: the git holds {len(listing)} worktrees. The test expects one worktree")

    state = read_state(project, "TASK-001")
    if state.get("branch") != "task/TASK-001":
        errors.append(
            f"TC-12: the state holds the branch '{state.get('branch')}'. "
            "The test expects 'task/TASK-001'"
        )
    if not state.get("base_commit"):
        errors.append("TC-12: the state holds no base commit")

    shutil.rmtree(project, ignore_errors=True)
    return errors


def check_new_with_current_branch():
    """Check TC-13. The command new keeps the branch of the root working directory."""
    errors = []
    project = make_git_project()
    git_run(["checkout", "-q", "-b", "feature/keep"], project)

    result = run_task_cli(["new", "The task on the current branch", "--current-branch"], project)
    if result.returncode != 0:
        shutil.rmtree(project, ignore_errors=True)
        return [f"TC-13: the command new failed ({result.stderr.strip()})"]

    branch = branch_of(project)
    if branch != "feature/keep":
        errors.append(f"TC-13: the root holds the branch '{branch}'. The test expects 'feature/keep'")

    state = read_state(project, "TASK-001")
    if state.get("branch") != "feature/keep":
        errors.append(
            f"TC-13: the state holds the branch '{state.get('branch')}'. "
            "The test expects 'feature/keep'"
        )

    shutil.rmtree(project, ignore_errors=True)
    return errors


def check_current_branch():
    """Check TC-14. The command current-branch prints the branch of the root."""
    errors = []
    project = make_git_project()

    result = run_task_cli(["current-branch"], project)
    if result.returncode != 0:
        shutil.rmtree(project, ignore_errors=True)
        return [f"TC-14: the command current-branch failed ({result.stderr.strip()})"]

    if result.stdout.strip() != "main":
        errors.append(
            f"TC-14: the command printed '{result.stdout.strip()}'. The test expects 'main'"
        )

    shutil.rmtree(project, ignore_errors=True)
    return errors


def check_branch_command():
    """Check TC-15. The command branch records the branch and the base commit."""
    errors = []
    project = make_git_project()

    result = run_task_cli(["new", "The task with a branch command"], project)
    if result.returncode != 0:
        shutil.rmtree(project, ignore_errors=True)
        return [f"TC-15: the command new failed ({result.stderr.strip()})"]

    result = run_task_cli(["branch", "TASK-001", "--branch", "feature/second"], project)
    if result.returncode != 0:
        errors.append(f"TC-15: the command branch failed ({result.stderr.strip()})")

    branch = branch_of(project)
    if branch != "feature/second":
        errors.append(f"TC-15: the root holds the branch '{branch}'. The test expects 'feature/second'")

    state = read_state(project, "TASK-001")
    if state.get("branch") != "feature/second":
        errors.append(
            f"TC-15: the state holds the branch '{state.get('branch')}'. "
            "The test expects 'feature/second'"
        )
    if not state.get("base_commit"):
        errors.append("TC-15: the state holds no base commit")

    result = run_task_cli(["branch", "TASK-001", "--current-branch"], project)
    if result.returncode != 0:
        errors.append(f"TC-15: the command branch failed ({result.stderr.strip()})")

    state = read_state(project, "TASK-001")
    if state.get("branch") != "feature/second":
        errors.append(
            f"TC-15: the state holds the branch '{state.get('branch')}'. "
            "The test expects the branch of the root"
        )

    shutil.rmtree(project, ignore_errors=True)
    return errors


def check_removed_commands():
    """Check TC-16. The commands worktree and ff are gone."""
    errors = []
    project = make_git_project()

    for command in [["worktree", "TASK-001"], ["ff", "TASK-001", "some-branch"]]:
        result = run_task_cli(command, project)
        if result.returncode != 2:
            errors.append(
                f"TC-16: the command '{command[0]}' returned the code {result.returncode}. "
                "The test expects the code 2"
            )

    shutil.rmtree(project, ignore_errors=True)
    return errors


def check_sync():
    """Check TC-17. The command syncs the branch of the task and reports a conflict."""
    errors = []
    project = make_git_project()

    result = run_task_cli(["new", "The task with a conflict", "--branch", "task/TASK-001"], project)
    if result.returncode != 0:
        shutil.rmtree(project, ignore_errors=True)
        return [f"TC-17: the command new failed ({result.stderr.strip()})"]

    commit_on_the_trunk(project, {"file.txt": "trunk\n"}, "the trunk")
    commit_here(project, {"file.txt": "task\n"}, "the task")

    result = run_task_cli(["sync", "TASK-001"], project)
    if result.returncode != 3:
        errors.append(
            f"TC-17: the command sync returned the code {result.returncode}. The test expects the code 3"
        )
    if "file.txt" not in result.stderr:
        errors.append(f"TC-17: the command sync named no conflicted file. The output: {result.stderr.strip()}")

    result = run_task_cli(["git", "TASK-001"], project)
    if "conflict: file.txt" not in result.stdout:
        errors.append(f"TC-17: the command git named no conflicted file. The output: {result.stdout.strip()}")

    shutil.rmtree(project, ignore_errors=True)
    return errors


def check_prepare():
    """Check TC-18. The command prepare merges the trunk into the branch of the task."""
    errors = []
    project = make_git_project()

    result = run_task_cli(["new", "The task with a prepare", "--branch", "task/TASK-001"], project)
    if result.returncode != 0:
        shutil.rmtree(project, ignore_errors=True)
        return [f"TC-18: the command new failed ({result.stderr.strip()})"]

    commit_on_the_trunk(project, {"trunk.txt": "trunk\n"}, "the trunk moves")

    result = run_task_cli(["prepare", "TASK-001"], project)
    if result.returncode != 0:
        errors.append(f"TC-18: the command prepare failed ({result.stderr.strip()})")

    check = git_run(["merge-base", "--is-ancestor", "main", "task/TASK-001"], project)
    if check.returncode != 0:
        errors.append("TC-18: the command prepare left the branch of the task behind the trunk")

    git_run(["checkout", "-q", "main"], project)
    result = run_task_cli(["prepare", "TASK-001"], project)
    if result.returncode != 1:
        errors.append(
            f"TC-18: the command prepare returned the code {result.returncode} on the trunk. "
            "The test expects the code 1"
        )
    if "trunk" not in result.stderr:
        errors.append(f"TC-18: the command prepare named no trunk. The output: {result.stderr.strip()}")

    shutil.rmtree(project, ignore_errors=True)
    return errors


def check_prepare_conflict():
    """Check TC-19. The command prepare reports a conflict of the trunk against the task."""
    errors = []
    project = make_git_project()

    result = run_task_cli(["new", "The task with a conflict of the prepare", "--branch", "task/TASK-001"], project)
    if result.returncode != 0:
        shutil.rmtree(project, ignore_errors=True)
        return [f"TC-19: the command new failed ({result.stderr.strip()})"]

    commit_on_the_trunk(project, {"file.txt": "trunk\n"}, "the trunk changes the file")
    commit_here(project, {"file.txt": "task\n"}, "the task changes the file")

    result = run_task_cli(["prepare", "TASK-001"], project)
    if result.returncode != 3:
        errors.append(
            f"TC-19: the command prepare returned the code {result.returncode}. The test expects the code 3"
        )
    if "file.txt" not in result.stderr:
        errors.append(f"TC-19: the command prepare named no conflicted file. The output: {result.stderr.strip()}")

    shutil.rmtree(project, ignore_errors=True)
    return errors


def check_gate_blocks_the_stale_branch():
    """Check TC-20. The gate of the verify phase blocks a branch that lags behind the trunk."""
    errors = []
    project = make_git_project()

    result = run_task_cli(["new", "The task with a stale branch", "--branch", "task/TASK-001"], project)
    if result.returncode != 0:
        shutil.rmtree(project, ignore_errors=True)
        return [f"TC-20: the command new failed ({result.stderr.strip()})"]

    previous_root, previous_tasks = point_at_project(project)
    try:
        blockers = phase_gate.git_blockers("TASK-001", "verify")
        if blockers:
            errors.append(
                f"TC-20: the gate blocked a branch that holds the trunk. The blockers: {blockers}"
            )

        commit_on_the_trunk(project, {"trunk.txt": "trunk\n"}, "the trunk moves")

        blockers = phase_gate.git_blockers("TASK-001", "verify")
        expected = "is behind the trunk"
        if not any(expected in blocker for blocker in blockers):
            errors.append(
                f"TC-20: the gate returned the blockers {blockers}. The test expects the blocker '{expected}'"
            )

        result = run_task_cli(["sync", "TASK-001"], project)
        if result.returncode != 0:
            errors.append(f"TC-20: the command sync failed ({result.stderr.strip()})")

        blockers = phase_gate.git_blockers("TASK-001", "verify")
        if blockers:
            errors.append(f"TC-20: the gate blocked the branch after the sync. The blockers: {blockers}")
    finally:
        restore_project(previous_root, previous_tasks)

    shutil.rmtree(project, ignore_errors=True)
    return errors


def check_commit_belongs_to_the_branch():
    """Check TC-21. The state accepts only a commit that the branch of the task holds."""
    errors = []
    project = make_git_project()

    result = run_task_cli(["new", "The task with a commit", "--branch", "task/TASK-001"], project)
    if result.returncode != 0:
        shutil.rmtree(project, ignore_errors=True)
        return [f"TC-21: the command new failed ({result.stderr.strip()})"]

    previous_root, previous_tasks = point_at_project(project)
    try:
        tip = git_run(["rev-parse", "task/TASK-001"], project).stdout.strip()
        if not advance_state.commit_is_valid("TASK-001", tip):
            errors.append("TC-21: the state rejected the commit of the branch of the task")

        other = git_run(["rev-parse", "main"], project).stdout.strip()
        if other != tip and advance_state.commit_is_valid("TASK-001", other):
            errors.append("TC-21: the state accepted a commit that the branch of the task lacks")

        if advance_state.commit_is_valid("TASK-001", "0000000000000000000000000000000000000000"):
            errors.append("TC-21: the state accepted a commit that does not exist")
    finally:
        restore_project(previous_root, previous_tasks)

    shutil.rmtree(project, ignore_errors=True)
    return errors


def make_layout_project():
    """Create a project that holds the folders of the layout. Return the path."""
    project = Path(tempfile.mkdtemp(prefix="aisdlc-layout-"))
    (project / "aisdlc" / "docs" / "tasks").mkdir(parents=True)
    (project / "docs" / "architecture").mkdir(parents=True)
    return project


def check_prepare_project():
    """Check TC-03, TC-04, TC-05 of the QA plan. The command creates the missing paths."""
    errors = []

    project = Path(tempfile.mkdtemp(prefix="aisdlc-layout-"))
    result = run_task_cli(["prepare-project"], project)
    if result.returncode != 0:
        errors.append(f"TC-03: the command prepare-project failed ({result.stderr.strip()})")
    else:
        lines = result.stdout.strip().splitlines()
        if len(lines) != 1:
            errors.append(f"TC-03: the command printed {len(lines)} lines. The test expects one line")
        if "aisdlc/docs/tasks/" not in result.stdout:
            errors.append(f"TC-03: the output names no folder of the tasks. The output: {result.stdout.strip()}")
    if not (project / "aisdlc" / "docs" / "tasks").is_dir():
        errors.append("TC-03: the command created no folder for the tasks")

    second = run_task_cli(["prepare-project"], project)
    if second.returncode != 0:
        errors.append(f"TC-03: the second call failed ({second.stderr.strip()})")
    elif "the project holds the layout already" not in second.stdout:
        errors.append(f"TC-03: the second call printed an unexpected output. The output: {second.stdout.strip()}")

    shutil.rmtree(project, ignore_errors=True)

    project = make_layout_project()
    result = run_task_cli(["prepare-project"], project)
    if result.returncode != 0:
        errors.append(f"TC-04: the command prepare-project failed ({result.stderr.strip()})")
    elif "the project holds the layout already" not in result.stdout:
        errors.append(f"TC-04: the output does not state that the layout exists. The output: {result.stdout.strip()}")
    if "aisdlc/docs/tasks" in result.stdout:
        errors.append(f"TC-04: the output names the folder of the tasks. The output: {result.stdout.strip()}")

    shutil.rmtree(project, ignore_errors=True)

    project = Path(tempfile.mkdtemp(prefix="aisdlc-layout-"))
    note_path = project / "docs" / "notes.md"
    note_path.parent.mkdir(parents=True)
    note_path.write_text("# The note of the project\n", encoding="utf-8")
    result = run_task_cli(["prepare-project"], project)
    if result.returncode != 0:
        errors.append(f"TC-05: the command prepare-project failed ({result.stderr.strip()})")
    if note_path.read_text(encoding="utf-8") != "# The note of the project\n":
        errors.append("TC-05: the command changed a file of the project")

    shutil.rmtree(project, ignore_errors=True)
    return errors


def check_init_keeps_the_behaviour():
    """Check TC-15 of the QA plan. The command init creates the layout and the launcher."""
    errors = []
    project = Path(tempfile.mkdtemp(prefix="aisdlc-layout-"))

    result = run_task_cli(["init"], project)
    if result.returncode != 0:
        errors.append(f"TC-15: the command init failed ({result.stderr.strip()})")
    else:
        if str(project) not in result.stdout:
            errors.append(f"TC-15: the output holds no root of the project. The output: {result.stdout.strip()}")
        if "statusLine" not in result.stdout:
            errors.append(f"TC-15: the output holds no block of the settings. The output: {result.stdout.strip()}")
    if not (project / "aisdlc" / "docs" / "tasks").is_dir():
        errors.append("TC-15: the command init created no folder for the tasks")
    if not (project / ".claude" / "aisdlc" / "statusline.sh").is_file():
        errors.append("TC-15: the command init copied no launcher of the status line")

    shutil.rmtree(project, ignore_errors=True)
    return errors


def check_current_step():
    """Check TC-20. The script finds the step that runs now in the log of the implementation."""
    errors = []
    task_dir = Path(TEMP) / "aisdlc" / "docs" / "tasks" / FIRST_TASK
    log = task_dir / "06-implement.md"

    log.write_text(
        "---\nphase: implement\n---\n\n"
        "## Steps\n\n"
        "| Step | Name | Result |\n|---|---|---|\n"
        "| S1 | The first step | done |\n"
        "| S2 | The second step | done |\n"
        "| S3 | The third step | pending |\n"
        "\n"
        "## Commands and results\n\n"
        "| Step | Command | Result |\n|---|---|---|\n"
        "| S1 | the check of the step | the code 0 |\n",
        encoding="utf-8",
    )

    step, total = task_cli.current_step(task_dir)
    if step != "S3":
        errors.append(
            f"TC-20: the script found the step '{step}'. The test expects 'S3'"
        )
    if total != 1:
        errors.append(
            f"TC-20: the script found {total} steps of the plan. The test expects 1"
        )

    log.write_text(
        "---\nphase: implement\n---\n\n"
        "## Steps\n\n"
        "| Step | Result |\n|---|---|\n"
        "| S1 | done |\n"
        "| S2 | done |\n",
        encoding="utf-8",
    )
    step, _ = task_cli.current_step(task_dir)
    if step is not None:
        errors.append(
            f"TC-20: the script found the step '{step}' after every step passed. "
            "The test expects no step"
        )
    return errors


def check_router_removes_the_templates():
    """Check TC-22. The router removes the templates of the phases that it skips."""
    errors = []
    project = make_git_project()

    result = run_task_cli(
        ["new", "The task of the documentation", "--type", "docs", "--size", "medium"], project
    )
    if result.returncode != 0:
        shutil.rmtree(project, ignore_errors=True)
        return [f"TC-22: the command new failed ({result.stderr.strip()})"]

    task_dir = project / "aisdlc" / "docs" / "tasks" / "TASK-001"
    for name in ["03-design.md", "04-qa-plan.md"]:
        if (task_dir / name).is_file():
            errors.append(f"TC-22: the task holds the template '{name}' of a skipped phase")

    for name in ["00-context.md", "00-enrich.md", "06-plan.md"]:
        path = task_dir / name
        if not path.is_file():
            errors.append(f"TC-22: the task holds no template '{name}' of a phase of the routing")
            continue
        if aisdlc.TEMPLATE_MARKER not in path.read_text(encoding="utf-8"):
            errors.append(f"TC-22: the template '{name}' holds no marker")

    shutil.rmtree(project, ignore_errors=True)
    return errors


def run_advance(args):
    """Run the script of the transition on the task of the session."""
    return subprocess.run(
        [sys.executable, str(SCRIPTS / "advance-state.py"), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=dict(os.environ),
    )


def state_of_the_task():
    """Return the state of the fixture task and its path."""
    path = aisdlc.TASKS_DIR / FIRST_TASK / "state.json"
    return path, json.loads(path.read_text(encoding="utf-8"))


def write_state(path, state):
    """Write the state of the fixture task."""
    path.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def check_the_script_refuses_a_skipped_phase():
    """Check TC-26. The script refuses the status 'skipped' for a phase of the routing."""
    errors = []
    path, state = state_of_the_task()
    before = json.dumps(state, sort_keys=True)

    result = run_advance([FIRST_TASK, "design", "skipped", "--actor", "agent"])
    if result.returncode == 0:
        errors.append(
            "TC-26: the script accepted the status 'skipped' for a phase of the routing. "
            f"The output: {result.stdout.strip()}"
        )
    if "routing" not in result.stderr:
        errors.append(
            f"TC-26: the script reported '{result.stderr.strip()}'. "
            "The test expects a report that names the routing"
        )

    write_state(path, json.loads(before))
    return errors


def check_the_reset_clears_the_attempts():
    """Check TC-27. The status 'in_progress' clears the counter of the attempts."""
    errors = []
    path, state = state_of_the_task()
    before = json.dumps(state, sort_keys=True)

    state["current_phase"] = "design"
    state["phases"]["design"]["status"] = "review_required"
    state["phases"]["design"]["attempts"] = 3
    state["phases"]["design"]["approved_by"] = None
    write_state(path, state)

    result = run_advance([FIRST_TASK, "design", "in_progress", "--actor", "user"])
    if result.returncode != 0:
        errors.append(
            f"TC-27: the script returned the code {result.returncode}. The test expects the code 0. "
            f"The output: {result.stderr.strip()}"
        )

    _, state = state_of_the_task()
    attempts = (state.get("phases", {}).get("design") or {}).get("attempts")
    if attempts != 0:
        errors.append(f"TC-27: the phase 'design' holds {attempts} attempts. The test expects 0")

    write_state(path, json.loads(before))
    return errors


def check_the_verify_arms_the_implement():
    """Check TC-28. The phase 'verify' arms the phase 'implement' when it records the findings."""
    errors = []
    path, state = state_of_the_task()
    before = json.dumps(state, sort_keys=True)

    state["current_phase"] = "verify"
    state["phases"]["verify"]["status"] = "in_progress"
    state["phases"]["verify"]["approved_by"] = None
    state["phases"]["implement"]["status"] = "completed"
    state["phases"]["implement"]["approved_by"] = None
    write_state(path, state)

    result = run_advance([FIRST_TASK, "verify", "review_required", "--actor", "user"])
    if result.returncode != 0:
        errors.append(
            f"TC-28: the script returned the code {result.returncode}. The test expects the code 0. "
            f"The output: {result.stderr.strip()}"
        )

    _, state = state_of_the_task()
    implement = (state.get("phases") or {}).get("implement") or {}
    if implement.get("status") != "queued":
        errors.append(
            f"TC-28: the phase 'implement' holds the status '{implement.get('status')}'. "
            "The test expects the status 'queued'"
        )
    if state.get("current_phase") != "implement":
        errors.append(
            f"TC-28: the current phase is '{state.get('current_phase')}'. The test expects 'implement'"
        )

    write_state(path, json.loads(before))
    return errors


def check_the_task_id_is_validated():
    """Check TC-29. The scripts refuse an id of a task that holds no valid form."""
    errors = []
    path, state = state_of_the_task()
    before = json.dumps(state, sort_keys=True)

    result = run_advance(["..", "design", "approved", "--approved-by", "user"])
    if result.returncode != 2:
        errors.append(
            f"TC-29: the script returned the code {result.returncode} for the id '..'. "
            "The test expects the code 2"
        )
    if "invalid" not in result.stderr:
        errors.append(
            f"TC-29: the script reported '{result.stderr.strip()}'. "
            "The test expects a report that names the invalid id"
        )

    result = run_task_cli(["use", ".."], str(TEMP))
    if result.returncode != 2:
        errors.append(
            f"TC-29: the command use returned the code {result.returncode} for the id '..'. "
            "The test expects the code 2"
        )

    write_state(path, json.loads(before))
    return errors


def check_the_sync_refuses_the_wrong_branch():
    """Check TC-30. The command sync refuses to run when the root holds another branch."""
    errors = []
    project = make_git_project()

    result = run_task_cli(["new", "The task with a wrong branch", "--branch", "task/TASK-001"], project)
    if result.returncode != 0:
        shutil.rmtree(project, ignore_errors=True)
        return [f"TC-30: the command new failed ({result.stderr.strip()})"]

    commit_on_the_trunk(project, {"trunk.txt": "trunk\n"}, "the trunk moves")
    git_run(["checkout", "-q", "main"], project)

    result = run_task_cli(["sync", "TASK-001"], project)
    if result.returncode == 0:
        errors.append(
            "TC-30: the command sync returned the code 0 while the root held the trunk. "
            f"The output: {result.stdout.strip()}"
        )
    if "root holds the branch" not in result.stderr:
        errors.append(
            f"TC-30: the command sync reported '{result.stderr.strip()}'. "
            "The test expects a report that names the branch of the root"
        )

    shutil.rmtree(project, ignore_errors=True)
    return errors


def run_the_hook_with(payload):
    """Run the hook of the protected paths with the payload. Return the exit code."""
    result = subprocess.run(
        [sys.executable, str(HOOKS / "protect-paths.py")],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=dict(os.environ),
    )
    return result.returncode


def check_the_guard_scopes_the_components():
    """Check TC-31. The guard blocks the components of the plugin and not the folders of the user.

    The rule of the plugin holds the names of the folders of the plugin. The
    rule never reaches a folder of the user that holds the name of a
    component.
    """
    errors = []
    payload = {
        "tool_name": "Bash",
        "tool_input": {"command": "cat > src/scripts/deploy.sh"},
        "permission_mode": "default",
        "hook_event_name": "PreToolUse",
        "tool_use_id": "call-31",
    }
    code = run_the_hook_with(payload)
    if code != 0:
        errors.append(
            f"TC-31: the hook returned the exit code {code} for a write to a folder of the user. "
            "The test expects the code 0"
        )

    payload["tool_input"]["command"] = "cat > .claude/settings.json"
    code = run_the_hook_with(payload)
    if code != 2:
        errors.append(
            f"TC-31: the hook returned the exit code {code} for a write to a protected path. "
            "The test expects the code 2"
        )
    return errors


def check_the_guard_confirms_no_failed_call():
    """Check TC-32. The hook confirms no request when the call failed."""
    errors = []
    command = (
        f"python aisdlc/scripts/advance-state.py {FIRST_TASK} design approved --approved-by demo-user"
    )
    ask_the_user(command)

    _, state = state_of_the_task()
    before = ((state.get("phases") or {}).get("design") or {}).get("approval_request") or {}
    before_confirmed = before.get("confirmed_at") or ""

    payload = {
        "tool_name": "Bash",
        "tool_input": {"command": command},
        "permission_mode": "default",
        "hook_event_name": "PostToolUse",
        "tool_use_id": "call-1",
        "tool_response": {"exit_code": 1},
    }
    run_the_hook_with(payload)

    _, state = state_of_the_task()
    request = ((state.get("phases") or {}).get("design") or {}).get("approval_request") or {}
    if (request.get("confirmed_at") or "") != before_confirmed:
        errors.append(
            "TC-32: the hook confirmed the request of a call that failed. "
            "The test expects the confirmation of the request to stay as it was"
        )
    return errors


def main():
    fixture.build(TEMP, FIRST_TASK)

    code = runner.run(
        "test-task-cli",
        [
            check_binding,
            check_resolution,
            check_new_task,
            check_gate_with_two_tasks,
            check_router_opens_the_gate,
            check_skill_gate,
            check_use,
            check_lock,
            check_list,
            check_front_matter,
            check_project_root,
            check_new_with_branch,
            check_new_with_current_branch,
            check_current_branch,
            check_branch_command,
            check_removed_commands,
            check_sync,
            check_prepare,
            check_prepare_conflict,
            check_gate_blocks_the_stale_branch,
            check_commit_belongs_to_the_branch,
            check_prepare_project,
            check_init_keeps_the_behaviour,
            check_current_step,
            check_router_removes_the_templates,
            check_the_script_refuses_a_skipped_phase,
            check_the_reset_clears_the_attempts,
            check_the_verify_arms_the_implement,
            check_the_task_id_is_validated,
            check_the_sync_refuses_the_wrong_branch,
            check_the_guard_scopes_the_components,
            check_the_guard_confirms_no_failed_call,
        ],
        CASES,
    )

    shutil.rmtree(TEMP, ignore_errors=True)
    return code


if __name__ == "__main__":
    sys.exit(main())
