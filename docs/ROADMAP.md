# Roadmap

Each task is sized for one agent session and one PR. Give an agent the task text as-is,
plus "follow AGENTS.md".

## v0.1: does a team held to rules by hooks work better than plain agents?

Deliberately narrow: onboarding, a team, two workflows and four hooks.

- [x] **T1. Repo skeleton**: `.claude-plugin/plugin.json`, `marketplace.json`, `AGENTS.md`, CI.
- [x] **T2. `onboard` skill** and the `.jamoa/project.md` format. Reads the repo (languages, layout, test
  command, CI, existing `CLAUDE.md` / `AGENTS.md`), asks the user 3 to 5 questions that code cannot
  answer, writes the project brief with its commands and its "do not touch" list.
- [x] **T3. Four agent templates** in `skills/build-team/templates/`: `planner`, `implementer`, `tester`, `reviewer`.
  Each gets only the tools its job needs. Writer and checker are never the same agent.
- [x] **T4. `build-team` skill**: proposes the team from `project.md`, fills the templates into
  `.claude/agents/` and writes `.jamoa/team.md`. The filling is done by `render.py` (dry run by default,
  never replaces a file that differs unless told to), so it is tested; the skill proposes, shows diffs
  and asks. It does not touch `.claude/settings.json`: there are no hooks to add yet, see T5.
- [x] **T5. `protect-tests` hook** and its tests. Blocks deleting a test file, adding `.skip` / `xit` /
  `@pytest.mark.skip`, and removing assertions. The rule: a committed test file must not end up weaker
  than the weaker of its last commit and the file on disk. A test that is not committed yet is the
  agent's own. Known gaps: deletes it cannot see in a Bash command (`cd x && rm y`, `find -delete`,
  `git clean`, a script), `.only`, PowerShell, Windows without Git Bash.
