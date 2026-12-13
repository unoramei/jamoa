"""PreToolUse hook: a committed test file must not end up weaker than it was.

Blocks (exit code 2, message on stderr) a Write, Edit or Bash call that would
- delete a committed test file,
- leave a test file with more skip markers than before, or
- leave it with fewer assertions than before.

"Before" is the weaker of the last commit and the file on disk, so work in progress can shrink back
to the committed test but not below it, and a test that is not committed yet is the agent's own.
Does nothing in a project without .jamoa/project.md. Standard library only, no network.
"""

import glob
import os
import re
import subprocess
import sys

from _hook import load, record
from _shell import simple_commands

TEST_DIRS = {"test", "tests", "__tests__", "spec", "specs"}
TEST_NAME = re.compile(r"^(?:test_.+|.+[._-](?:test|spec)|.+Tests?|conftest)\.[A-Za-z]+$")
# shortcut: counted by pattern, comments and strings included; parse per language when this misfires
ASSERTION = re.compile(r"(?i:\bassert)|\bexpect\s*\(|\.should\b|\bpytest\.raises\b|\bt\.(?:Error|Fatal|Fail)")
SKIP = re.compile(r"@pytest\.mark\.(?:skip|xfail)|\bpytest\.skip\(|@unittest\.skip|\b(?:it|test|describe)\.skip\b"
                  r"|\bx(?:it|test|describe)\s*\(|@Disabled\b|@Ignore\b|\bt\.Skip|#\[ignore\]")
ADVICE = ("A failing test is a finding, not an obstacle: fix the code, not the test. If the test itself is "
          "wrong or out of date, do not weaken it: stop and tell the user why, and let them decide.")


class Block(Exception):
    """The call would weaken a test. The message says how."""


def block(what):
    raise Block(what)


def git(directory, *args):
    try:
        done = subprocess.run(["git", "-C", directory, *args], capture_output=True, timeout=5)
        return done.returncode == 0, done.stdout.decode("utf-8", "replace")
    except (OSError, subprocess.TimeoutExpired):
        return False, ""


def in_repo(directory):
    return git(directory, "rev-parse", "--is-inside-work-tree")[0]


def read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            return handle.read()
    except OSError:
        return None


def committed(path):
    """The file's text in the last commit. None: in a repo but never committed. No repo: the text on disk."""
    directory, name = os.path.split(path)
    ok, text = git(directory, "show", f"HEAD:./{name}")
    if ok:
        return text
    return None if in_repo(directory) else read(path)


def test_path(path, root):
    """The path relative to the project if it is a test file inside it, else None."""
    try:
        rel = os.path.relpath(os.path.realpath(path), root).replace(os.sep, "/")
    except ValueError:  # another drive on Windows
        return None
    if rel.startswith("../"):
        return None
    *parents, name = rel.split("/")
    return rel if TEST_DIRS.intersection(parents) or TEST_NAME.match(name) else None


def check_edit(tool, args, path, root):
    rel = test_path(path, root)
    head = committed(path) if rel else None
    if head is None:
        return
    disk = read(path) or ""
    if tool == "Write":
        new = args.get("content") or ""
    else:
        old = args.get("old_string") or ""
        if not old or old not in disk:
            return  # the edit will fail on its own
        new = disk.replace(old, args.get("new_string") or "", -1 if args.get("replace_all") else 1)
    markers = SKIP.findall(new)
    if len(markers) > max(len(SKIP.findall(head)), len(SKIP.findall(disk))):
        added = next((m for m in markers if new.count(m) > max(head.count(m), disk.count(m))), markers[0])
        block(f"this would add a skip marker ({added}) to {rel}.")
    before, after = min(len(ASSERTION.findall(head)), len(ASSERTION.findall(disk))), len(ASSERTION.findall(new))
    if after < before:
        block(f"this would leave {rel} with {after} assertions, down from {before}.")


def check_delete(target, root):
    if os.path.isfile(target):
        rel = test_path(target, root)
        if rel and committed(target) is not None:
            block(f"this would delete the committed test file {rel}.")
    elif os.path.isdir(target):
        ok, names = git(target, "ls-tree", "-r", "--name-only", "HEAD", ".")
        if ok:
            lost = any(test_path(os.path.join(target, name), root) for name in names.splitlines())
        else:  # no repo: do not walk the tree (think node_modules), go by the directory's own name
            lost = not in_repo(target) and test_path(os.path.join(target, "x"), root)
        if lost:
            block(f"this would delete the tests in {os.path.relpath(target, root).replace(os.sep, '/')}/.")


def deleted_paths(command):
    """Arguments of rm, unlink, rmdir and git rm.

    shortcut: literal and glob paths relative to the session's directory only. Not "cd x && rm y",
    find -delete, git clean or a script that deletes: checking the whole tree after the command is the upgrade.
    """
    for words in simple_commands(command):
        if words[:2] == ["git", "rm"] or words[0] in ("rm", "unlink", "rmdir"):
            yield from (word for word in words[1:] if not word.startswith("-"))


def main():
    call, root = load()
    cwd = call.get("cwd") or root
    tool, args = call.get("tool_name"), call.get("tool_input") or {}
    try:
        if tool in ("Write", "Edit") and args.get("file_path"):
            check_edit(tool, args, os.path.join(cwd, args["file_path"]), root)
        elif tool == "Bash":
            for word in deleted_paths(args.get("command") or ""):
                for target in glob.glob(os.path.join(cwd, word), recursive=True):
                    check_delete(target, root)
    except Block as blocked:
        record(call, root, "blocked", hook="protect-tests", why=str(blocked))
        print(f"jamoa protect-tests: {blocked} {ADVICE}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
