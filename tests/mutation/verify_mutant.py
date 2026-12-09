#!/usr/bin/env python3
"""Checks one surviving mutant by hand.

The script copies the repository into a temporary folder. It applies one
mutation to one file and runs one suite. It prints the code of the suite and
the lines that name the failed cases. The reader sees whether the mutant
really survives.

Usage:
    python verify_mutant.py <repo> <file> <line> <operator> <suite>

It uses the standard library only.
"""

import ast
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mutate  # noqa: E402


def main():
    repo = Path(sys.argv[1]).resolve()
    relative = sys.argv[2]
    line = int(sys.argv[3])
    operator = sys.argv[4]
    suite = sys.argv[5]

    temp = Path(tempfile.mkdtemp(prefix="aisdlc-verify-"))
    workspace = temp / "repo"
    shutil.copytree(repo, workspace, ignore=shutil.ignore_patterns(".git", ".worktrees", "__pycache__"))

    path = workspace / relative
    source = path.read_text(encoding="utf-8")
    tree = ast.parse(source)
    candidates = [
        item
        for item in mutate.collect(tree)
        if item.key[0] == line and item.op == operator
    ]
    if not candidates:
        print(f"no mutant of the operator '{operator}' stands on the line {line}")
        shutil.rmtree(temp, ignore_errors=True)
        return 1

    for candidate in candidates:
        text = mutate.mutate_source(source, candidate)
        if text is None:
            print(f"the change failed: {candidate.label}")
            continue
        path.write_text(text, encoding="utf-8")
        environment = dict(__import__("os").environ)
        environment.pop("CLAUDE_PROJECT_DIR", None)
        environment["PYTHONDONTWRITEBYTECODE"] = "1"
        result = subprocess.run(
            [sys.executable, suite],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            cwd=str(workspace),
            env=environment,
            timeout=300,
        )
        print(f"=== {candidate.label}")
        print(f"the suite '{suite}' returned the code {result.returncode}")
        for text_line in result.stdout.splitlines():
            if "ERROR" in text_line or "FAILED" in text_line or "OK" in text_line:
                print(f"   {text_line}")
        path.write_text(source, encoding="utf-8")

    shutil.rmtree(temp, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
