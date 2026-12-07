#!/usr/bin/env python3
"""Splits the engineering principles into one extract per role.

The canonical file holds every rule. The mapping holds the rules of each role.
The script writes one extract per role into the folder of the principles.

The extract is generated. Never edit it by hand. Change the canonical file or
the mapping, then run the script with --write.

Usage:
    python aisdlc/scripts/split-principles.py
    python aisdlc/scripts/split-principles.py --write
"""

import json
import re
import sys
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parents[1]
SOURCE = PLUGIN_ROOT / "docs" / "architecture" / "engineering-principles.md"
MAPPING = PLUGIN_ROOT / "docs" / "architecture" / "principles-roles.json"
TARGET_DIR = PLUGIN_ROOT / "docs" / "architecture" / "principles"

RULE_PATTERN = re.compile(r"^##\s+(\d+)\.\s+(.+)$", re.MULTILINE)
TAIL_SECTIONS = ["Final priorities", "Definition of done"]


def read_source():
    """Return the text of the canonical file. Return an empty string when it is missing."""
    if not SOURCE.is_file():
        return ""
    return SOURCE.read_text(encoding="utf-8")


def read_mapping():
    """Return the mapping of the roles. Return an empty dict when it is missing or broken."""
    if not MAPPING.is_file():
        return {}
    try:
        data = json.loads(MAPPING.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    if not isinstance(data, dict):
        return {}
    return data


def read_rules(text):
    """Return the rules of the canonical file. The key is the number of the rule."""
    rules = {}
    matches = list(RULE_PATTERN.finditer(text))
    for index, match in enumerate(matches):
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        body = text[start:end]
        stop = body.find("\n## ")
        if stop != -1:
            body = body[:stop]
        rules[int(match.group(1))] = {
            "title": match.group(2).strip(),
            "body": body.strip("\n"),
        }
    return rules


def read_tail(text):
    """Return the tail sections of the canonical file. The key is the name of the section."""
    tail = {}
    for name in TAIL_SECTIONS:
        pattern = re.compile(
            r"^##\s+" + re.escape(name) + r"\s*$(.*?)(?=^##\s|\Z)", re.MULTILINE | re.DOTALL
        )
        match = pattern.search(text)
        tail[name] = match.group(1).strip("\n") if match else ""
    return tail


def build_extract(role, numbers, rules, tail):
    """Return the text of the extract of the role."""
    lines = [
        f"# Engineering Principles: {role}",
        "",
        "This file is generated. It holds the rules of this role only.",
        "Change the canonical file or the mapping, then run the splitter.",
        "",
    ]
    for number in numbers:
        rule = rules.get(number)
        if rule is None:
            continue
        lines.append(f"## {number}. {rule['title']}")
        lines.append("")
        lines.append(rule["body"])
        lines.append("")
    for name in TAIL_SECTIONS:
        lines.append(f"## {name}")
        lines.append("")
        lines.append(tail.get(name, ""))
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def main():
    write = "--write" in sys.argv
    text = read_source()
    mapping = read_mapping()
    if not text:
        print(f"split-principles: the source {SOURCE} is missing")
        return 1
    if not mapping:
        print(f"split-principles: the mapping {MAPPING} is missing or broken")
        return 1

    rules = read_rules(text)
    tail = read_tail(text)
    TARGET_DIR.mkdir(parents=True, exist_ok=True)

    errors = []
    for role, numbers in sorted(mapping.items()):
        for number in numbers:
            if number not in rules:
                errors.append(f"the role '{role}' names the rule {number}. The source has no such rule")
        content = build_extract(role, numbers, rules, tail)
        target = TARGET_DIR / f"{role}.md"
        if write:
            target.write_text(content, encoding="utf-8", newline="\n")
        elif not target.is_file() or target.read_text(encoding="utf-8") != content:
            errors.append(f"the extract of the role '{role}' is stale. Run the script with --write")

    for error in errors:
        print(f"ERROR: {error}")

    if errors:
        print(f"split-principles: FAILED ({len(errors)} errors)")
        return 1

    if write:
        print(f"split-principles: OK ({len(mapping)} roles written)")
    else:
        print(f"split-principles: OK ({len(mapping)} roles)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
