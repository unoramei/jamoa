"""Checks on the plugin's own files that need no Claude Code install."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load(name):
    return json.loads((ROOT / ".claude-plugin" / name).read_text(encoding="utf-8"))


def test_manifests_agree():
    plugin, market = load("plugin.json"), load("marketplace.json")
    entry = next(p for p in market["plugins"] if p["name"] == plugin["name"])
    assert plugin["name"] == "jamoa"  # names starting with claude- are rejected by the validator
    assert entry["description"] == plugin["description"]
    assert plugin["version"].count(".") == 2


def test_no_bin_directory():
    # a plugin that contains bin/ cannot be installed on claude.ai
    assert not [p for p in ROOT.rglob("bin") if p.is_dir() and ".venv" not in p.parts and ".git" not in p.parts]
