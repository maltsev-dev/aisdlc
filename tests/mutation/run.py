#!/usr/bin/env python3
"""Runs the mutation testing of the plugin of AISDLC.

The script copies the repository into a temporary workspace. Every worker gets
its own copy of the workspace. The script applies one mutation to one file of
the workspace and runs the checks of the repository against the copy.

A mutant that makes a check fail is killed. A mutant that makes every check
pass survives. A surviving mutant shows a weak place of the test coverage.

The flag --core limits the run to the files of the core of the plugin. The
flag --min-score sets the score that the run must reach. The script returns
the code 1 when the score sits under the limit.

The script uses the standard library only.
"""

import argparse
import ast
import json
import multiprocessing
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mutate  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]

VALIDATORS = [
    ("validate-state", "aisdlc/scripts/validate-state.py"),
    ("validate-artifacts", "aisdlc/scripts/validate-artifacts.py"),
    ("validate-traceability", "aisdlc/scripts/validate-traceability.py"),
    ("validate-phase-graph", "aisdlc/scripts/validate-phase-graph.py"),
]

SUITES = VALIDATORS + [
    ("split-principles", "tests/split-principles.py"),
    ("validate-plugin", "tests/validate-plugin.py"),
    ("test-router", "tests/test-router.py"),
    ("test-traceability", "tests/test-traceability.py"),
    ("test-runner", "tests/test-runner.py"),
    ("test-reply", "tests/test-reply.py"),
    ("test-approval-bypass", "tests/test-approval-bypass.py"),
    ("test-phase-gate", "tests/test-phase-gate.py"),
    ("test-approval", "tests/test-approval.py"),
    ("test-cleanup", "tests/test-cleanup.py"),
    ("test-task-cli", "tests/test-task-cli.py"),
    ("test-validators", "tests/test-validators.py"),
    ("test-components", "tests/test-components.py"),
    ("test-sessions", "tests/test-sessions.py"),
]

ORDER = {
    "aisdlc/scripts/aisdlc.py": [
        "validate-artifacts", "validate-state", "validate-traceability",
        "validate-phase-graph", "test-router", "test-traceability", "test-runner",
        "validate-plugin", "split-principles", "test-reply", "test-approval-bypass",
        "test-phase-gate", "test-approval", "test-cleanup", "test-task-cli",
    ],
    "aisdlc/scripts/transition.py": [
        "test-approval", "test-approval-bypass", "validate-state", "test-phase-gate",
        "test-task-cli",
    ],
    "aisdlc/scripts/store.py": [
        "test-approval", "test-approval-bypass", "test-phase-gate", "test-task-cli",
    ],
    "aisdlc/scripts/advance-state.py": [
        "test-approval", "test-approval-bypass", "validate-state", "test-phase-gate",
        "test-task-cli",
    ],
    "aisdlc/scripts/validate-artifacts.py": [
        "validate-artifacts", "test-phase-gate", "test-approval",
    ],
    "aisdlc/scripts/validate-state.py": [
        "validate-state", "test-approval", "test-phase-gate",
    ],
    "aisdlc/scripts/validate-traceability.py": [
        "validate-traceability", "test-traceability", "test-approval",
    ],
    "aisdlc/scripts/validate-phase-graph.py": [
        "validate-phase-graph", "test-phase-gate",
    ],
    "aisdlc/scripts/phase-gate.py": [
        "test-phase-gate", "test-approval",
    ],
    "aisdlc/scripts/task.py": [
        "test-task-cli", "test-phase-gate", "test-reply", "test-cleanup",
    ],
    "aisdlc/scripts/route-task.py": ["test-router", "test-phase-gate"],
    "aisdlc/scripts/reply.py": ["test-reply"],
    "aisdlc/scripts/migrate-state.py": ["test-approval", "test-phase-gate"],
    "aisdlc/scripts/cleanup.py": ["test-cleanup", "test-task-cli"],
    "aisdlc/scripts/worktree.py": ["test-task-cli", "test-cleanup"],
    "aisdlc/scripts/statusline.py": ["test-reply", "test-phase-gate"],
    "aisdlc/hooks/protect-paths.py": ["test-approval", "test-task-cli"],
    "aisdlc/hooks/skill-gate.py": ["test-task-cli", "test-reply"],
    "aisdlc/hooks/post-edit.py": ["test-approval", "test-task-cli"],
    "aisdlc/hooks/task-status.py": ["test-task-cli"],
}

SKIP_DIRS = {".git", ".worktrees", "__pycache__", ".superpowers", ".pytest_cache"}

