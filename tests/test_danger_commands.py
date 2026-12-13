"""danger-commands: a command on the project's dangerous list runs only after the user says yes.

It does not block. It answers "ask", which makes Claude Code put the call to the user, and refuse it
where nobody can answer (a `claude -p` run).
"""

import json

import pytest
from conftest import journal, run_hook

PROJECT_MD = """\
# demo

## Commands

| Purpose | Command |
|---|---|
| test | `pytest -q` |

## Dangerous commands

- `git push --force` — rewrites shared history
- `git push -f` — same as --force
- `git tag` — users pin tags
- `git push origin refs/tags/` — publishes a tag
- `twine upload` — publishes to PyPI

## Review

The owner reviews every pull request.
"""


@pytest.fixture
def listed(project):
    (project / ".jamoa" / "project.md").write_text(PROJECT_MD, encoding="utf-8", newline="\n")
    return project


def hook(project, command, tool="Bash"):
    return run_hook("danger_commands", project, tool, command=command)


def asked(result, entry, why):
    assert result.returncode == 0 and result.stderr == "", result.stderr
    answer = json.loads(result.stdout)["hookSpecificOutput"]
    assert answer["hookEventName"] == "PreToolUse" and answer["permissionDecision"] == "ask"
    reason = answer["permissionDecisionReason"]
    assert f"`{entry}`" in reason and why in reason
    assert "ask the user" in reason  # what the agent reads when nobody could answer (AGENTS.md rule 3)
    return True


def allowed(result):
    assert result.returncode == 0, result.stderr
    assert result.stdout == "" and result.stderr == ""
    return True


@pytest.mark.parametrize("command,entry,why", [
    ("git push --force", "git push --force", "rewrites shared history"),
    ("git push origin main --force", "git push --force", "rewrites shared history"),
    ("git -C . push --force origin main", "git push --force", "rewrites shared history"),
    ("python -m pytest -q && git push -f", "git push -f", "same as --force"),
    ("git tag v1.2.0", "git tag", "users pin tags"),
    ("git push origin refs/tags/v1.2.0", "git push origin refs/tags/", "publishes a tag"),
    ("sudo twine upload dist/*", "twine upload", "publishes to PyPI"),
])
def test_asks_before_a_listed_command(listed, command, entry, why):
    assert asked(hook(listed, command), entry, why)


def test_asks_in_powershell_too(listed):
    assert asked(hook(listed, "git push --force", tool="PowerShell"), "git push --force", "rewrites shared history")


@pytest.mark.parametrize("command", [
    "git push",
    "git push origin main",
    "git push --force-with-lease",              # not listed: only what the project wrote down counts
    'git commit -m "never git push --force"',   # the words are in a message, not a command
    "git commit -m tag",
    "git log --oneline",
    "echo twine upload",
    "pip install twine",
])
def test_allows_everything_else(listed, command):
    assert allowed(hook(listed, command))


@pytest.mark.parametrize("section", ["## Dangerous commands\n\n- none\n", ""])
def test_an_empty_list_asks_for_nothing(project, section):
    (project / ".jamoa" / "project.md").write_text(f"# demo\n\n{section}", encoding="utf-8")
    assert allowed(hook(project, "git push --force"))


def test_does_nothing_in_a_project_without_jamoa(listed):
    (listed / ".jamoa" / "project.md").unlink()
    assert allowed(hook(listed, "git push --force"))


def test_the_question_goes_into_the_journal(listed):
    hook(listed, "git push origin main --force")
    (line,) = journal(listed)
    assert (line["event"], line["hook"], line["why"]) == ("asked", "danger-commands", "git push --force")
    assert line["what"] == "git push origin main --force"
