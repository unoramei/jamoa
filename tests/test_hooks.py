"""hooks/hooks.json: every hook goes through one launcher and points at a script that exists."""

import json
import os
import re
import shutil
import subprocess

import pytest
from test_skills import ROOT

CONFIG = json.loads((ROOT / "hooks" / "hooks.json").read_text(encoding="utf-8"))
ENTRIES = [(event, entry) for event, entries in CONFIG["hooks"].items() for entry in entries]
SHELLS = {"Bash", "PowerShell"}
WIRING = {  # script: (event, tools)
    "protect_tests": ("PreToolUse", {"Write", "Edit", "Bash"}),
    "secrets_guard": ("PreToolUse", SHELLS),
    "danger_commands": ("PreToolUse", SHELLS),
    "journal": ("PostToolUse", SHELLS | {"Write", "Edit"}),
}


def test_every_hook_is_wired_once():
    names = []
    for event, entry in ENTRIES:
        (handler,) = entry["hooks"]
        # the plugin path is quoted: it may hold spaces
        name = re.fullmatch(r'sh "\$\{CLAUDE_PLUGIN_ROOT\}"/scripts/hook\.sh (\w+)', handler["command"]).group(1)
        assert (ROOT / "scripts" / f"{name}.py").is_file()
        assert (event, set(entry["matcher"].split("|"))) == WIRING[name]
        assert "async" not in handler  # a guard must answer first; the journal would lose lines in `claude -p`
        names.append(name)
    assert sorted(names) == sorted(WIRING)


@pytest.mark.skipif(not shutil.which("sh"), reason="needs a POSIX shell")
def test_launcher_starts_nothing_in_a_project_without_jamoa(tmp_path):
    launcher = (ROOT / "scripts" / "hook.sh").as_posix()
    assert b"\r" not in (ROOT / "scripts" / "hook.sh").read_bytes()  # CRLF breaks sh

    def run(name):
        return subprocess.run(["sh", launcher, name], input="not json", text=True, capture_output=True,
                              env={**os.environ, "CLAUDE_PROJECT_DIR": tmp_path.as_posix()})

    assert run("no_such_hook").returncode == 0  # left before Python was looked for
    (tmp_path / ".jamoa").mkdir()
    (tmp_path / ".jamoa" / "project.md").write_text("# demo\n", encoding="utf-8")
    assert run("protect_tests").returncode not in (0, 2)  # the script ran, and choked on the bad input
