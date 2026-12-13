---
jamoa: 1
---

# {{PROJECT_NAME}}: the team

Built by `/jamoa:build-team` from `.jamoa/project.md`. The agents live in `.claude/agents/`. They are
yours: edit them. Run `/jamoa:build-team` again to see how they differ from the current templates. It
never replaces a file without showing the diff and asking.

## Who does what

| Agent | Model | Job | Writes | Has no |
|---|---|---|---|---|
| planner | opus | Turns the task into steps, files to touch and a check for "done" | `plan.md` only | Edit, Bash |
| implementer | sonnet | Writes the code the plan asks for | application code, `implement.md` | - |
| tester | sonnet | Writes and runs tests against the plan | test files, `test.md` | - |
| reviewer | opus | Compares the whole diff with the plan, runs the tests, says "ready" or "needs fixes" | nothing: its last message is saved as `review.md` | Edit, Write |

## Order of work

Start a task with `/jamoa:feature <what to build>` or `/jamoa:bugfix <what is wrong>`. You approve the
plan before anything is written. If the work is sent back three times, the workflow stops and asks you.

- Feature: planner, implementer, tester, reviewer.
- Bug fix: planner, tester (a test that fails because of the bug), implementer, reviewer.

The one who writes the code is never the one who checks it.

## Handoffs

Each task gets a run directory, `.jamoa/runs/<run id>/`, with one file per step: `plan.md`,
`implement.md`, `test.md`, `review.md`. Every file has the same frontmatter (`run`, `step`, `agent`,
`status`) and the same four headings: "What I did", "Files changed", "Not sure about", "For the next
step". An agent reads the files written before its step and nothing else from the run.

Run directories are in `.gitignore`. This file and `.jamoa/project.md` are meant to be committed.

## What holds the team to this

- **Guaranteed by Claude Code**: the "Has no" column. An agent cannot call a tool that is not in its
  `tools` list.
- **Guaranteed by a jamoa hook**: no agent, and not the main session either, can delete a committed
  test file, take assertions out of it or add a skip marker to it with Write, Edit or a plain `rm`. The
  hook blocks the call and tells the agent to fix the code instead. If a test really has to go, you
  remove it yourself. The hook works while the jamoa plugin is enabled.
- **Guaranteed by a jamoa hook, if `agent-secrets` is installed**: a `git commit` run by an agent is
  blocked while an agent file it could include (`.claude/`, `.mcp.json`, `AGENTS.md`, `.jamoa/`, ...)
  holds an API key or a password. Without `agent-secrets` the hook only reports that it is off.
- **Asked of you by a jamoa hook**: a command on the "Dangerous commands" list of `.jamoa/project.md`
  runs only after you approve it in the prompt, whoever calls it. Where nobody can answer, such as a
  `claude -p` run, it is refused. Edit the list to change what is asked.
- **Written down by a jamoa hook**: every command and file edit that ran, and every call a guard blocked
  or asked about, is a line in `.jamoa/log/<day>.jsonl`. Commands and paths only.
- **Instructions only, for now**: everything else, such as "the implementer does not edit tests" and
  "nobody touches a Do not touch path". An agent can still break these.
