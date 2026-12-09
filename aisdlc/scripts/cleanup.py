#!/usr/bin/env python3
"""Removes the files that the task must not carry into the trunk.

The module runs the cleanup in four steps.

1. The baseline. The module runs the check commands of the plan. It records
   the result of every command.
2. The cleanup. The module removes the junk. The removal waits for the
   command of the step 3.
3. The regression. The module runs the check commands again. It compares the
   result with the result of the step 1. The module brings the removed files
   back when a command fails.
4. The trace. The module compares the snapshot of the root working directory
   with the snapshot of the step 2. It removes the files that the check
   commands made. It reports the files that no plan declares.

The module owns the branch of the task and the root working directory. It
never touches another task. It uses the standard library only.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from fnmatch import fnmatch as match_name
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aisdlc  # noqa: E402
import worktree as worktree_store  # noqa: E402

STEP_PATTERN = re.compile(r"^###\s+Step\s+(\S+?):", re.MULTILINE)


def load_policy(root):
    """Return the cleanup policy of the project.

    The key 'cleanup' of the file '.claude/aisdlc-policy.json' holds the
    settings of the project. The plugin holds the defaults.
    """
    policy = {
        "junk_patterns": list(aisdlc.DEFAULT_JUNK_PATTERNS),
        "junk_patterns_remove": [],
        "extra_checks": [],
        "undeclared_fails": False,
    }

    path = Path(root) / ".claude" / "aisdlc-policy.json"
    if not path.is_file():
        return policy

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return policy

    cleanup = data.get("cleanup")
    if not isinstance(cleanup, dict):
        return policy

    patterns = cleanup.get("junk_patterns")
    if isinstance(patterns, list):
        policy["junk_patterns"] = policy["junk_patterns"] + [str(item) for item in patterns]

    removed = cleanup.get("junk_patterns_remove")
    if isinstance(removed, list):
        drop = {str(item) for item in removed}
        policy["junk_patterns"] = [item for item in policy["junk_patterns"] if item not in drop]

    checks = cleanup.get("extra_checks")
    if isinstance(checks, list):
        policy["extra_checks"] = [str(item) for item in checks]

    policy["undeclared_fails"] = bool(cleanup.get("undeclared_fails", False))

    return policy


def plan_steps(task_dir):
    """Return the steps of the plan.

    Every step holds the id, the files, and the check. The parser lives in
    the module 'aisdlc'. The contract of the plan lives in the code.
    """
    path = Path(task_dir) / "06-plan.md"
    if not path.is_file():
        return []

    text = path.read_text(encoding="utf-8")
    steps = []
    matches = list(STEP_PATTERN.finditer(text))
    for index, match in enumerate(matches):
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        body = text[start:end]
        files = aisdlc.FILES_PATTERN.search(body)
        check = aisdlc.CHECK_PATTERN.search(body)
        steps.append(
            {
                "id": match.group(1),
                "files": [item.strip() for item in files.group(1).split(",") if item.strip()]
                if files
                else [],
                "check": check.group(1).strip() if check else "",
            }
        )
    return steps


def declared_paths(root):
    """Return the paths that the plans of the repository declare.

    The function reads every file 'aisdlc/docs/tasks/*/06-plan.md'. A path of
    another task stays. The function never reads the code of the project.
    """
    declared = set()
    for task_dir in aisdlc.find_tasks():
        for step in plan_steps(task_dir):
            for name in step["files"]:
                declared.add(name)
    return declared


def declared_folders(declared, root_path):
    """Return the folders that the declared names name.

    A declared name names a folder when the name ends with a separator or
    when the folder exists in the root working directory.
    """
    folders = set()
    for name in declared:
        if name.endswith("/"):
            folders.add(name.rstrip("/"))
            continue
        candidate = Path(root_path) / name
        if candidate.is_dir():
            folders.add(name)
    return folders


def is_declared(path, declared, folders):
    """Return True when a plan of the repository declares the path."""
    if path in declared:
        return True
    for name in folders:
        if path == name or path.startswith(name + "/"):
            return True
    return False


def matches_junk(path, patterns):
    """Return True when the path matches a junk pattern.

    The function matches a pattern against the whole path and against the
    name of every folder of the path. The pattern '__pycache__/' matches the
    file 'src/__pycache__/foo.pyc'. The pattern '*.log' matches the file
    'src/debug.log'.
    """
    parts = path.split("/")
    for pattern in patterns:
        if pattern.endswith("/"):
            name = pattern[:-1]
            if name in parts[:-1]:
                return True
            continue
        if match_name(path, pattern):
            return True
        if match_name(parts[-1], pattern):
            return True
    return False


def added_paths(root, base, branch):
    """Return the paths that the branch of the task added to the base commit.

    The base commit is the commit the branch of the task started from. The
    trunk moves and the diff of the task stays the same.
    """
    code, out, _ = worktree_store.run_git(
        ["diff", "--name-status", "--no-renames", "--diff-filter=A", f"{base}...{branch}"],
        cwd=root,
    )
    if code != 0:
        return []
    paths = []
    for line in out.splitlines():
        parts = line.split("\t")
        if len(parts) >= 2:
            paths.append(parts[1].strip())
    return paths


def untracked_paths(root_path):
    """Return the paths that the worktree holds without a version in git."""
    code, out, _ = worktree_store.run_git(
        ["status", "--porcelain", "--untracked-files=all"], cwd=root_path
    )
    if code != 0:
        return []
    paths = []
    for line in out.splitlines():
        if not line.startswith("??"):
            continue
        name = line[3:].strip().strip('"')
        if name:
            paths.append(name)
    return paths


def snapshot(root_path):
    """Return the set of the paths that the worktree holds without a version in git."""
    return set(untracked_paths(root_path))


def shell_command(command):
    """Return the command that runs the shell syntax of a check.

    The function returns None when the platform holds no shell.
    """
    bash = shutil.which("bash")
    if bash:
        return [bash, "-c", command]

    sh = shutil.which("sh")
    if sh:
        return [sh, "-c", command]

    program_files = os.environ.get("ProgramFiles", "C:/Program Files")
    for relative in ["Git/bin/bash.exe", "Git/usr/bin/bash.exe"]:
        candidate = Path(program_files) / relative
        if candidate.is_file():
            return [str(candidate), "-c", command]

    return None


def run_check(command, root_path):
    """Run a check command in the worktree. Return the code and the output."""
    argv = shell_command(command)
    if argv is None:
        return 2, "the platform holds no shell that runs the check"

    result = subprocess.run(
        argv,
        cwd=str(root_path),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    output = (result.stdout or "").strip()
    error = (result.stderr or "").strip()
    return result.returncode, (output or error)


def run_checks(steps, extra_checks, root_path):
    """Run the check commands of the plan and the extra checks of the policy.

    The function returns the list of the results. Every result holds the id
    of the step, the command, the code, and the output.
    """
    results = []
    for step in steps:
        if not step["check"]:
            continue
        code, output = run_check(step["check"], root_path)
        results.append({"id": step["id"], "command": step["check"], "code": code, "output": output})

    for command in extra_checks:
        code, output = run_check(command, root_path)
        results.append({"id": "policy", "command": command, "code": code, "output": output})

    return results


def failed(results):
    """Return the results of the commands that failed."""
    return [item for item in results if item["code"] != 0]


def remove_committed(root_path, paths):
    """Stage the removal of the paths from the branch of the task.

    The command does not commit. The branch keeps the file until the commit.
    The step 3 can bring the file back.
    """
    if not paths:
        return True
    code, _, _ = worktree_store.run_git(["rm", "-q", "-f", "--", *paths], cwd=root_path)
    return code == 0


def restore_committed(root_path, paths):
    """Bring the staged paths back to the branch of the task."""
    if not paths:
        return True
    code, _, _ = worktree_store.run_git(
        ["restore", "--staged", "--worktree", "--", *paths], cwd=root_path
    )
    return code == 0


def commit_removal(root_path, message):
    """Commit the staged removal. Return the hash of the commit.

    The function returns an empty string when the commit fails.
    """
    code, _, _ = worktree_store.run_git(["commit", "-q", "-m", message], cwd=root_path)
    if code != 0:
        return ""
    code, out, _ = worktree_store.run_git(["rev-parse", "HEAD"], cwd=root_path)
    return out.strip() if code == 0 else ""


class Trash:
    """Holds the files that the cleanup removes from the worktree.

    The trash sits in a temporary folder outside the repository. The class
    brings the files back when the regression fails.
    """

    def __init__(self):
        self.root = Path(tempfile.mkdtemp(prefix="aisdlc-cleanup-"))
        self.moved = []

    def move(self, root_path, paths):
        """Move the paths of the worktree into the trash. Return the moved paths."""
        moved = []
        for path in paths:
            source = Path(root_path) / path
            if not source.is_file():
                continue
            target = self.root / path
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(source), str(target))
            moved.append(path)
        self.moved.extend(moved)
        return moved

    def restore(self, root_path):
        """Bring the files of the trash back to the worktree. Return the paths."""
        restored = []
        for path in self.moved:
            source = self.root / path
            if not source.is_file():
                continue
            target = Path(root_path) / path
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(source), str(target))
            restored.append(path)
        self.moved = []
        return restored

    def close(self):
        """Delete the trash. The function removes the folder of the trash."""
        shutil.rmtree(self.root, ignore_errors=True)


def classify(paths, declared, folders, patterns):
    """Return the level 1 paths and the level 2 paths.

    A level 1 path matches a junk pattern and that no plan declares. The
    module removes it. A level 2 path matches no junk pattern and that no
    plan declares. The module reports it.
    """
    level_one = []
    level_two = []
    for path in paths:
        if is_declared(path, declared, folders):
            continue
        if matches_junk(path, patterns):
            level_one.append(path)
        else:
            level_two.append(path)
    return level_one, level_two


def cleanup_state(task_id, root=None):
    """Return the state that the cleanup needs. Return a dict with the key 'ready'."""
    root = Path(root) if root else aisdlc.find_project_root()
    task_state = aisdlc.load_state(aisdlc.TASKS_DIR / task_id) or {}
    branch = task_state.get("branch") or worktree_store.branch_of(task_id)
    base = task_state.get("base_commit") or worktree_store.trunk_of(root)
    trunk = worktree_store.trunk_of(root)

    state = {
        "ready": False,
        "root": root,
        "branch": branch,
        "base": base,
        "root_path": root,
        "trunk": trunk,
        "reason": "",
    }

    if not worktree_store.in_git_repository(root):
        state["reason"] = "the project holds no git repository"
        return state
    if not trunk:
        state["reason"] = "the repository holds no trunk branch"
        return state
    if not worktree_store.ref_exists(root, branch):
        state["reason"] = f"the branch '{branch}' does not exist"
        return state
    if not base or not worktree_store.commit_exists(root, base):
        state["reason"] = "the base commit of the task does not exist"
        return state

    state["ready"] = True
    return state


def check_task(task_id, root=None):
    """Return the verdict of the fast check. The function changes nothing.

    The verdict holds the key 'status'. The status is 'clean', 'junk', or
    'skipped'. The function names the paths of the junk.
    """
    state = cleanup_state(task_id, root)
    if not state["ready"]:
        return {"status": "skipped", "paths": [], "reason": state["reason"]}

    policy = load_policy(state["root"])
    declared = declared_paths(state["root"])
    folders = declared_folders(declared, state["root_path"])
    added = added_paths(state["root"], state["base"], state["branch"])
    level_one, _ = classify(added, declared, folders, policy["junk_patterns"])

    if level_one:
        return {"status": "junk", "paths": level_one, "reason": ""}
    return {"status": "clean", "paths": [], "reason": ""}


def run_cleanup(task_id, root=None):
    """Run the cleanup in four steps. Return the report of the run."""
    state = cleanup_state(task_id, root)
    report = {
        "task_id": task_id,
        "status": "skipped",
        "steps": [],
        "removed": [],
        "reported": [],
        "commit": "",
        "regression": [],
        "reason": state["reason"],
        "baseline": [],
    }

    if not state["ready"]:
        return report

    root = state["root"]
    root_path = state["root_path"]
    branch = state["branch"]
    policy = load_policy(root)
    declared = declared_paths(root)
    folders = declared_folders(declared, root_path)
    task_dir = aisdlc.TASKS_DIR / task_id

    steps = plan_steps(task_dir)
    checks = policy["extra_checks"]
    trash = Trash()

    # The step 1. The baseline.
    baseline = run_checks(steps, checks, root_path)
    broken = failed(baseline)
    report["baseline"] = baseline
    report["steps"].append(
        {
            "step": 1,
            "name": "baseline",
            "status": "failed" if broken else "passed",
            "message": f"{len(baseline)} check command(s), {len(broken)} failed",
        }
    )
    if broken:
        report["status"] = "failed"
        report["reason"] = "the baseline holds a failing check command"
        trash.close()
        return report

    # The step 2. The cleanup.
    added = added_paths(root, state["base"], branch)
    untracked = untracked_paths(root_path)
    committed_junk, committed_undeclared = classify(
        added, declared, folders, policy["junk_patterns"]
    )
    worktree_junk, worktree_undeclared = classify(
        untracked, declared, folders, policy["junk_patterns"]
    )

    if committed_junk and not remove_committed(root_path, committed_junk):
        report["status"] = "failed"
        report["reason"] = "the removal of the branch failed"
        report["steps"].append(
            {"step": 2, "name": "cleanup", "status": "failed", "message": "the removal failed"}
        )
        trash.close()
        return report

    removed = list(committed_junk)
    removed.extend(trash.move(root_path, worktree_junk))
    report["removed"] = removed
    report["reported"] = sorted(committed_undeclared + worktree_undeclared)
    report["steps"].append(
        {
            "step": 2,
            "name": "cleanup",
            "status": "passed",
            "message": f"{len(removed)} file(s) removed, the commit waits for the step 3",
        }
    )

    # The step 3. The regression.
    after_cleanup = snapshot(root_path)
    if not removed:
        report["steps"].append(
            {
                "step": 3,
                "name": "regression",
                "status": "skipped",
                "message": "the cleanup removed nothing, the state cannot change",
            }
        )
    else:
        after = run_checks(steps, checks, root_path)
        broken_after = failed(after)
        report["regression"] = [
            {"command": item["command"], "id": item["id"], "code": item["code"]}
            for item in broken_after
        ]
        if broken_after:
            restore_committed(root_path, committed_junk)
            trash.restore(root_path)
            report["status"] = "failed"
            report["reason"] = "a check command fails after the cleanup"
            report["steps"].append(
                {
                    "step": 3,
                    "name": "regression",
                    "status": "failed",
                    "message": f"{len(broken_after)} check command(s) fail after the cleanup",
                }
            )
            report["steps"].append(
                {
                    "step": 4,
                    "name": "trace",
                    "status": "skipped",
                    "message": "the cleanup failed, the trace does not run",
                }
            )
            trash.close()
            return report

        report["steps"].append(
            {
                "step": 3,
                "name": "regression",
                "status": "passed",
                "message": f"{len(after)} check command(s), 0 failed",
            }
        )

    # The commit waits for the result of the step 3.
    if committed_junk:
        commit = commit_removal(
            root_path, f"Remove the files that the task {task_id} does not declare"
        )
        if not commit:
            report["status"] = "failed"
            report["reason"] = "the commit of the removal failed"
            report["steps"].append(
                {"step": 4, "name": "trace", "status": "failed", "message": "the commit failed"}
            )
            trash.close()
            return report
        report["commit"] = commit

    # The step 4. The trace.
    after_checks = snapshot(root_path)
    produced = sorted(after_checks - after_cleanup)
    trace_junk, trace_undeclared = classify(
        produced, declared, folders, policy["junk_patterns"]
    )
    traced = trash.move(root_path, trace_junk)
    trash.close()
    report["removed"].extend(traced)
    report["reported"] = sorted(set(report["reported"]) | set(trace_undeclared))
    report["steps"].append(
        {
            "step": 4,
            "name": "trace",
            "status": "passed",
            "message": f"{len(traced)} file(s) removed, {len(report['reported'])} file(s) reported",
        }
    )

    report["status"] = "passed"
    report["reason"] = ""
    return report


def format_report(report):
    """Return the text of the report. Every line names the rule that it holds."""
    lines = [f"cleanup: the task '{report['task_id']}' runs the cleanup in 4 steps"]

    for step in report["steps"]:
        lines.append(
            f"cleanup: step {step['step']}: the step '{step['name']}' {step['status']}. {step['message']}"
        )

    for path in report["removed"]:
        lines.append(f"cleanup: the file '{path}' is removed")

    for path in report["reported"]:
        lines.append(f"cleanup: the file '{path}' has no plan. The report names it.")

    for item in report["regression"]:
        lines.append(f"cleanup: the command of the step '{item['id']}' fails after the cleanup")

    if report["commit"]:
        lines.append(f"cleanup: the commit '{report['commit'][:7]}' holds the removal")

    if report["status"] == "passed":
        lines.append("cleanup: the cleanup passed. The branch of the task holds no junk.")
    else:
        lines.append(f"cleanup: the cleanup failed. {report['reason']}")

    return "\n".join(lines)
