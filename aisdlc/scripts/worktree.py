#!/usr/bin/env python3
"""Manages the branch and the worktree of a task.

The branch `task/<TASK-ID>` holds the steps of the task. The worktree
`.worktrees/<TASK-ID>` is its checkout. The module creates them, syncs the
branch with the trunk branch, and reports the state of the git.

The module uses the standard library only.
"""

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aisdlc  # noqa: E402

WORKTREE_DIR = ".worktrees"
LOCAL_TRUNKS = ["main", "master"]
REMOTE_TRUNKS = ["origin/main", "origin/master"]


def branch_of(task_id):
    """Return the name of the branch of the task."""
    return f"task/{task_id}"


def path_of(root, task_id):
    """Return the path of the worktree of the task."""
    return Path(root) / WORKTREE_DIR / task_id


def run_git(args, cwd=None):
    """Run a git command. Return the code, the output, and the error."""
    result = subprocess.run(
        ["git", *args],
        cwd=str(cwd) if cwd else None,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return result.returncode, result.stdout.strip(), result.stderr.strip()


def in_git_repository(root):
    """Return True when the path sits in a git repository."""
    code, out, _ = run_git(["rev-parse", "--show-toplevel"], cwd=root)
    return code == 0 and bool(out)


def ref_exists(root, ref):
    """Return True when the reference exists."""
    code, _, _ = run_git(["rev-parse", "--verify", "--quiet", ref], cwd=root)
    return code == 0


def trunk_of(root):
    """Return the name of the trunk branch. Return an empty string when the repository holds none.

    The local trunk wins. The user merges the branch of the task into the local
    trunk. The remote serves as the fallback.
    """
    for name in LOCAL_TRUNKS:
        if ref_exists(root, name):
            return name
    code, out, _ = run_git(
        ["symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD"], cwd=root
    )
    if code == 0 and out:
        return out
    for name in REMOTE_TRUNKS:
        if ref_exists(root, name):
            return name
    return ""


def commits_between(root, first, second):
    """Return the number of the commits of the second reference that the first lacks."""
    code, out, _ = run_git(["rev-list", "--count", f"{first}..{second}"], cwd=root)
    if code != 0 or not out.isdigit():
        return 0
    return int(out)


def remote_ahead(root, trunk):
    """Return the number of the commits that the remote holds and the local trunk lacks."""
    remote = f"origin/{trunk}"
    if not trunk or not ref_exists(root, remote):
        return 0
    return commits_between(root, trunk, remote)


def contains(root, branch, ref):
    """Return True when the branch holds the reference."""
    if not branch or not ref:
        return False
    code, _, _ = run_git(["merge-base", "--is-ancestor", ref, branch], cwd=root)
    return code == 0


def commit_exists(root, commit):
    """Return True when the commit exists in the repository."""
    if not commit:
        return False
    code, _, _ = run_git(["cat-file", "-e", f"{commit}^{{commit}}"], cwd=root)
    return code == 0


def current_branch(cwd=None):
    """Return the name of the current branch. Return an empty string when the head is detached."""
    code, out, _ = run_git(["rev-parse", "--abbrev-ref", "HEAD"], cwd=cwd)
    if code != 0 or out == "HEAD":
        return ""
    return out


def has_remote(root, name="origin"):
    """Return True when the repository holds the remote."""
    code, out, _ = run_git(["remote"], cwd=root)
    return code == 0 and name in out.split()


def fetch(root):
    """Fetch the remote. Return the message of the result.

    The function returns an empty string when the repository holds no remote.
    """
    if not has_remote(root):
        return ""
    code, _, error = run_git(["fetch", "--quiet", "origin"], cwd=root)
    if code != 0:
        return error or "the fetch failed"
    return "the remote is up to date"


def conflicted_files(path):
    """Return the files of an unfinished merge."""
    code, out, _ = run_git(["diff", "--name-only", "--diff-filter=U"], cwd=path)
    if code != 0 or not out:
        return []
    return [line.strip() for line in out.splitlines() if line.strip()]


def ensure_worktree(task_id, root=None):
    """Create the branch and the worktree of the task when they miss.

    The function returns a dict with the keys status, branch, path, and message.
    The status is 'created', 'exists', 'skipped', or 'failed'.
    The function never removes anything.
    """
    root = Path(root) if root else aisdlc.find_project_root()
    branch = branch_of(task_id)
    path = path_of(root, task_id)
    result = {"status": "", "branch": branch, "path": str(path), "message": ""}

    if not in_git_repository(root):
        result["status"] = "skipped"
        result["message"] = "the project holds no git repository"
        return result

    if path.is_dir():
        result["status"] = "exists"
        result["message"] = f"the worktree '{path}' holds the branch '{branch}'"
        return result

    path.parent.mkdir(parents=True, exist_ok=True)
    if ref_exists(root, branch):
        code, out, error = run_git(["worktree", "add", str(path), branch], cwd=root)
    else:
        code, out, error = run_git(["worktree", "add", "-b", branch, str(path)], cwd=root)

    if code != 0:
        result["status"] = "failed"
        result["message"] = error or out
        return result

    result["status"] = "created"
    result["message"] = f"the worktree '{path}' holds the branch '{branch}'"
    return result


def sync(task_id, root=None):
    """Merge the trunk branch into the branch of the task.

    The merge happens in the worktree of the task. The function returns a dict
    with the keys status, trunk, conflicts, and message. The status is
    'up-to-date', 'merged', 'conflict', or 'failed'.
    """
    root = Path(root) if root else aisdlc.find_project_root()
    result = {"status": "", "trunk": "", "conflicts": [], "message": "", "remote_ahead": 0}

    if not in_git_repository(root):
        result["status"] = "failed"
        result["message"] = "the project holds no git repository"
        return result

    created = ensure_worktree(task_id, root)
    if created["status"] == "failed":
        result["status"] = "failed"
        result["message"] = created["message"]
        return result

    trunk = trunk_of(root)
    result["trunk"] = trunk
    if not trunk:
        result["status"] = "failed"
        result["message"] = "the repository holds no trunk branch"
        return result

    fetch(root)
    result["remote_ahead"] = remote_ahead(root, trunk)

    path = path_of(root, task_id)
    code, out, error = run_git(["merge", "--no-edit", trunk], cwd=path)
    if code == 0:
        result["status"] = "up-to-date" if "Already up to date" in out else "merged"
        result["message"] = out or f"the branch of the task holds the trunk '{trunk}'"
        return result

    conflicts = conflicted_files(path)
    if conflicts:
        result["status"] = "conflict"
        result["conflicts"] = conflicts
        result["message"] = f"the trunk '{trunk}' and the task conflict in {len(conflicts)} file(s)"
        return result

    result["status"] = "failed"
    result["message"] = error or out
    return result


def prepare(task_id, root=None, cwd=None):
    """Bring the worktree of the agent up to date before a step.

    The function merges the branch of the task and the trunk into the current
    branch. It runs in the worktree of the agent. The conflict of the merge
    stays in that worktree, so the agent resolves it where it works.

    The function returns a dict with the keys status, trunk, conflicts, and
    message. The status is 'ready', 'merged', 'conflict', or 'failed'.
    """
    root = Path(root) if root else aisdlc.find_project_root()
    work = Path(cwd) if cwd else Path.cwd()
    result = {"status": "", "trunk": "", "conflicts": [], "message": "", "fetched": ""}

    if not in_git_repository(work):
        result["status"] = "failed"
        result["message"] = "the worktree holds no git repository"
        return result

    current = current_branch(work)
    if current in LOCAL_TRUNKS:
        result["status"] = "failed"
        result["message"] = (
            f"the command must not run on the trunk '{current}'. "
            "Run it in the worktree of the agent"
        )
        return result

    branch = branch_of(task_id)
    if not ref_exists(work, branch):
        result["status"] = "failed"
        result["message"] = f"the branch '{branch}' does not exist"
        return result

    trunk = trunk_of(root)
    result["trunk"] = trunk
    if not trunk:
        result["status"] = "failed"
        result["message"] = "the repository holds no trunk branch"
        return result

    result["fetched"] = fetch(work)

    code, out, error = run_git(["merge", "--ff-only", branch], cwd=work)
    if code != 0:
        code, out, error = run_git(["merge", "--no-edit", branch], cwd=work)
        if code != 0:
            conflicts = conflicted_files(work)
            if conflicts:
                result["status"] = "conflict"
                result["conflicts"] = conflicts
                result["message"] = (
                    f"the branch '{branch}' and the worktree conflict in {len(conflicts)} file(s)"
                )
                return result
            result["status"] = "failed"
            result["message"] = error or out
            return result

    code, out, error = run_git(["merge", "--no-edit", trunk], cwd=work)
    if code == 0:
        result["status"] = "ready" if "Already up to date" in out else "merged"
        result["message"] = out or f"the worktree holds the trunk '{trunk}'"
        return result

    conflicts = conflicted_files(work)
    if conflicts:
        result["status"] = "conflict"
        result["conflicts"] = conflicts
        result["message"] = f"the trunk '{trunk}' and the task conflict in {len(conflicts)} file(s)"
        return result

    result["status"] = "failed"
    result["message"] = error or out
    return result


def fast_forward(task_id, source, root=None):
    """Move the branch of the task to the source branch.

    The move must be a fast-forward. The function returns a dict with the keys
    status and message.
    """
    root = Path(root) if root else aisdlc.find_project_root()
    path = path_of(root, task_id)
    result = {"status": "", "message": ""}

    if not path.is_dir():
        result["status"] = "failed"
        result["message"] = f"the worktree '{path}' does not exist"
        return result

    code, out, error = run_git(["merge", "--ff-only", source], cwd=path)
    if code != 0:
        result["status"] = "failed"
        result["message"] = error or out
        return result

    result["status"] = "merged"
    result["message"] = out or f"the branch of the task holds '{source}'"
    return result


def state(task_id, root=None):
    """Return the git state of the task.

    The dict holds the keys branch, path, worktree, trunk, ahead, behind,
    conflicts, and merge_in_progress. The counts hold the commits of the branch
    of the task against the trunk.
    """
    root = Path(root) if root else aisdlc.find_project_root()
    branch = branch_of(task_id)
    path = path_of(root, task_id)
    info = {
        "branch": branch,
        "path": str(path),
        "worktree": path.is_dir(),
        "trunk": "",
        "ahead": 0,
        "behind": 0,
        "remote_ahead": 0,
        "conflicts": [],
        "merge_in_progress": False,
    }

    if not in_git_repository(root):
        return info

    trunk = trunk_of(root)
    info["trunk"] = trunk
    if trunk:
        info["ahead"] = commits_between(root, trunk, branch)
        info["behind"] = commits_between(root, branch, trunk)
        info["remote_ahead"] = remote_ahead(root, trunk)

    if path.is_dir():
        info["conflicts"] = conflicted_files(path)
        code, _, _ = run_git(["rev-parse", "--quiet", "--verify", "MERGE_HEAD"], cwd=path)
        info["merge_in_progress"] = code == 0

    return info