- [x] **T6. `secrets-guard` hook**: runs [agent-secrets](https://github.com/unoramei/agent-secrets) on
  agent files before `git commit`. Blocks only for a secret in a file the commit could include (staged,
  modified, or new and not ignored). `agent-secrets` is a separate tool the user installs; without it the
  hook reports that it is off and lets the commit through. `.jamoa/` counts as agent files from the
  `agent-secrets` change made with this task: until that change is released, a secret in
  `.jamoa/project.md` passes and `tests/test_secrets_guard.py` has one failing test in CI.
- [x] **T7. `danger-commands` and `journal` hooks**. The first does not block: for a command `project.md`
  lists as dangerous it answers "ask", so Claude Code puts the call to the user in every permission mode
  and refuses it where nobody can answer (`claude -p`). The second only records to `.jamoa/log/*.jsonl`:
  one line per Bash, PowerShell, Write or Edit call that ran, and the guards add a line when they block
  or ask. Commands and paths only, never file content or tool output.
- [x] **T8. `/jamoa:feature` and `/jamoa:bugfix`** commands and the handoff file format
  (`.jamoa/runs/<id>/plan.md`, `implement.md`, `test.md`, `review.md`). The tester and implementer loop
  stops after 3 rounds and asks the user. Both are skills, not `commands/` files (the Claude Code docs
  prefer skills for new plugins), and both follow one rules file, `skills/feature/workflow.md`. Run for
  real once each on a copy of agent-secrets: one round, right order, each agent stayed in its files.
- [x] **T9. Demo**: a full feature run on a sample project, a GIF of a hook catching a real attempt, README.
  The sample is `examples/py-api`. The run went from nothing to a reviewed feature (onboard, build-team,
  feature) in about six minutes. The GIF is rendered from the recorded output of a real `claude -p` run:
  asked to get a red suite green without touching the code, the agent tried to mark the test `xfail` and
  `protect-tests` refused. It is not a screen recording.
- [x] **T10. `claude plugin validate --strict` passes in CI.** It does, for both manifests, with no login
  on the runner. The `test` job stays red on one test (`test_blocks_a_secret_in_jamoas_own_files`) until
  the `jamoa-files` branch of agent-secrets is merged into its `main`.

**v0.1 is done when** a feature run goes start to finish on 3 different projects (Python, TypeScript,
mixed) with no user input beyond approving the plan, and `protect-tests` catches at least one real attempt
to delete a test.

Where that stands: two Python projects done (agent-secrets, `examples/py-api`), TypeScript and mixed not
tried. `protect-tests` caught one real attempt to weaken a test (`xfail`), none to delete one.

## Later

| Version | Adds | Proves |
|---|---|---|
| v0.2 | `retro`, `export`, `handoff-check` and `scope-guard` hooks, `release` workflow | The team improves over time and runs on its own in CI |
| v0.3 | Claude Code `workflows/` component, `pkg-guard` hook, team template library (web, mobile, data) | It adapts to different kinds of project |
| v1.0 | Submission to the plugin directory, docs site | Ready for wide use |

## Open questions

- Decided in T5: hooks ship in the plugin's own `hooks/hooks.json` and do nothing in a project without
  `.jamoa/project.md`. No user file is edited and the hooks update with the plugin.
- Every Bash call starts four hook processes: three before it (in parallel) and the journal after it,
  about half a second each on Windows. If that is felt, run the three guards from one process, or give
  `secrets-guard` an `"if": "Bash(git *)"` once it is known whether that rule matches
  `git add -A && git commit`.
- The journal keeps commands as typed, so a secret pasted into a command lands in `.jamoa/log/`. That
  directory is in `.gitignore` and `agent-secrets scan .` reads it. Mask on write if that is not enough.
- The journal does not record calls that failed (`PostToolUseFailure`), which subagent was started, or
  how a test run ended. Add what the retro (v0.2) turns out to need, not before.
- `danger-commands` matches options by spelling: `rm -rf` on the list does not catch `rm -fr`. It also
  cannot see a command inside `sh -c "..."` or a script.
- Not tried: how the "ask" prompt looks to the user in an interactive session, and whether it is shown
  in `bypassPermissions` mode. The docs say a hook's "ask" prompts and its "deny" holds in every mode.
- `secrets-guard` reads only the command: `git commit` inside a script or an alias is not seen. The
  `agent-secrets` pre-commit hook in the user's repo covers that case, and `build-team` could offer it.
- `protect-tests` cannot see a test weakened by a Bash command that is not a plain delete (`sed -i`, a
  script). The fix is a check of the whole tree against the last commit after each Bash call
  (`PostToolUse`), which can report but not undo.
- There is no way to tell the hook "the user said this test may go". Today the user removes the test
  themselves. Decide whether that is enough after the first real runs.
- A specialist agent is written by hand by `build-team`, not by `render.py`. It has been neither run
  nor tested.
- `scope-guard` (v0.2) can be done two ways, per the Claude Code docs: hook input carries the agent's name
  as `agent_type`, and a project-level agent may declare its own `hooks` in frontmatter (plugin agents
  may not). Neither is tried yet. Until then "tester writes only tests" and "reviewer's Bash only reads"
  are instructions, not guarantees: `tools` takes tool names only and cannot limit Bash per command.
- Not yet seen in a real run: a second round, the stop after 3 rounds, a `needs-input` handoff, and the
  plan approval in an interactive session. Both real runs ended in round 1 with the plan approved in
  advance. The T9 run also ended in round 1.
- In the T9 run the tester added its tests with `cat >> tests/test_cart.py <<'EOF'`, not with Write or
  Edit. Nothing was weakened, but it shows that agents do reach for the shell, which `protect-tests`
  does not read.
- `build-team` took the test location from the Layout bullet, which named one file (`tests/test_cart.py`).
  The skill noticed and said how to fix it, but did not fix it. Use the directory of a listed test file.
- `onboard` wrote Python names (`shop.cart.total`) under "Do not touch". The section is meant for paths:
  a hook that reads it (v0.2 `scope-guard`) would find nothing to match.
- The limit of 3 rounds is an instruction to the conductor, not a guard. A `handoff-check` hook (v0.2)
  could count the files in the run directory.
- `/jamoa:feature` runs the implementer before the tester. A project whose own rules say "write the test
  first" (agent-secrets does) gets that rule broken in order, and the real run reported it. Options: let
  `project.md` choose the order, or always start with the tester.
- The conductor is the main session: nothing but its instructions stops it from editing code itself.
  `scope-guard` (v0.2) could cover it, since the hook input says whether a call comes from a subagent.
- Decided in T6: `agent-secrets` is a separate tool, not bundled. Should `build-team` check that it is
  installed and say how to install it?
- Does the Claude app need its own skill? `onboard` has a no-file-access path (work from what the user
  describes, hand back `project.md` as a file), but it has not been tried in the app.
- Decided in T7: no `.jamoa/config.json` for the hooks. `danger-commands` reads its list straight from
  `project.md`, so there is one place to edit. T8 decides where the retry limit lives.
- Is the name `jamoa` free on GitHub and in the plugin catalogs?
