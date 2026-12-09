#!/usr/bin/env python3
"""Manages the branch of a task.

The branch of the task holds the steps of the task. The work happens in the
root working directory of the project. The module creates the branch, checks
it out, syncs the branch with the trunk branch, and reports the state of the
git.

The module uses the standard library only.
"""

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aisdlc  # noqa: E402

LOCAL_TRUNKS = ["main", "master"]
REMOTE_TRUNKS = ["origin/main", "origin/master"]


def branch_of(task_id):
    """Return the default name of the branch of the task."""
    return f"task/{task_id}"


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


def head_commit(cwd=None):
    """Return the hash of the head commit. Return an empty string when the call fails."""
    code, out, _ = run_git(["rev-parse", "HEAD"], cwd=cwd)
    return out.strip() if code == 0 else ""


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


def create_branch(name, root=None):
    """Create the branch from the head commit when the branch misses.

    The function returns a dict with the keys status, branch, and message. The
    status is 'created', 'exists', 'skipped', or 'failed'. The function never
    removes anything.
    """
    root = Path(root) if root else aisdlc.find_project_root()
    result = {"status": "", "branch": name, "message": ""}

    if not in_git_repository(root):
        result["status"] = "skipped"
        result["message"] = "the project holds no git repository"
        return result

    if ref_exists(root, name):
        result["status"] = "exists"
        result["message"] = f"the branch '{name}' exists"
        return result

    code, out, error = run_git(["branch", name], cwd=root)
    if code != 0:
        result["status"] = "failed"
        result["message"] = error or out
        return result

    result["status"] = "created"
    result["message"] = f"the branch '{name}' holds the head commit"
    return result


def checkout(name, root=None):
    """Check the branch out in the root working directory.

    The function returns a dict with the keys status, branch, and message. The
    status is 'checked-out', 'skipped', or 'failed'.
    """
    root = Path(root) if root else aisdlc.find_project_root()
    result = {"status": "", "branch": name, "message": ""}

    if not in_git_repository(root):
        result["status"] = "skipped"
        result["message"] = "the project holds no git repository"
        return result

    code, out, error = run_git(["checkout", name], cwd=root)
    if code != 0:
        result["status"] = "failed"
        result["message"] = error or out
        return result

    result["status"] = "checked-out"
    result["message"] = f"the root working directory holds the branch '{name}'"
    return result


def create_branch_checkout(name, root=None):
    """Create the branch and check it out in the root working directory.

    The function returns a dict with the keys status, branch, and message. The
    status is 'checked-out', 'exists', 'skipped', or 'failed'.
    """
    root = Path(root) if root else aisdlc.find_project_root()
    created = create_branch(name, root)
    if created["status"] == "failed":
        return created
    if created["status"] == "skipped":
        return created

    checked = checkout(name, root)
    if checked["status"] == "failed":
        return checked

    checked["status"] = "checked-out"
    checked["message"] = f"the root working directory holds the branch '{name}'"
    return checked


def sync(task_id, root=None, branch=None):
    """Merge the trunk branch into the branch of the task.

    The merge happens in the root working directory. The function returns a dict
    with the keys status, trunk, conflicts, and message. The status is
    'up-to-date', 'merged', 'conflict', or 'failed'.
    """
    root = Path(root) if root else aisdlc.find_project_root()
    branch = branch or branch_of(task_id)
    result = {"status": "", "trunk": "", "conflicts": [], "message": "", "remote_ahead": 0}

    if not in_git_repository(root):
        result["status"] = "failed"
        result["message"] = "the project holds no git repository"
        return result

    if not ref_exists(root, branch):
        result["status"] = "failed"
        result["message"] = f"the branch '{branch}' does not exist"
        return result

    current = current_branch(root)
    if current and current != branch:
        result["status"] = "failed"
        result["message"] = (
            f"the root holds the branch '{current}'. "
            f"Check the branch of the task '{branch}' out first"
        )
        return result

    trunk = trunk_of(root)
    result["trunk"] = trunk
    if not trunk:
        result["status"] = "failed"
        result["message"] = "the repository holds no trunk branch"
        return result

    fetch(root)
    result["remote_ahead"] = remote_ahead(root, trunk)

    code, out, error = run_git(["merge", "--no-edit", trunk], cwd=root)
    if code == 0:
        result["status"] = "up-to-date" if "Already up to date" in out else "merged"
        result["message"] = out or f"the branch of the task holds the trunk '{trunk}'"
        return result

    conflicts = conflicted_files(root)
    if conflicts:
        result["status"] = "conflict"
        result["conflicts"] = conflicts
        result["message"] = f"the trunk '{trunk}' and the task conflict in {len(conflicts)} file(s)"
        return result

    result["status"] = "failed"
    result["message"] = error or out
    return result


def prepare(task_id, root=None, cwd=None, branch=None):
    """Bring the branch of the task up to date before a step.

    The function merges the trunk into the branch of the task. It runs in the
    root working directory. The conflict of the merge stays there, so the agent
    resolves it where it works.

    The function returns a dict with the keys status, trunk, conflicts, and
    message. The status is 'ready', 'merged', 'conflict', or 'failed'.
    """
    root = Path(root) if root else aisdlc.find_project_root()
    work = Path(cwd) if cwd else Path.cwd()
    branch = branch or branch_of(task_id)
    result = {"status": "", "trunk": "", "conflicts": [], "message": "", "fetched": ""}

    if not in_git_repository(work):
        result["status"] = "failed"
        result["message"] = "the working directory holds no git repository"
        return result

    current = current_branch(work)
    if current in LOCAL_TRUNKS:
        result["status"] = "failed"
        result["message"] = (
            f"the command must not run on the trunk '{current}'. "
            "Check the branch of the task out first"
        )
        return result

    if current and current != branch:
        result["status"] = "failed"
        result["message"] = (
            f"the root holds the branch '{current}'. "
            f"Check the branch of the task '{branch}' out first"
        )
        return result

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

    code, out, error = run_git(["merge", "--no-edit", trunk], cwd=work)
    if code == 0:
        result["status"] = "ready" if "Already up to date" in out else "merged"
        result["message"] = out or f"the branch of the task holds the trunk '{trunk}'"
        return result

    conflicts = conflicted_files(work)
    if conflicts:
        result["status"] = "conflict"
        result["conflicts"] = conflicts
        result["message"] = (
            f"the trunk '{trunk}' and the task conflict in {len(conflicts)} file(s)"
        )
        return result

    result["status"] = "failed"
    result["message"] = error or out
    return result


def state(task_id, root=None, branch=None):
    """Return the git state of the task.

    The dict holds the keys branch, root, trunk, ahead, behind, conflicts, and
    merge_in_progress. The counts hold the commits of the branch of the task
    against the trunk.
    """
    root = Path(root) if root else aisdlc.find_project_root()
    branch = branch or branch_of(task_id)
    info = {
        "branch": branch,
        "root": str(root),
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

    info["conflicts"] = conflicted_files(root)
    code, _, _ = run_git(["rev-parse", "--quiet", "--verify", "MERGE_HEAD"], cwd=root)
    info["merge_in_progress"] = code == 0

    return info
