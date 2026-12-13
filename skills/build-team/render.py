"""Fill the agent templates from .jamoa/project.md and put the team into the project.

Dry run by default. With --write it creates what is missing and leaves every file that differs from
what it would write, unless that file is named in --overwrite.

Exit code: 0 the team is in place (or would be), 1 some files differ and were left alone,
2 .jamoa/project.md is missing or cannot be used.
"""

import argparse
import difflib
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROLES = ("planner", "implementer", "tester", "reviewer")
IGNORED = (".jamoa/runs/", ".jamoa/log/")  # one run's handoffs and the journal are not for git


class ProjectError(Exception):
    pass


def read_project(root):
    path = root / ".jamoa" / "project.md"
    if not path.is_file():
        raise ProjectError(f"{path} not found")
    body = re.sub(r"\A---\n.*?\n---\n", "", path.read_text(encoding="utf-8"), flags=re.S)
    title = re.search(r"^# +(.+?)\s*$", body, re.M)
    if not title:
        raise ProjectError("no '# <project name>' heading in .jamoa/project.md")
    # shortcut: a "## " line inside a code fence would start a section, parse fences when a project.md hits it
    parts = re.split(r"^## +(.+?)\s*$", body, flags=re.M)
    sections = dict(zip(parts[1::2], parts[2::2]))
    brief = sections.get("Brief", "").strip()
    if not brief:
        raise ProjectError("the Brief section of .jamoa/project.md is empty")
    # greedy on purpose: the command itself may contain "|" and "`"
    test = re.search(r"^\|\s*test\s*\|\s*`(.+)`\s*\|\s*$", sections.get("Commands", ""), re.M)
    if not test:
        raise ProjectError("no '| test | `<command>` |' row under Commands in .jamoa/project.md")
    # shortcut: test folders are guessed from the path's name, pass --test-paths when the guess is wrong
    paths = [m.group(1) for m in re.finditer(r"^- `([^`]+)`", sections.get("Layout", ""), re.M)
             if re.search(r"(?<![a-z])(tests?|specs?)(?![a-z])", m.group(1), re.I)]
    return {
        # the name lands in YAML frontmatter, where ": " would start a mapping
        "PROJECT_NAME": title.group(1).replace(": ", " - "),
        "BRIEF": brief,
        "TEST_COMMAND": test.group(1),
        "TEST_PATHS": ", ".join(f"`{p}`" for p in paths) or "not listed in `.jamoa/project.md`, find them first",
    }


def fill(template, values):
    return re.sub(r"\{\{(\w+)\}\}", lambda m: values[m.group(1)], template.read_text(encoding="utf-8"))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--project", default=".", type=Path, help="project root (default: current directory)")
    parser.add_argument("--write", action="store_true", help="write the files (default: only show what would change)")
    parser.add_argument("--overwrite", default="", metavar="NAMES",
                        help="comma-separated files to replace even though they differ: role names, or 'team'")
    parser.add_argument("--test-paths", metavar="TEXT", help="where tests live, instead of the guess from Layout")
    args = parser.parse_args(argv)
    overwrite = {name.strip() for name in args.overwrite.split(",") if name.strip()}
    if overwrite - {*ROLES, "team"}:
        parser.error(f"--overwrite takes {', '.join(ROLES)} or team")

    try:
        values = read_project(args.project)
    except ProjectError as error:
        print(f"render: {error}. Run /jamoa:onboard first, then try again.", file=sys.stderr)
        return 2
    if args.test_paths:
        values["TEST_PATHS"] = args.test_paths

    targets = [(role, f".claude/agents/{role}.md", fill(HERE / "templates" / f"{role}.md", values)) for role in ROLES]
    targets.append(("team", ".jamoa/team.md", fill(HERE / "team-template.md", values)))

    left = 0
    for name, rel, new in targets:
        path = args.project / rel
        old = path.read_text(encoding="utf-8") if path.exists() else None  # text mode: CRLF checkouts compare equal
        if old == new:
            print(f"same     {rel}")
            continue
        replace = old is None or name in overwrite
        if args.write and replace:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(new, encoding="utf-8", newline="\n")
            print(f"{'wrote' if old is None else 'replaced':<8} {rel}")
            continue
        left += not replace
        print(f"{'new' if old is None else 'kept' if args.write else 'differs':<8} {rel}")
        if old is not None and not args.write:
            sys.stdout.writelines(difflib.unified_diff(  # "-" lines are the user's, "+" lines are the template's
                old.splitlines(True), new.splitlines(True), f"{rel} (yours)", f"{rel} (template)"))

    gitignore = args.project / ".gitignore"
    have = gitignore.read_text(encoding="utf-8") if gitignore.exists() else ""
    missing = [line for line in IGNORED if line not in have.splitlines()]
    if missing:
        print(f"{'added' if args.write else 'to add':<8} .gitignore: {', '.join(missing)}")
        if args.write:
            if have and not have.endswith("\n"):
                have += "\n"
            gitignore.write_text(have + "".join(line + "\n" for line in missing), encoding="utf-8", newline="\n")
    return 1 if left else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # a Windows console is not UTF-8 by default
    sys.exit(main())