CORE_FILES = [
    "aisdlc/scripts/aisdlc.py",
    "aisdlc/scripts/transition.py",
    "aisdlc/scripts/store.py",
    "aisdlc/scripts/phase-gate.py",
    "aisdlc/scripts/advance-state.py",
    "aisdlc/scripts/validate-state.py",
    "aisdlc/scripts/validate-artifacts.py",
    "aisdlc/scripts/validate-traceability.py",
    "aisdlc/scripts/validate-phase-graph.py",
    "aisdlc/scripts/route-task.py",
    "aisdlc/scripts/reply.py",
    "aisdlc/hooks/protect-paths.py",
    "aisdlc/hooks/skill-gate.py",
]

MIN_SCORE = 80.0

COST = {
    "validate-state": 1,
    "validate-artifacts": 1,
    "validate-traceability": 1,
    "validate-phase-graph": 1,
    "split-principles": 1,
    "validate-plugin": 1,
    "test-router": 2,
    "test-traceability": 2,
    "test-runner": 1,
    "test-reply": 3,
    "test-approval-bypass": 3,
    "test-phase-gate": 5,
    "test-approval": 8,
    "test-cleanup": 9,
    "test-task-cli": 13,
}

WORKSPACE = None
PRISTINE = None
TIMEOUT = 60


def ignore_entry(path, names):
    """Return the names that the copy of the workspace leaves out."""
    ignored = set()
    for name in names:
        if name in SKIP_DIRS:
            ignored.add(name)
        if name.endswith(".pyc"):
            ignored.add(name)
    return ignored


def copy_workspace(repo, root):
    """Copy the repository into a workspace. Return the path of the workspace."""
    workspace = Path(root)
    if workspace.exists():
        shutil.rmtree(workspace)
    shutil.copytree(repo, workspace, ignore=ignore_entry, symlinks=True)
    for cache in workspace.rglob("__pycache__"):
        shutil.rmtree(cache, ignore_errors=True)
    return workspace


def suite_order(target):
    """Return the suites in the order of the run. The relevant suite runs first."""
    names = [name for name, _ in SUITES]
    preferred = ORDER.get(target, [])
    ordered = [name for name in preferred if name in names]
    ordered.extend(name for name in names if name not in ordered)
    return ordered


def run_suite(name, workspace):
    """Run one suite. Return the code and the output.

    The function kills the whole tree of the process when the suite runs too
    long. The kill of the process alone leaves a grandchild that holds the
    pipe of the output. The reader of the pipe then waits for ever.
    """
    script = dict(SUITES)[name]
    environment = dict(os.environ)
    environment.pop("CLAUDE_PROJECT_DIR", None)
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    try:
        process = subprocess.Popen(
            [sys.executable, script],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            cwd=str(workspace),
            env=environment,
            stdin=subprocess.DEVNULL,
        )
    except OSError as exc:
        return 125, f"the suite cannot start: {exc}"
    try:
        output = process.communicate(timeout=TIMEOUT)[0]
    except subprocess.TimeoutExpired:
        kill_tree(process.pid)
        try:
            output = process.communicate(timeout=15)[0]
        except subprocess.TimeoutExpired:
            process.kill()
            output = ""
        return 124, (output or "")[-2000:] + "\nthe suite timed out"
    return process.returncode, (output or "")[-2000:]


def kill_tree(pid):
    """Kill the process and every process that it started."""
    if os.name == "nt":
        subprocess.run(
            ["taskkill", "/F", "/T", "/PID", str(pid)],
            capture_output=True,
            text=True,
        )
        return
    try:
        os.killpg(os.getpgid(pid), 9)
    except (OSError, AttributeError):
        pass


def check_suite(name, workspace):
    """Run one suite. Return True when the suite passes."""
    code, _ = run_suite(name, workspace)
    return code == 0


def worker_init(repo, root):
    """Prepare the workspace of the worker."""
    global WORKSPACE, PRISTINE
    worker = multiprocessing.current_process().name
    base = Path(root) / worker
    WORKSPACE = copy_workspace(repo, base)
    PRISTINE = base / "pristine"
    shutil.copytree(WORKSPACE, PRISTINE, ignore=ignore_entry, symlinks=True)


