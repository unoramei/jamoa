"""render.py turns .jamoa/project.md into the team's files, and never overwrites without being told to."""

import importlib.util

import pytest
from test_skills import ROOT, frontmatter
from test_templates import ROLES, TEMPLATES

SKILL = ROOT / "skills" / "build-team"
spec = importlib.util.spec_from_file_location("render", SKILL / "render.py")
render = importlib.util.module_from_spec(spec)
spec.loader.exec_module(render)

PROJECT_MD = """\
---
jamoa: 1
updated: 2026-12-13
---

# shop: api

## Brief

Orders API for the web shop. Correctness matters more than speed.

## Stack

- Python 3.12, FastAPI

## Layout

- `app/` — the service
- `tests/unit/` — fast tests
- `tests/e2e/` — slow tests against a real database

## Commands

| Purpose | Command |
|---|---|
| install | `pip install -e .` |
| test | `pytest -q | tee out.txt` |

## Do not touch

- `migrations/` — applied in production

## Dangerous commands

- `git push --force` — rewrites history

## Review

The owner reviews every pull request.

## Conventions

- none

## Unknowns

- none
"""


@pytest.fixture
def project(tmp_path):
    (tmp_path / ".jamoa").mkdir()
    (tmp_path / ".jamoa" / "project.md").write_text(PROJECT_MD, encoding="utf-8")
    return tmp_path


def run(project, *args):
    return render.main(["--project", str(project), *args])


def agent(project, role):
    return project / ".claude" / "agents" / f"{role}.md"


def test_dry_run_writes_nothing(project, capsys):
    assert run(project) == 0
    out = capsys.readouterr().out
    assert not (project / ".claude").exists() and not (project / ".gitignore").exists()
    for role in ROLES:
        assert f"new      .claude/agents/{role}.md" in out
    assert "new      .jamoa/team.md" in out


def test_write_fills_every_template(project, capsys):
    assert run(project, "--write") == 0
    for role, (model, _tools) in ROLES.items():
        text = agent(project, role).read_text(encoding="utf-8")
        meta = frontmatter(agent(project, role))
        assert "{{" not in text
        assert meta["name"] == role and meta["model"] == model
        assert ": " not in meta["description"]  # "shop: api" must not break the YAML
        assert "Orders API for the web shop." in text
        assert "Test command: `pytest -q | tee out.txt`." in text  # a pipe inside the table cell survives
        assert "Tests live in: `tests/unit/`, `tests/e2e/`." in text
        # everything below the project facts is the template, word for word
        template = (TEMPLATES / f"{role}.md").read_text(encoding="utf-8")
        assert text.split("## Limits", 1)[1].replace("pytest -q | tee out.txt", "{{TEST_COMMAND}}") == \
            template.split("## Limits", 1)[1]
    team = (project / ".jamoa" / "team.md").read_text(encoding="utf-8")
    assert "{{" not in team
    for role, (model, _tools) in ROLES.items():
        assert f"| {role} | {model} |" in team  # the map must not drift from the templates
    assert (project / ".gitignore").read_text(encoding="utf-8").splitlines() == [".jamoa/runs/", ".jamoa/log/"]


def test_second_run_changes_nothing(project, capsys):
    (project / ".gitignore").write_text("node_modules/", encoding="utf-8")  # no trailing newline
    run(project, "--write")
    capsys.readouterr()
    before = {p: p.read_bytes() for p in project.rglob("*") if p.is_file()}
    assert run(project, "--write") == 0
    out = capsys.readouterr().out
    assert "new " not in out and "differs" not in out and out.count("same ") == len(ROLES) + 1
    assert before == {p: p.read_bytes() for p in project.rglob("*") if p.is_file()}
    assert (project / ".gitignore").read_text(encoding="utf-8").splitlines() == \
        ["node_modules/", ".jamoa/runs/", ".jamoa/log/"]


def test_never_overwrites_without_being_told(project, capsys):
    run(project, "--write")
    mine = agent(project, "reviewer").read_text(encoding="utf-8") + "\nAlso check the changelog.\n"
    agent(project, "reviewer").write_text(mine, encoding="utf-8")
    capsys.readouterr()

    assert run(project) == 1  # dry run: something needs the user's decision
    out = capsys.readouterr().out
    assert "differs  .claude/agents/reviewer.md" in out and "-Also check the changelog." in out

    assert run(project, "--write") == 1
    assert agent(project, "reviewer").read_text(encoding="utf-8") == mine  # kept

    assert run(project, "--write", "--overwrite", "reviewer") == 0
    assert "Also check the changelog." not in agent(project, "reviewer").read_text(encoding="utf-8")


def test_test_paths_can_be_given(project, capsys):
    run(project, "--write", "--test-paths", "`spec/`")
    assert "Tests live in: `spec/`." in agent(project, "tester").read_text(encoding="utf-8")


@pytest.mark.parametrize("damage", [
    lambda text: None,                                        # no project.md at all
    lambda text: text.replace("| test |", "| check |"),       # no test command
    lambda text: text.replace("# shop: api\n", ""),           # no project name
])
def test_bad_project_file_is_an_error(project, capsys, damage):
    path = project / ".jamoa" / "project.md"
    text = damage(path.read_text(encoding="utf-8"))
    path.unlink() if text is None else path.write_text(text, encoding="utf-8")
    assert run(project, "--write") == 2
    assert "onboard" in capsys.readouterr().err
    assert not (project / ".claude").exists()


def test_skill_tells_the_same_story_as_the_script():
    skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    for word in ("render.py", "--write", "--overwrite", "--test-paths", "team-template.md", *render.IGNORED):
        assert word in skill
    assert tuple(ROLES) == render.ROLES
