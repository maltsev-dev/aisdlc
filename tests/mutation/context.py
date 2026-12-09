#!/usr/bin/env python3
"""Prints the source around every surviving mutant.

The script reads the report of the run and the source of the plugin. It prints
the lines of the source that hold the surviving mutants. The reader judges the
gap of the coverage from the code.

It uses the standard library only.
"""

import json
import re
import sys
from pathlib import Path


def main():
    report = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    repo = Path(sys.argv[2]).resolve()
    only = sys.argv[3] if len(sys.argv) > 3 else ""
    context = int(sys.argv[4]) if len(sys.argv) > 4 else 2

    survivors = [item for item in report["results"] if item["status"] == "survived"]
    sources = {}
    for item in survivors:
        if only and only not in item["target"]:
            continue
        target = item["target"]
        if target not in sources:
            path = repo / target
            sources[target] = path.read_text(encoding="utf-8").splitlines() if path.is_file() else []
        match = re.search(r"line (\d+)", item["label"])
        if not match:
            print(f"{target}  {item['op']}  {item['label']}")
            continue
        line = int(match.group(1))
        print(f"--- {target}:{line}  [{item['op']}] {item['label']}")
        start = max(0, line - 1 - context)
        for number in range(start, min(len(sources[target]), line + context)):
            mark = ">>" if number == line - 1 else "  "
            print(f"{mark} {number + 1:4d}  {sources[target][number]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
