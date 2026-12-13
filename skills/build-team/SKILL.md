---
name: build-team
description: Build an agent team fitted to this project from .jamoa/project.md. Proposes the roles, gets the user's OK, then writes the agents to .claude/agents/ and a team map to .jamoa/team.md, without overwriting anything the user edited. Use for /jamoa:build-team, "build the team", "create agents for this project", "jamoa tuz", "agentlarni yarat", and again after project.md or the plugin's templates change.
---

# Build the team

You turn `.jamoa/project.md` into a team: four agents in `.claude/agents/` and a map of the team in
`.jamoa/team.md`. The agents belong to the user from the moment they exist, so you propose first, and
you never replace a file they changed without showing the diff and getting a yes for that file.

Talk to the user in their language. Do the steps in order.

## 1. Check the brief

Read `.jamoa/project.md`. If it is missing, stop and tell the user to run `/jamoa:onboard` first: a
team built on guesses is worse than no team.

If its "Unknowns" section lists the test command, or the "Commands" table has no `test` row, stop the
same way. Every agent is told to run that command.

## 2. Propose the team

Show the user the team before anything is written:

- The four core roles: **planner** (plans, writes only `plan.md`), **implementer** (writes the code),
  **tester** (writes and runs tests), **reviewer** (checks the whole diff, changes nothing). They always
  come together, because the one who writes is never the one who checks.
- The test command and test folders the agents will be given, as found in `project.md`.
- A specialist, only when `project.md` shows a risk the core four would handle badly, such as
  migrations applied in production or a public API with outside users. Say which lines of `project.md`
  made you propose it. Most projects need none. Never more than two.

Ask for the user's OK. If they already gave it in the message that started you, do not ask again.

## 3. Dry run

`render.py` in this skill's directory fills the templates. It needs Python 3.9 or newer and nothing
else. Run it from the project root with the Python the machine has (`python3`, `python` or `py -3`):

```bash
python "<this skill's directory>/render.py" --project .
```

Without `--write` it changes nothing. It prints one line per file:

- `new`: the file does not exist and will be created.
- `same`: the file is already what the templates give. Nothing to do.
- `differs`: the file exists and is not what the templates give, followed by a diff. Lines starting
  with `-` are the user's file, lines starting with `+` are the template's.

If it exits with code 2, `project.md` is missing something. Show the user its message and stop.

If the guessed test folders are wrong, pass the right ones: `--test-paths "`tests/`, `e2e/`"`.

For each `differs` file, show the user the diff and ask: keep theirs, or replace it with the
template's? A file differs because the user edited it, because `project.md` changed, or because the
plugin's templates changed. Say which it looks like. Do not decide for them.

## 4. Write

```bash
python "<this skill's directory>/render.py" --project . --write --overwrite reviewer,team
```

Name in `--overwrite` only the files the user said to replace (role names, or `team` for
`.jamoa/team.md`). Leave the flag out when there are none. Files that differ and are not named are
kept, and the exit code is then 1: that is the expected result, not an error.

The script also adds `.jamoa/runs/` and `.jamoa/log/` to `.gitignore`.

**A specialist the user approved** you write by hand, after the script ran: copy the template closest
to its job from `templates/` to `.claude/agents/<name>.md`, fill the placeholders the way the script
did, and change only the role line, "Limits" and "How you work". Keep the five section headings and
the "Handoff format" section word for word. Its `tools` must not be wider than the implementer's. Add
its row to `.jamoa/team.md`.

**No Python on the machine?** Fill the four templates and `team-template.md` by hand: replace
`{{PROJECT_NAME}}`, `{{BRIEF}}`, `{{TEST_COMMAND}}` and `{{TEST_PATHS}}`, change nothing else, and
apply the same rule to files that already exist.

**No file access** (a chat without the repo)? Give the user the filled files to save at
`.claude/agents/<role>.md` and `.jamoa/team.md`.

## 5. Report

Tell the user in a few lines:

- What was written, what was kept, and where the team map is.
- What is guaranteed and what is not. The `tools` lists are enforced by Claude Code: the planner cannot
  run a command, the reviewer cannot edit a file. The plugin's `protect-tests` hook blocks deleting a
  committed test, removing its assertions or adding a skip marker, for every agent and for the main
  session. Its `secrets-guard` hook blocks a `git commit` while an agent file holds a secret, but only
  if `agent-secrets` is installed: say so, and give the install command from the plugin's README if it
  is not. Its `danger-commands` hook asks the user before any command on the "Dangerous commands" list
  of `project.md` runs. Everything else in an agent's "Limits" is an instruction the agent can still
  break. What ran and what was stopped is kept in `.jamoa/log/`.
- That the agents and `.jamoa/team.md` are meant to be committed, and that a new session may be needed
  before Claude Code lists the new agents.
- The next step: `/jamoa:feature <what to build>` or `/jamoa:bugfix <what is wrong>`.
