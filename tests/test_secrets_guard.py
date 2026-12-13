"""secrets-guard: a commit must not carry a secret in an agent file.

Needs agent-secrets (new enough to know `.jamoa/`) in the Python that runs the tests.
"""

import os
import random
import shutil
import string
import sys

import pytest
from conftest import git, journal, run_hook

pytest.importorskip("agent_secrets")

# Built at run time: a real-looking token written out here would trip secret scanners, ours included.
TOKEN = "gh" + "p_" + "".join(random.Random(7).choices(string.ascii_letters + string.digits, k=36))
LEAK = '{"mcpServers": {"gh": {"command": "gh-mcp", "env": {"GITHUB_TOKEN": "%s"}}}}\n' % TOKEN


def hook(project, command, **kwargs):
    return run_hook("secrets_guard", project, "Bash", command=command, **kwargs)


def blocked(result, *words):
    assert result.returncode == 2, result.stderr
    assert "environment variable" in result.stderr  # a block must say what to do instead (AGENTS.md rule 3)
    assert TOKEN not in result.stderr and TOKEN[:12] not in result.stderr  # never repeat the secret
    for word in words:
        assert word in result.stderr
    return True


def allowed(result):
    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    return True


# --- blocks ---

@pytest.mark.parametrize("command", [
    'git commit -m "add mcp"',
    "git add -A && git commit -m x",
    "git -c user.name=x commit -am x",
    "FOO=1 git commit --amend --no-edit",
])
def test_blocks_a_commit_while_an_agent_file_holds_a_secret(project, command):
    (project / ".mcp.json").write_text(LEAK, encoding="utf-8")
    assert blocked(hook(project, command), ".mcp.json:1", "github")


def test_blocks_a_secret_in_jamoas_own_files(project):
    (project / ".jamoa" / "project.md").write_text(f"# demo\n\nDeploy with GITHUB_TOKEN={TOKEN}\n", encoding="utf-8")
    assert blocked(hook(project, "git commit -am brief"), ".jamoa/project.md:3")


def test_blocks_a_staged_secret(project):
    (project / ".mcp.json").write_text(LEAK, encoding="utf-8")
    git(project, "add", ".mcp.json")
    assert blocked(hook(project, "git commit -m x"), ".mcp.json")
    (line,) = journal(project)
    assert (line["event"], line["hook"]) == ("blocked", "secrets-guard")
    assert ".mcp.json:1" in line["why"] and TOKEN[:12] not in str(line)


# --- allows ---

def test_allows_a_clean_commit(project):
    (project / ".mcp.json").write_text(LEAK.replace(TOKEN, "${GITHUB_TOKEN}"), encoding="utf-8")
    assert allowed(hook(project, "git add -A && git commit -m x"))


@pytest.mark.parametrize("command", [
    "git status",
    "git log --grep commit",
    "git add -A",
    'echo "git commit"',
    "python -m pytest -q",
])
def test_only_looks_when_the_command_commits(project, command):
    (project / ".mcp.json").write_text(LEAK, encoding="utf-8")
    assert allowed(hook(project, command))


def test_allows_a_secret_git_will_not_commit(project):
    (project / ".gitignore").write_text(".claude/settings.local.json\n", encoding="utf-8")
    local = project / ".claude" / "settings.local.json"
    local.parent.mkdir()
    local.write_text('{"env": {"GITHUB_TOKEN": "%s"}}\n' % TOKEN, encoding="utf-8")
    assert allowed(hook(project, "git add -A && git commit -m x"))


def test_a_secret_that_is_already_committed_does_not_block_other_work(project):
    (project / ".mcp.json").write_text(LEAK, encoding="utf-8")
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "leak")
    (project / "notes.txt").write_text("more\n", encoding="utf-8")
    assert allowed(hook(project, "git commit -am notes"))


def test_does_nothing_in_a_project_without_jamoa(project):
    (project / ".jamoa" / "project.md").unlink()
    (project / ".mcp.json").write_text(LEAK, encoding="utf-8")
    assert allowed(hook(project, "git commit -am x"))


def test_says_so_when_the_scanner_is_missing(project):
    (project / ".mcp.json").write_text(LEAK, encoding="utf-8")
    # -S: no site-packages, so agent_secrets cannot be imported; PATH holds git and nothing else
    result = hook(project, "git commit -am x", python=(sys.executable, "-S"),
                  env={"PATH": os.path.dirname(shutil.which("git"))})
    assert result.returncode == 1  # reported, not blocked: a missing tool must not stop every commit
    assert "agent-secrets" in result.stderr and "install" in result.stderr
