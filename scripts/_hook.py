"""What every jamoa hook does first and last: read the call, find the project, write the journal.

Standard library only.
"""

import json
import os
import sys
from datetime import datetime, timezone

SHELLS = ("Bash", "PowerShell")


def load():
    """The hook's input and the project root. Leaves quietly in a project without .jamoa/project.md."""
    call = json.load(sys.stdin)
    root = os.path.realpath(os.environ.get("CLAUDE_PROJECT_DIR") or call.get("cwd") or ".")
    if not os.path.isfile(os.path.join(root, ".jamoa", "project.md")):
        sys.exit(0)
    return call, root


def record(call, root, event, **more):
    """Append one line about this tool call to .jamoa/log/<day>.jsonl.

    Holds the command or the file's path, never file content or tool output.
    Never fails: a journal that cannot be written must not stop the work or switch off a guard.
    """
    try:
        args = call.get("tool_input") or {}
        what = args.get("command") or args.get("file_path") or ""
        if "file_path" in args:
            what = os.path.relpath(os.path.join(call.get("cwd") or root, what), root).replace(os.sep, "/")
        now = datetime.now(timezone.utc)
        line = {"ts": now.isoformat(timespec="seconds"), "session": call.get("session_id"),
                "agent": call.get("agent_type") or "main", "event": event, "tool": call.get("tool_name"),
                "what": what[:500], **more}
        directory = os.path.join(root, ".jamoa", "log")
        os.makedirs(directory, exist_ok=True)
        with open(os.path.join(directory, f"{now:%Y-%m-%d}.jsonl"), "a", encoding="utf-8") as log:
            log.write(json.dumps(line, ensure_ascii=False) + "\n")
    except (OSError, AttributeError, ValueError):
        pass
