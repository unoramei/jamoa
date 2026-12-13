"""Agent templates: the design decisions that must not drift.

Each role gets only the tools its job needs, and the one who writes is never the one who checks.
"""

import re

import pytest
from test_skills import ROOT, frontmatter

TEMPLATES = ROOT / "skills" / "build-team" / "templates"

ROLES = {  # role: (model, tools)
    "planner": ("opus", ["Read", "Grep", "Glob", "Write"]),
    "implementer": ("sonnet", ["Read", "Grep", "Glob", "Edit", "Write", "Bash"]),
    "tester": ("sonnet", ["Read", "Grep", "Glob", "Edit", "Write", "Bash"]),
    "reviewer": ("opus", ["Read", "Grep", "Glob", "Bash"]),
}
PLACEHOLDERS = {"PROJECT_NAME", "BRIEF", "TEST_COMMAND", "TEST_PATHS"}  # all that build-team fills in
SECTIONS = ["Project", "Limits", "How you work", "Done when", "Handoff format"]


def text(role):
    return (TEMPLATES / f"{role}.md").read_text(encoding="utf-8")


def test_one_template_per_role():
    assert sorted(p.stem for p in TEMPLATES.glob("*.md")) == sorted(ROLES)


def test_templates_are_not_live_plugin_agents():
    # Claude Code loads every .md under agents/, sub-folders included, as a plugin agent:
    # a template there would run unfilled as `jamoa:templates:<role>`.
    assert not (ROOT / "agents").exists()


@pytest.mark.parametrize("role", sorted(ROLES))
def test_frontmatter(role):
    meta = frontmatter(TEMPLATES / f"{role}.md")
    model, tools = ROLES[role]
    assert meta["name"] == role
    assert meta["model"] == model
    assert [t.strip() for t in meta["tools"].split(",")] == tools
    assert len(meta["description"]) >= 40
    assert ": " not in meta["description"]  # colon + space ends a plain YAML value; /jamoa:feature is fine


@pytest.mark.parametrize("role", sorted(ROLES))
def test_body(role):
    body = text(role)
    prose = re.sub(r"^```.*?^```", "", body, flags=re.M | re.S)  # the handoff example has headings too
    assert re.findall(r"^## (.+)$", prose, re.M) == SECTIONS
    used = set(re.findall(r"\{\{(\w+)\}\}", body))
    assert {"PROJECT_NAME", "BRIEF", "TEST_COMMAND"} <= used <= PLACEHOLDERS
    assert ".jamoa/project.md" in body  # every agent reads the brief instead of trusting a stale copy


def test_handoff_format_is_the_same_everywhere():
    blocks = {text(role).split("## Handoff format\n", 1)[1] for role in ROLES}
    assert len(blocks) == 1
    assert "## Not sure about" in blocks.pop()


def test_writer_is_never_the_checker():
    tools = {role: set(spec[1]) for role, spec in ROLES.items()}
    assert not tools["reviewer"] & {"Edit", "Write"}  # the reviewer cannot "fix" what it reviews
    assert not tools["planner"] & {"Edit", "Bash"}    # the planner cannot touch code
