#!/usr/bin/env python3
"""Checks the plugin manifest and the components of the plugin.

The script checks the fields of the manifest, the paths of the components, and
the front matter of every skill. It checks that every agent names the rules of
its role. It checks that the template of the map of the paths starts with the
marker of the constant. It checks that the skill of the route holds the same
marker. It uses the standard library only.
"""

import json
import re
import sys
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parents[1] / "aisdlc"
sys.path.insert(0, str(PLUGIN_ROOT / "scripts"))
import aisdlc  # noqa: E402

REQUIRED_FIELDS = ["name", "version", "description"]
COMPONENTS = {
    "skills": PLUGIN_ROOT / "skills",
    "agents": PLUGIN_ROOT / "agents",
    "hooks": PLUGIN_ROOT / "hooks" / "hooks.json",
    "scripts": PLUGIN_ROOT / "scripts",
    "profiles": PLUGIN_ROOT / "profiles",
    "schemas": PLUGIN_ROOT / "schemas",
}
SKILL_FIELDS = ["name", "description"]
PRINCIPLES_DIR = PLUGIN_ROOT / "docs" / "architecture" / "principles"
PRINCIPLES_MAPPING = PLUGIN_ROOT / "docs" / "architecture" / "principles-roles.json"
ROLE_PATTERN = re.compile(r"principles/([a-z-]+)\.md")


def check_manifest():
    """Return the errors of the manifest."""
    errors = []
    path = PLUGIN_ROOT / ".claude-plugin" / "plugin.json"
    if not path.is_file():
        return [f"the manifest {path} is missing"]

    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"the manifest is invalid JSON ({exc})"]

    for field in REQUIRED_FIELDS:
        if not manifest.get(field):
            errors.append(f"the manifest lacks the field '{field}'")

    name = manifest.get("name", "")
    if name and (name != name.lower() or " " in name):
        errors.append(f"the name '{name}' must be kebab-case")

    return errors


def check_components():
    """Return the errors of the components."""
    errors = []
    for name, path in COMPONENTS.items():
        if not path.exists():
            errors.append(f"the component '{name}' is missing at {path}")

    skills = COMPONENTS["skills"]
    if skills.is_dir():
        for skill_dir in sorted(skills.iterdir()):
            skill_file = skill_dir / "SKILL.md"
            if not skill_file.is_file():
                errors.append(f"the skill '{skill_dir.name}' has no SKILL.md")
                continue
            text = skill_file.read_text(encoding="utf-8")
            if not text.startswith("---"):
                errors.append(f"the skill '{skill_dir.name}' has no front matter")
                continue
            header = text.split("---", 2)[1]
            for field in SKILL_FIELDS:
                if f"{field}:" not in header:
                    errors.append(f"the skill '{skill_dir.name}' lacks the field '{field}'")

    agents = COMPONENTS["agents"]
    if agents.is_dir():
        for agent_file in sorted(agents.glob("*.md")):
            text = agent_file.read_text(encoding="utf-8")
            if not text.startswith("---"):
                errors.append(f"the agent '{agent_file.stem}' has no front matter")
                continue
            header = text.split("---", 2)[1]
            for field in SKILL_FIELDS:
                if f"{field}:" not in header:
                    errors.append(f"the agent '{agent_file.stem}' lacks the field '{field}'")

    hooks = COMPONENTS["hooks"]
    if hooks.is_file():
        try:
            config = json.loads(hooks.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"the hooks file is invalid JSON ({exc})")
        else:
            if "hooks" not in config:
                errors.append("the hooks file lacks the key 'hooks'")

    return errors


def check_principles():
    """Return the errors of the rules of the roles.

    Every agent names the file of its role. The mapping holds the role. The
    file of the role holds the rules of that role only.
    """
    errors = []
    if not PRINCIPLES_MAPPING.is_file():
        return [f"the mapping of the principles is missing at {PRINCIPLES_MAPPING}"]

    try:
        mapping = json.loads(PRINCIPLES_MAPPING.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"the mapping of the principles is invalid JSON ({exc})"]

    if not isinstance(mapping, dict) or not mapping:
        return ["the mapping of the principles holds no role"]

    agents = COMPONENTS["agents"]
    named = set()
    if agents.is_dir():
        for agent_file in sorted(agents.glob("*.md")):
            text = agent_file.read_text(encoding="utf-8")
            match = ROLE_PATTERN.search(text)
            if not match:
                errors.append(
                    f"the agent '{agent_file.stem}' names no file of the principles. "
                    f"The rule: every agent reads the rules of its role"
                )
                continue
            role = match.group(1)
            named.add(role)
            if role not in mapping:
                errors.append(
                    f"the agent '{agent_file.stem}' names the role '{role}'. "
                    f"The mapping holds no such role"
                )
            if not (PRINCIPLES_DIR / f"{role}.md").is_file():
                errors.append(
                    f"the file of the role '{role}' is missing at {PRINCIPLES_DIR}. "
                    f"The rule: the splitter writes the file of every role"
                )

    for role in sorted(mapping):
        if role not in named and not (PRINCIPLES_DIR / f"{role}.md").is_file():
            errors.append(
                f"the mapping holds the role '{role}' but no file exists. "
                f"The rule: the splitter writes the file of every role"
            )

    return errors


def check_domain_map_template():
    """Return the errors of the template of the map of the paths.

    The template starts with the marker of the constant. The gate reads the
    marker. The template and the constant must agree.
    """
    errors = []
    template = PLUGIN_ROOT / "docs" / "architecture" / "domain-map-template.md"
    if not template.is_file():
        return [f"the template of the map of the paths is missing at {template}"]

    marker = getattr(aisdlc, "DOMAIN_MAP_MARKER", "")
    if not marker:
        return ["the module aisdlc holds no constant DOMAIN_MAP_MARKER"]

    lines = template.read_text(encoding="utf-8").splitlines()
    if not lines:
        return [f"the template of the map of the paths is empty at {template}"]

    if lines[0].strip() != marker:
        errors.append(
            "the template of the map of the paths does not start with the marker. "
            f"The rule: the first line is '{marker}'"
        )

    return errors


def check_domain_map_marker_in_skill():
    """Return the errors of the marker of the map in the skill of the route.

    The skill reads the marker with the rule of the helper. The skill keeps
    the marker in its text. The constant and the skill must agree.
    """
    errors = []
    marker = getattr(aisdlc, "DOMAIN_MAP_MARKER", "")
    if not marker:
        return ["the module aisdlc holds no constant DOMAIN_MAP_MARKER"]

    skill = PLUGIN_ROOT / "skills" / "route" / "SKILL.md"
    if not skill.is_file():
        return [f"the skill of the route is missing at {skill}"]

    text = skill.read_text(encoding="utf-8")
    if marker not in text:
        errors.append(
            "the skill of the route holds no marker of the map of the paths. "
            f"The rule: the skill holds the line '{marker}'"
        )

    return errors


def main():
    errors = check_manifest() + check_components() + check_principles()
    errors += check_domain_map_template()
    errors += check_domain_map_marker_in_skill()

    for error in errors:
        print(f"ERROR: {error}")

    if errors:
        print(f"validate-plugin: FAILED ({len(errors)} errors)")
        return 1

    print("validate-plugin: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
