"""PreToolUse hook: a commit must not carry a secret in an agent file.

Before a shell call that runs `git commit`, runs agent-secrets over the project and blocks (exit code 2)
if it finds a secret in a file this commit could include: staged, modified, or new and not ignored.
A secret that is already committed does not block: the next commit cannot make that worse.
Does nothing in a project without .jamoa/project.md. The scanner itself is a separate tool: without
it this hook says so (exit code 1, the commit goes on) instead of guessing.
"""

import importlib.util
import json
import os
import shutil
import subprocess
import sys

from _hook import SHELLS, load, record
from _shell import simple_commands

INSTALL = "pipx install git+https://github.com/unoramei/agent-secrets"


def run(*command, cwd):
    try:
        # PYTHONUTF8: on Windows the scanner would otherwise write its JSON in the console's code page
        return subprocess.run(command, cwd=cwd, capture_output=True, timeout=30,
                              env={**os.environ, "PYTHONUTF8": "1"})
    except (OSError, subprocess.TimeoutExpired):
        return None


def scanner():
    found = shutil.which("agent-secrets")
    if found:
        return [found]
    if importlib.util.find_spec("agent_secrets"):
        return [sys.executable, "-m", "agent_secrets"]
    return None


def main():
    call, root = load()
    command = (call.get("tool_input") or {}).get("command") or ""
    if call.get("tool_name") not in SHELLS or not any(w[:2] == ["git", "commit"] for w in simple_commands(command)):
        return

    scan = scanner()
    if not scan:
        sys.exit(f"jamoa secrets-guard is off: agent-secrets is not installed. To install it: {INSTALL}")
    done = run(*scan, "scan", ".", "--format", "json", "--no-git", cwd=root)
    try:
        findings = json.loads(done.stdout)["findings"]
    except (AttributeError, ValueError, KeyError):
        sys.exit("jamoa secrets-guard is off: agent-secrets did not answer. Run `agent-secrets scan .` to see why.")
    if not findings:
        return

    # What this commit could take in. Asked of git, because `git add -A && git commit` stages in the same call.
    changed = set()
    for listing in (("ls-files", "-z", "--modified", "--others", "--exclude-standard"),
                    ("diff", "--cached", "--name-only", "-z", "--relative")):
        done = run("git", *listing, cwd=root)
        if done is None or done.returncode:
            changed = None  # no git, no repo: every finding counts
            break
        changed.update(done.stdout.decode("utf-8", "replace").split("\0"))
    leaks = [f for f in findings if changed is None or os.path.normpath(f["path"]).replace(os.sep, "/") in changed]
    if not leaks:
        return

    lines = "\n".join(f"  {f['path']}:{f['line']} {f['rule']}" for f in leaks)  # never the value, not even redacted
    record(call, root, "blocked", hook="secrets-guard", why=" ".join(lines.split()))
    print(f"jamoa secrets-guard: this commit could include {len(leaks)} secret(s) in agent files:\n{lines}\n"
          "Take each secret out of the file and read it from an environment variable instead, then commit again. "
          "Do not repeat the value anywhere. A key that was written to a file should also be rotated: tell the "
          "user which one. If a finding is not a secret, stop and tell the user: they can accept it with "
          "`agent-secrets baseline`.", file=sys.stderr)
    sys.exit(2)


if __name__ == "__main__":
    main()