def run_mutant(item):
    """Run one mutant. Return the result of the mutant."""
    target, label, op = item[0], item[1], item[2]
    relative = Path(target)
    path = WORKSPACE / relative
    original = (PRISTINE / relative).read_text(encoding="utf-8")
    mutation = mutate.Mutation(op, tuple(item[3]), label, item[4], item[5])
    suites = item[6] if len(item) > 6 and item[6] else [name for name, _ in SUITES]
    try:
        mutated = mutate.mutate_source(original, mutation)
    except Exception as exc:  # noqa: BLE001
        return {
            "target": target,
            "label": label,
            "op": op,
            "status": "error",
            "detail": f"the change failed: {exc}",
        }
    if mutated is None:
        return {
            "target": target,
            "label": label,
            "op": op,
            "status": "error",
            "detail": "the engine found no node for the change",
        }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(mutated, encoding="utf-8")
    started = time.time()
    killer = ""
    output = ""
    try:
        for name in suites:
            code, text = run_suite(name, WORKSPACE)
            if code != 0:
                killer = name
                output = text
                break
    finally:
        path.write_text(original, encoding="utf-8")
    elapsed = round(time.time() - started, 1)
    if killer:
        return {
            "target": target,
            "label": label,
            "op": op,
            "status": "killed",
            "killer": killer,
            "seconds": elapsed,
            "key": list(mutation.key),
            "index": mutation.index,
            "extra": mutation.extra,
        }
    return {
        "target": target,
        "label": label,
        "op": op,
        "status": "survived",
        "seconds": elapsed,
        "key": list(mutation.key),
        "index": mutation.index,
        "extra": mutation.extra,
    }


def build_items(repo, files, operators, coverage_path=None):
    """Return the list of the mutants to run.

    The function reads the report of the coverage. It keeps only the mutants
    that stand on a covered line. A mutant on an uncovered line shows a gap of
    the coverage, not a gap of the assertions.

    The report of the coverage holds the lines that every check executed. The
    function gives every mutant the checks that executed its line. A check
    that never ran the line cannot see the change of the mutant.
    """
    covered = {}
    observers = {}
    uncovered_files = []
    if coverage_path:
        data = json.loads(Path(coverage_path).read_text(encoding="utf-8"))
        if "results" in data and "suites" in data:
            data = data["suites"]
        for suite, files_map in data.items():
            for name, lines in files_map.items():
                relative = name.replace("\\", "/")
                if not relative.startswith("aisdlc/"):
                    continue
                covered.setdefault(relative, set()).update(lines)
                for line in lines:
                    observers.setdefault((relative, line), []).append(suite)
    items = []
    skipped = {}
    suites_map = {}
    for relative in files:
        path = Path(repo) / relative
        if not path.is_file():
            continue
        source = path.read_text(encoding="utf-8")
        try:
            tree = ast.parse(source)
        except SyntaxError as exc:
            print(f"SKIP {relative}: {exc}")
            continue
        lines = covered.get(relative)
        if coverage_path and lines is None:
            uncovered_files.append(relative)
            continue
        for mutation in mutate.collect(tree):
            if operators and mutation.op not in operators:
                continue
            if lines is not None and mutation.key[0] not in lines:
                skipped[relative] = skipped.get(relative, 0) + 1
                continue
            suites = observers.get((relative, mutation.key[0]), [])
            suites = sorted(set(suites), key=lambda name: COST.get(name, 99))
            screen = suites[:1]
            suites_map[(relative, mutation.label)] = suites
            items.append(
                (
                    relative,
                    mutation.label,
                    mutation.op,
                    list(mutation.key),
                    mutation.index,
                    mutation.extra,
                    screen,
                    suites,
                )
            )
    return items, skipped, uncovered_files, suites_map


