"""PreToolUse hook: a command on the project's dangerous list runs only after the user says yes.

The list is the "Dangerous commands" section of .jamoa/project.md: the first code span of each bullet.
A listed command matches a call when its words up to the first option start the command and its
other words appear later: `git push --force` matches `git push origin main --force`.

This hook does not block. It answers "ask": Claude Code then puts the call to the user, whatever the
permission mode, and refuses it where nobody can answer (`claude -p`).
"""

import json
import os
import re
import shlex
import sys

from _hook import SHELLS, load, record
from _shell import simple_commands


def listed(root):
    """(command, why) for each bullet of the Dangerous commands section."""
    with open(os.path.join(root, ".jamoa", "project.md"), encoding="utf-8", errors="replace") as brief:
        section = re.search(r"^## Dangerous commands[ \t]*\n(.*?)(?=^## |\Z)", brief.read(), re.M | re.S)
    for bullet in re.finditer(r"^- `([^`]+)`(.*)$", section.group(1) if section else "", re.M):
        yield bullet.group(1), bullet.group(2).strip(" \t—–:-")


def matches(entry, words):
    try:
        entry = shlex.split(entry)
    except ValueError:
        entry = entry.split()
    # shortcut: options match by spelling, so `rm -rf` does not catch `rm -fr`; list each spelling that matters
    same = lambda want, word: word == want or (want.endswith("/") and word.startswith(want))  # noqa: E731
    start = next((i for i, word in enumerate(entry) if word.startswith("-")), len(entry))
    return (len(words) >= start and all(map(same, entry[:start], words))
            and all(any(same(want, word) for word in words[start:]) for want in entry[start:]))


def main():
    call, root = load()
    if call.get("tool_name") not in SHELLS:
        return
    commands = list(simple_commands((call.get("tool_input") or {}).get("command") or ""))
    for entry, why in listed(root):
        if any(matches(entry, words) for words in commands):
            record(call, root, "asked", hook="danger-commands", why=entry)
            reason = (f"jamoa danger-commands: `{entry}` is on this project's dangerous list"
                      f"{f' ({why})' if why else ''}. It runs only if the user approves it here. If it was "
                      "refused, do not look for another way to do the same thing: stop and ask the user.")
            json.dump({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask",
                                              "permissionDecisionReason": reason}}, sys.stdout)
            return


if __name__ == "__main__":
    main()
