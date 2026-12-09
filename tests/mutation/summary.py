#!/usr/bin/env python3
"""Prints the summary of the report of the mutation testing.

The script reads the report of the run. It prints the score of every file and
the list of the surviving mutants.

It uses the standard library only.
"""

import json
import sys
from collections import defaultdict
from pathlib import Path


def main():
    report = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    results = report["results"]

    by_file = defaultdict(lambda: {"killed": 0, "survived": 0, "error": 0})
    for item in results:
        by_file[item["target"]][item["status"]] += 1

    print("== the score of the files ==")
    rows = []
    for name, entry in by_file.items():
        total = entry["killed"] + entry["survived"] + entry["error"]
        rate = 100 * entry["killed"] / total if total else 0
        rows.append((rate, total, entry["killed"], entry["survived"], name))
    for rate, total, killed, survived, name in sorted(rows):
        print(f"{rate:6.1f}%  killed {killed:4d}/{total:4d}  survived {survived:4d}  {name}")

    print("")
    print("== the surviving mutants ==")
    survivors = [item for item in results if item["status"] == "survived"]
    for name in sorted(by_file):
        group = [item for item in survivors if item["target"] == name]
        if not group:
            continue
        print(f"--- {name} ({len(group)})")
        for item in group:
            print(f"    [{item['op']}] {item['label']}")

    print("")
    print("== the operators ==")
    by_op = defaultdict(lambda: [0, 0])
    for item in results:
        by_op[item["op"]][0 if item["status"] == "killed" else 1] += 1
    for op in sorted(by_op):
        killed, survived = by_op[op]
        total = killed + survived
        rate = 100 * killed / total if total else 0
        print(f"{rate:6.1f}%  killed {killed:4d}/{total:4d}  survived {survived:4d}  {op}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