def baseline(repo, root):
    """Run every suite against a clean copy. Return the list of the suites that fail."""
    workspace = copy_workspace(repo, Path(root) / "baseline")
    failed = []
    for name, _ in SUITES:
        code, text = run_suite(name, workspace)
        if code != 0:
            failed.append({"suite": name, "output": text[-1500:]})
    return failed


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default="")
    parser.add_argument("--root", required=True)
    parser.add_argument("--files", default="")
    parser.add_argument("--ops", default="")
    parser.add_argument("--jobs", type=int, default=6)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--out", default="")
    parser.add_argument("--coverage", default="")
    parser.add_argument("--journal", default="")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--core", action="store_true")
    parser.add_argument("--min-score", type=float, default=MIN_SCORE)
    args = parser.parse_args()

    repo = Path(args.repo).resolve() if args.repo else REPO_ROOT
    root = Path(args.root).resolve()
    root.mkdir(parents=True, exist_ok=True)

    if args.core:
        files = list(CORE_FILES)
    elif args.files:
        files = [item for item in args.files.split(",") if item]
    else:
        files = []
        for folder in ["aisdlc/scripts", "aisdlc/hooks"]:
            for path in sorted((repo / folder).glob("*.py")):
                files.append(str(path.relative_to(repo)).replace("\\", "/"))

    operators = [item for item in args.ops.split(",") if item]

    print("the baseline of the checks", flush=True)
    failed = baseline(repo, root)
    if failed:
        for item in failed:
            print(f"FAIL {item['suite']}")
            print(item["output"])
        print("the baseline failed. The run stops here")
        return 2
    print("the baseline passes", flush=True)

    items, skipped, uncovered_files, suites_map = build_items(repo, files, operators, args.coverage or None)
    done = []
    if args.resume and args.journal and Path(args.journal).is_file():
        seen = {}
        for line in Path(args.journal).read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            record = json.loads(line)
            seen[(record["target"], record["label"])] = record
        done = list(seen.values())
        keys = {(item["target"], item["label"]) for item in done}
        items = [item for item in items if (item[0], item[1]) not in keys]
        print(f"the journal holds {len(done)} mutants. The run holds {len(items)} new mutants", flush=True)
    if args.limit:
        items = items[: args.limit]
    print(f"the run holds {len(items)} mutants over {len(files)} files", flush=True)
    if uncovered_files:
        print(f"the coverage never ran {len(uncovered_files)} files: {uncovered_files}")
    if skipped:
        print("the run left out the mutants of the uncovered lines:")
        for name in sorted(skipped):
            print(f"  {name}: {skipped[name]} mutants")

    started = time.time()
    context = multiprocessing.Pool(
        processes=args.jobs, initializer=worker_init, initargs=(str(repo), str(root))
    )
    results = []
    journal = Path(args.journal) if args.journal else None
    try:
        for index, result in enumerate(context.imap_unordered(run_mutant, items, chunksize=1), 1):
            results.append(result)
            if journal:
                with journal.open("a", encoding="utf-8") as handle:
                    handle.write(json.dumps(result) + "\n")
            if index % 50 == 0:
                killed = sum(1 for item in results if item["status"] == "killed")
                print(f"  screen {index}/{len(items)} mutants, killed {killed}", flush=True)
    finally:
        context.close()
        context.join()

    print(f"the screen took {round(time.time() - started, 1)}s", flush=True)

    results = done + results
    confirm = []
    for item in results:
        if item["status"] != "survived":
            continue
        suites = suites_map.get((item["target"], item["label"]), [])
        if not suites:
            continue
        source = next(
            (
                one
                for one in items
                if one[0] == item["target"] and one[1] == item["label"]
            ),
            None,
        )
        if source is not None:
            confirm.append(source[:6] + (suites, suites))
            continue
        confirm.append(
            (
                item["target"],
                item["label"],
                item["op"],
                item.get("key", [0, 0, "Constant"]),
                item.get("index", -1),
                item.get("extra"),
                suites,
                suites,
            )
        )
    print(f"the confirmation holds {len(confirm)} mutants", flush=True)

    context = multiprocessing.Pool(
        processes=args.jobs, initializer=worker_init, initargs=(str(repo), str(root))
    )
    confirmed = {}
    try:
        for index, result in enumerate(context.imap_unordered(run_mutant, confirm, chunksize=1), 1):
            confirmed[(result["target"], result["label"])] = result
            if journal:
                with journal.open("a", encoding="utf-8") as handle:
                    handle.write(json.dumps(result) + "\n")
            if index % 25 == 0:
                print(f"  confirm {index}/{len(confirm)} mutants", flush=True)
    finally:
        context.close()
        context.join()

    for item in results:
        if item["status"] != "survived":
            continue
        better = confirmed.get((item["target"], item["label"]))
        if better and better["status"] == "killed":
            item["status"] = "killed"
            item["killer"] = better.get("killer", "")
            item["phase"] = "confirm"

    print(f"the run took {round(time.time() - started, 1)}s", flush=True)

    survivors = [item for item in results if item["status"] == "survived"]
    errors = [item for item in results if item["status"] == "error"]
    killed = [item for item in results if item["status"] == "killed"]
    summary = {
        "total": len(results),
        "killed": len(killed),
        "survived": len(survivors),
        "errors": len(errors),
        "seconds": round(time.time() - started, 1),
    }
    print(json.dumps(summary, indent=2))

    by_file = {}
    for item in results:
        entry = by_file.setdefault(item["target"], {"killed": 0, "survived": 0, "error": 0})
        entry[item["status"]] = entry.get(item["status"], 0) + 1
    print("")
    for name in sorted(by_file):
        entry = by_file[name]
        total = entry["killed"] + entry["survived"] + entry["error"]
        rate = round(100 * entry["killed"] / total, 1) if total else 0
        print(f"{name}: killed {entry['killed']}/{total} ({rate}%) survived {entry['survived']}")

    if args.out:
        out = Path(args.out)
        out.write_text(
            json.dumps(
                {
                    "summary": summary,
                    "skipped_uncovered": skipped,
                    "files_without_coverage": uncovered_files,
                    "results": results,
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        print(f"the report sits in {out}")

    score = 100 * summary["killed"] / summary["total"] if summary["total"] else 0.0
    print(f"the score of the mutation is {round(score, 1)} percent")
    if score < args.min_score:
        print(
            f"mutation: the score {round(score, 1)} sits under the limit {args.min_score}. "
            f"The run fails",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
