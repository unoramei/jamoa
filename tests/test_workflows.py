"""/jamoa:feature and /jamoa:bugfix: the parts that must agree with the agents and the team map.

What the workflows make Claude do is checked by real runs (see AGENTS.md).
"""

import re

import pytest
from test_skills import ROOT
from test_templates import ROLES, TEMPLATES

RULES = ROOT / "skills" / "feature" / "workflow.md"
TEAM_MAP = (ROOT / "skills" / "build-team" / "team-template.md").read_text(encoding="utf-8")
ORDER = {"feature": "Feature", "bugfix": "Bug fix"}  # skill: its line under "Order of work" in the team map


def skill(name):
    return (ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf-8")


def roles_in_order(text):
    return [word for word in re.findall(r"[a-z]+", text) if word in ROLES]


@pytest.mark.parametrize("name", ORDER)
def test_order_of_work_is_the_one_on_the_team_map(name):
    promised = re.search(rf"^- {ORDER[name]}: (.+)$", TEAM_MAP, re.M).group(1)
    steps = re.findall(r"^\d+\. \*\*(\w+)\*\*", skill(name), re.M)  # "1. **planner** ..."
    assert steps == roles_in_order(promised) and len(steps) == 4


@pytest.mark.parametrize("name", ORDER)
def test_both_workflows_follow_the_same_rules_file(name):
    assert "${CLAUDE_PLUGIN_ROOT}/skills/feature/workflow.md" in skill(name)
    assert RULES.is_file()
    assert f"/jamoa:{name}" in TEAM_MAP  # the team map tells the user how to start one


def test_rules_use_the_handoff_the_agents_write():
    rules = RULES.read_text(encoding="utf-8")
    for step in ("plan", "implement", "test", "review"):
        assert f"`{step}.md`" in rules
    handoff = (TEMPLATES / "planner.md").read_text(encoding="utf-8")
    for status in re.search(r"status: <(.+)>", handoff).group(1).split(" | "):
        assert f"`{status}`" in rules  # every status an agent may write has a rule
    assert "3 rounds" in rules  # ROADMAP: the loop stops after 3 rounds and asks the user
    assert ".jamoa/runs/" in rules


def test_the_reviewers_message_becomes_a_whole_handoff_file():
    # the reviewer cannot write, so the conductor saves its last message: it must be a complete file
    assert "first line is the `---`" in (TEMPLATES / "reviewer.md").read_text(encoding="utf-8")
    assert "does not start with the frontmatter" in RULES.read_text(encoding="utf-8")


def test_a_later_round_reaches_the_implementer():
    implementer = (TEMPLATES / "implementer.md").read_text(encoding="utf-8")
    assert "`test.md`" in implementer and "`review.md`" in implementer
