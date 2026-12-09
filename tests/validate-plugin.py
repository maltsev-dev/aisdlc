#!/usr/bin/env python3
"""Checks the plugin manifest and the components of the plugin.

The script checks the fields of the manifest, the paths of the components, and
the front matter of every skill. It checks that every agent names the rules of
its role. It checks that every artifact of the framework owns a template and
that the template holds the sections of the contract. It checks the fields of
the schema of the state. It uses the standard library only.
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
TEMPLATES_DIR = PLUGIN_ROOT / "templates"
STATE_SCHEMA = PLUGIN_ROOT / "schemas" / "state.schema.json"
STATE_FIELDS = ["branch", "base_commit"]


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


def check_researcher_agent():
    """Return the errors of the agent 'researcher'."""
    errors = []
    path = PLUGIN_ROOT / "agents" / "researcher.md"
    if not path.is_file():
        return [f"the agent 'researcher' is missing at {path}"]

    text = path.read_text(encoding="utf-8")
    meta = aisdlc.read_front_matter(path)
    tools = [tool.strip() for tool in (meta.get("tools") or "").split(",")]
    if "Task" not in tools:
        errors.append(
            "the agent 'researcher' does not hold the tool 'Task'. "
            "The rule: the researcher launches the subagents of the exploration"
        )

    for marker in ["CLAUDE.md", "AGENTS.md"]:
        if marker not in text:
            errors.append(
                f"the agent 'researcher' does not name the document '{marker}'. "
                "The rule: the researcher does not read the documents of the repository"
            )

    for stage in ["reconnaissance", "skeleton", "trace", "synthesis"]:
        if stage not in text.lower():
            errors.append(
                f"the agent 'researcher' does not name the stage '{stage}'. "
                "The rule: the exploration holds four stages"
            )

    for section in aisdlc.REQUIRED_SECTIONS.get("02-research.md", []):
        if section not in text:
            errors.append(
                f"the agent 'researcher' does not name the section '{section}'. "
                "The rule: the agent writes the sections of the contract"
            )
    return errors


def check_research_skill():
    """Return the errors of the skill 'research'."""
    errors = []
    path = PLUGIN_ROOT / "skills" / "research" / "SKILL.md"
    if not path.is_file():
        return [f"the skill 'research' is missing at {path}"]

    text = path.read_text(encoding="utf-8")
    if "`Skill`" not in text:
        errors.append(
            "the skill 'research' does not name the tool 'Skill'. "
            "The rule: the phase 'research' starts the next phase of the routing with the tool 'Skill'"
        )
    if "routing" not in text:
        errors.append(
            "the skill 'research' does not name the routing. "
            "The rule: the phase 'research' starts the next phase of the routing, not a fixed phase"
        )
    if "reply.py" not in text:
        errors.append(
            "the skill 'research' does not name the script 'reply.py'. "
            "The rule: the line 'Next' of the script names the next phase of the routing"
        )
    return errors


def check_templates():
    """Return the errors of the templates of the artifacts.

    Every artifact of the framework owns a template. The template holds the
    marker of a template and the sections that the contract requires.
    """
    errors = []
    artifacts = []
    for files in aisdlc.ARTIFACTS.values():
        for file_name in files:
            artifacts.append(file_name)
            path = TEMPLATES_DIR / file_name
            if not path.is_file():
                errors.append(f"the template of the artifact '{file_name}' is missing at {path}")
                continue

            text = path.read_text(encoding="utf-8")
            if aisdlc.TEMPLATE_MARKER not in text:
                errors.append(
                    f"the template '{file_name}' holds no marker. "
                    f"The rule: a template holds the marker '{aisdlc.TEMPLATE_MARKER}'"
                )

            sections = aisdlc.find_sections(text)
            for required in aisdlc.REQUIRED_SECTIONS.get(file_name, []):
                if required not in sections:
                    errors.append(
                        f"the template '{file_name}' lacks '{required}'. "
                        "The rule: the template holds the sections of the contract"
                    )

            meta = aisdlc.read_front_matter(path)
            if not meta:
                errors.append(f"the template '{file_name}' has no front matter")
                continue
            if meta.get("status") != "draft":
                errors.append(
                    f"the template '{file_name}' holds the status '{meta.get('status')}'. "
                    "The rule: a template holds the status 'draft'"
                )
            if meta.get("approved_by") != "null":
                errors.append(
                    f"the template '{file_name}' holds the approved_by '{meta.get('approved_by')}'. "
                    "The rule: a template holds the approver 'null'"
                )

    if TEMPLATES_DIR.is_dir():
        for path in sorted(TEMPLATES_DIR.glob("*.md")):
            if path.name not in artifacts:
                errors.append(
                    f"the template '{path.name}' owns no artifact. "
                    "The rule: every template belongs to an artifact of the framework"
                )

    return errors


def check_state_schema():
    """Return the errors of the schema of the state."""
    errors = []
    if not STATE_SCHEMA.is_file():
        return [f"the schema of the state is missing at {STATE_SCHEMA}"]

    try:
        schema = json.loads(STATE_SCHEMA.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"the schema of the state is invalid JSON ({exc})"]

    properties = schema.get("properties") or {}
    for field in STATE_FIELDS:
        if field not in properties:
            errors.append(
                f"the schema of the state lacks the property '{field}'. "
                "The rule: the state holds the branch and the base commit"
            )
    return errors


def main():
    errors = (
        check_manifest()
        + check_components()
        + check_principles()
        + check_researcher_agent()
        + check_research_skill()
        + check_templates()
        + check_state_schema()
    )

    for error in errors:
        print(f"ERROR: {error}")

    if errors:
        print(f"validate-plugin: FAILED ({len(errors)} errors)")
        return 1

    print("validate-plugin: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
