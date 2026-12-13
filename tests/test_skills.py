"""Structure checks for skills.

What a skill makes Claude *do* can only be checked by real runs on sample projects
(see AGENTS.md). These tests guard the parts other components depend on by name.
"""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SKILLS = sorted(p.parent for p in (ROOT / "skills").glob("*/SKILL.md"))

# Sections of .jamoa/project.md that other skills, agents and hooks look up by heading.
# Renaming or reordering one is a format change: bump `jamoa:` in the template's frontmatter.
PROJECT_SECTIONS = ["Brief", "Stack", "Layout", "Commands", "Do not touch", "Dangerous commands",
                    "Review", "Conventions", "Unknowns"]


def frontmatter(path):
    match = re.match(r"---\n(.*?)\n---\n", path.read_text(encoding="utf-8"), re.S)
    assert match, f"{path} has no frontmatter"
    pairs = (line.split(":", 1) for line in match.group(1).splitlines() if ":" in line)
    return {key.strip(): value.strip() for key, value in pairs}


def test_onboard_skill_exists():
    assert ROOT / "skills" / "onboard" in SKILLS


@pytest.mark.parametrize("skill", SKILLS, ids=lambda p: p.name)
def test_skill_frontmatter(skill):
    meta = frontmatter(skill / "SKILL.md")
    assert meta["name"] == skill.name
    assert len(meta["description"]) >= 40  # the description is what makes Claude pick the skill


def test_project_template():
    template = ROOT / "skills" / "onboard" / "project-template.md"
    text = template.read_text(encoding="utf-8")
    assert frontmatter(template)["jamoa"] == "1"
    assert re.findall(r"^## (.+)$", text, re.M) == PROJECT_SECTIONS
    assert template.name in (ROOT / "skills" / "onboard" / "SKILL.md").read_text(encoding="utf-8")
