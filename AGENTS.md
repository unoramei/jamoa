# AGENTS.md

Instructions for AI coding agents (Claude Code, Codex, Cursor, ...) working on this repo.
Humans: this is also the fastest way to understand the codebase.

## What this project is

`jamoa` ("team" in Uzbek) is a Claude Code plugin. It reads a project, builds a team of agents fitted
to it, holds that team to rules with hooks instead of prompt text, and improves the team after every task.

Other tools generate agents. The point of this one is to **control** them and make them **better over
time**, so hooks and the retro come first in the README, the demo and every design decision.

The plugin ships templates, commands and hooks. The team itself (agents, brief, handoffs) lives in the
user's project, under `.claude/agents/` and `.jamoa/`, so a plugin update never rewrites agents the user
approved.

## Commands

```bash
python -m pytest -q                                              # all tests (must stay green)
pip install pytest git+https://github.com/unoramei/agent-secrets # what they need; without agent-secrets
                                                                 # the secrets-guard tests are skipped
claude plugin validate --strict .claude-plugin/plugin.json       # plugin manifest and components
claude plugin validate --strict .claude-plugin/marketplace.json
```

Tests cover structure only. What a skill makes Claude do is checked by running it on a real project,
from that project's directory (use a scratch copy):

```bash
claude -p "/jamoa:onboard <answers to its questions>" --plugin-dir /path/to/jamoa \
  --permission-mode acceptEdits --allowedTools Read Glob Grep Write Edit Skill
```

`/jamoa:build-team` also runs a script: add `"Bash(python:*)"` to `--allowedTools`.

A hook is checked the same way: ask for the thing it must block (`rm tests/<a committed test>`) and
read the refusal Claude reports. `--plugin-dir` loads `hooks/hooks.json` too.

A workflow needs the agents and a shell: `--allowedTools Read Glob Grep Write Edit Skill Agent Bash`, and
"the plan is approved in advance" in the prompt, because nobody can answer in `-p`. Take the remote off
the scratch copy first (`git remote remove origin`). Afterwards read `.jamoa/runs/<id>/` and
`.jamoa/log/`: the journal shows which agent touched which file.

Name both files. `claude plugin validate .` checks only the marketplace manifest when a folder holds both.
`CLAUDE.md` lives in `.claude/`, not at the root: the validator warns about a `CLAUDE.md` at a plugin's root.

## Map

Only the rows marked "exists" are in the repo today. The rest is the planned layout: create a path when
its task in `docs/ROADMAP.md` is picked up, not before.

