#!/usr/bin/env python3
"""Measures the coverage of every check of the repository.

The script copies the repository into a temporary workspace. It runs every
check with the tracer of the plugin turned on. The tracer records the executed
lines of every copy of the plugin, also the copies that the checks make in
their own temporary folders.

The script writes one report. The report holds the lines of every file of the
plugin that every check executed.

It uses the standard library only.
"""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run import SUITES, ignore_entry  # noqa: E402


def main():
    repo = Path(sys.argv[1]).resolve()
    root = Path(sys.argv[2]).resolve()
    out = Path(sys.argv[3]).resolve()

    workspace = root / "coverage"
    if workspace.exists():
        shutil.rmtree(workspace)
    shutil.copytree(repo, workspace, ignore=ignore_entry, symlinks=True)
    for cache in workspace.rglob("__pycache__"):
        shutil.rmtree(cache, ignore_errors=True)

    support = root / "support"
    support.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(Path(__file__).resolve().parent / "trace.py", support / "sitecustomize.py")

    report = {}
    for name, script in SUITES:
        traces = root / "traces" / name
        if traces.exists():
            shutil.rmtree(traces)
        traces.mkdir(parents=True, exist_ok=True)
        environment = dict(os.environ)
        environment.pop("CLAUDE_PROJECT_DIR", None)
        environment["AISDLC_TRACE_DIR"] = str(traces)
        environment["PYTHONPATH"] = str(support)
        environment["PYTHONDONTWRITEBYTECODE"] = "1"
        result = subprocess.run(
            [sys.executable, script],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            cwd=str(workspace),
            env=environment,
        )
        covered = {}
        for path in sorted(traces.glob("*.json")):
            payload = json.loads(path.read_text(encoding="utf-8"))
            for file_name, lines in payload.items():
                covered.setdefault(file_name, set()).update(lines)
        report[name] = {file_name: sorted(lines) for file_name, lines in covered.items()}
        print(f"{name}: code {result.returncode}, {len(covered)} files of the plugin", flush=True)

    out.write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(f"the report sits in {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
