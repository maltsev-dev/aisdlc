#!/usr/bin/env python3
"""Prints one line about the task of the session. The hook never blocks.

The script reads the session JSON on stdin. The task comes from the binding of
the session.
"""

import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def main():
    try:
        sys.stdin.read()
    except Exception:
        pass
    result = subprocess.run(
        [sys.executable, str(SCRIPTS / "task.py"), "status"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    output = (result.stdout or "").strip()
    if output:
        print(output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