| Path | Responsibility | Status |
|---|---|---|
| `.claude-plugin/plugin.json` | Plugin manifest: name, version, description | exists |
| `.claude-plugin/marketplace.json` | Lets users run `/plugin marketplace add unoramei/jamoa` | exists |
| `tests/` | Manifests, skill and template structure, `render.py`, and each hook run the way Claude Code runs it (JSON on stdin, exit code) | exists |
| `skills/onboard/` | `SKILL.md`: reads the project, asks the user, writes `.jamoa/project.md`. `project-template.md`: that file's format; agents and hooks find its sections by heading | exists |
| `skills/build-team/templates/` | Agent templates: `planner`, `implementer`, `tester`, `reviewer`. `build-team` fills the `{{PLACEHOLDERS}}` and writes them to the user's `.claude/agents/` | exists |
| `skills/build-team/` | `SKILL.md`: proposes the team, shows diffs, asks. `render.py`: fills the templates from `.jamoa/project.md` into the user's project, dry run by default, tested in `tests/test_render.py`. `team-template.md`: the team map written to `.jamoa/team.md` | exists |
| `skills/<name>/SKILL.md` | `retro`, `export` (v0.2) | planned |
| `skills/feature/` | `/jamoa:feature`. `SKILL.md`: the order planner, implementer, tester, reviewer. `workflow.md`: the rules both workflows follow (run directory, starting an agent, reading a handoff, plan approval, 3 rounds, final report) | exists |
| `skills/bugfix/` | `/jamoa:bugfix`. `SKILL.md`: the order planner, tester (failing test), implementer, reviewer. Follows `skills/feature/workflow.md` | exists |
| `hooks/hooks.json` | Wires the guard hooks to tool events. Each entry skips projects without `.jamoa/project.md` before it starts Python | exists |
| `scripts/protect_tests.py` | `protect-tests` hook: a committed test file must not be deleted, lose assertions or gain skip markers | exists |
| `scripts/secrets_guard.py` | `secrets-guard` hook: before `git commit`, runs `agent-secrets` and blocks if a file the commit could include holds a secret. Prints path, line and rule, never the value | exists |
| `scripts/hook.sh` | The one launcher `hooks.json` calls: leaves at once in a project without `.jamoa/project.md`, finds Python, runs `<name>.py`. Must keep LF line endings (`.gitattributes`) | exists |
| `scripts/_shell.py` | Splits a shell command line into simple commands for the hooks, without `sudo`, `VAR=value` and git's own options | exists |
| `scripts/danger_commands.py` | `danger-commands` hook: a command on `project.md`'s "Dangerous commands" list runs only after the user says yes | exists |
| `scripts/journal.py` | `journal` hook: one line per call that ran, in the user's `.jamoa/log/<day>.jsonl` | exists |
| `scripts/_hook.py` | Shared by every hook: `load()` reads the call and leaves outside a jamoa project, `record()` writes a journal line and never fails | exists |
| `examples/py-api/` | Sample project for end-to-end runs and the README demo. Its own suite must pass (`tests/test_examples.py`); `pytest.ini` keeps it out of the plugin's own test run | exists |
| `docs/demo.gif` | The README demo: rendered from a recorded `claude -p --output-format stream-json` run, not a screen recording | exists |
| `examples/` | More sample projects: `ts-web`, `messy` | planned |

## Hard rules

1. **Never add a `bin/` directory.** A plugin that contains one cannot be installed on claude.ai. Hook
   scripts live in `scripts/` and are called as `"${CLAUDE_PLUGIN_ROOT}"/scripts/<name>.py`.
2. **Hook scripts use the Python standard library only**, make no network calls and finish in under one
   second on a call they have nothing to say about. They run on every tool call. Only real work may
   take longer: `secrets-guard` needs about a second when a command commits, because it starts the scanner.
3. **A hook that blocks tells the agent what to do next**, not only what is forbidden: exit code 2 plus a
   message such as "fix the code, not the test". `danger-commands` is the one hook that asks instead of
   blocking (`permissionDecision: "ask"`): its message is read by the user in the prompt, and by the
   agent when nobody could answer.
4. **Every hook has at least one "blocks" test and one "allows" test.**
5. **A false positive in a hook is the first thing to fix.** A guard that cries wolf gets switched off.
6. **Do not delete, skip or weaken a failing test to make the suite pass.** Fix the code, or stop and
   explain why the test is wrong. This is the exact problem the plugin exists to solve.
7. **Never overwrite a file in the user's project without showing the diff and asking first.**
8. **The plugin name stays `jamoa`.** `claude plugin validate` rejects names that start with `claude-`.
   Components are namespaced by it: `/jamoa:feature`, `jamoa:reviewer`.
9. **Nothing goes in an `agents/` folder.** Claude Code loads every `.md` under `agents/`, sub-folders
   included, as a live plugin agent (`jamoa:templates:planner`), so a template there would run unfilled.
   The team's agents belong to the user's project, where they can also carry their own `hooks`:
   plugin agents cannot.
10. **The four templates share one handoff block, word for word**, and their `tools` lists are the
   design: the reviewer has no Edit or Write, the planner no Edit or Bash. `tests/test_templates.py`
   holds both.
11. **Keep both manifests in step**: same plugin name and description in `plugin.json` and
   `marketplace.json`. `tests/test_manifest.py` fails otherwise.

## Workflow

- Pick a task from `docs/ROADMAP.md`. One task = one branch = one small PR.
- Write the test first, then the code. Run the full suite and both `validate` commands before finishing.
- In the PR description, list what you did NOT do or were unsure about.
