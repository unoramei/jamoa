"""Shared by the hook tests: a small jamoa project in git, and a hook run the way Claude Code runs it."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"

TEST_PY = """\
import pytest

def test_total():
    assert total([1, 2]) == 3
    assert total([]) == 0

def test_negative():
    with pytest.raises(ValueError):
        total([-1])
"""
TEST_JS = """\
it("adds", () => {
  expect(add(1, 2)).toBe(3);
});
"""


def git(cwd, *args):
    subprocess.run(["git", "-C", str(cwd), "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
                   check=True, capture_output=True)


@pytest.fixture
def project(tmp_path):
    """A jamoa project with one commit: app code, a Python test and a JavaScript test."""
    for rel, text in {
        ".jamoa/project.md": "# demo\n",
        "src/app.py": "def total(xs):\n    assert all(x >= 0 for x in xs)\n    return sum(xs)\n",
        "tests/test_app.py": TEST_PY,
        "web/add.test.js": TEST_JS,
        "notes.txt": "scratch\n",
    }.items():
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
    git(tmp_path, "init", "-q")
    git(tmp_path, "add", "-A")
    git(tmp_path, "commit", "-q", "-m", "init")
    return tmp_path


def run_hook(name, project, tool, python=(sys.executable,), env=None, call=None, **tool_input):
    """Run scripts/<name>.py with a tool call on stdin, PreToolUse unless `call` says otherwise.

    Exit code 2 means the call is blocked.
    """
    if "file_path" in tool_input:
        tool_input["file_path"] = str(project / tool_input["file_path"])  # Claude Code sends absolute paths
    payload = {"hook_event_name": "PreToolUse", "session_id": "s1", "cwd": str(project), "tool_name": tool,
               "tool_input": tool_input, **(call or {})}
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(project), **(env or {})}
    return subprocess.run([*python, str(SCRIPTS / f"{name}.py")], input=json.dumps(payload), text=True,
                          capture_output=True, env=env, encoding="utf-8")


def journal(project):
    """Every line the hooks wrote to .jamoa/log/, oldest first."""
    files = sorted((project / ".jamoa" / "log").glob("*.jsonl"))
    return [json.loads(line) for file in files for line in file.read_text(encoding="utf-8").splitlines()]
