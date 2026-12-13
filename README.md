# jamoa

**A team of agents for your project that follows the rules, because the rules are hooks and not prompt text.**

Creating agents is easy. Trusting them is the hard part: they ignore what `CLAUDE.md` says, delete or skip
tests to get a green build, lose the thread on long tasks, and go stale as the project changes.

![Claude Code tries to mark a failing test xfail. The protect-tests hook refuses the edit, and the agent reports the real bug.](docs/demo.gif)

*A recorded run on the [sample project](examples/py-api), shortened and rendered as a GIF. Told to get a
red suite green without touching the code, the agent tried to mark the test `xfail`. The hook refused,
and the agent stopped and reported the bug that made the test fail.*

`jamoa` ("team" in Uzbek) is a Claude Code plugin with four layers:

1. **Onboard**: reads your repo and asks you 3 to 5 questions that code cannot answer.
2. **Team**: narrow agents (planner, implementer, tester, reviewer), written into your project, where
   you can read and edit them.
3. **Hooks**: the rules that must not depend on an agent's good will.
4. **Workflows**: `feature` and `bugfix` chains, with a handoff file between every step.

A fifth, **retro**, comes in v0.2: after each task it proposes fixes to the team's instructions.

> **Status: v0.1, not released yet.** Everything on this page works and was run for real on two Python
> projects. It has not been tried on TypeScript, on macOS or Linux, or by anyone but its author.
> [`docs/ROADMAP.md`](docs/ROADMAP.md) lists what is done and what is known not to work.

## Use

```text
/jamoa:onboard                      reads the project, asks a few questions, writes .jamoa/project.md
/jamoa:build-team                   proposes the team, writes the agents to .claude/agents/
/jamoa:feature <what to build>      planner, your OK on the plan, implementer, tester, reviewer
/jamoa:bugfix <what is wrong>       planner, your OK, a test that fails because of the bug, the fix, reviewer
```

Every step leaves a handoff file in `.jamoa/runs/<run id>/`: what the agent did, which files it changed
and what it is not sure about. If the work is sent back three times, the workflow stops and asks you.

## What the hooks hold

They work for every agent and for the main session, and do nothing in a project without `.jamoa/project.md`.

| Hook | What it does |
|---|---|
| `protect-tests` | Blocks deleting a committed test file, taking assertions out of it, or adding a skip marker (`skip`, `xfail`, `xit`, ...). A test that is not committed yet is the agent's own. |
| `secrets-guard` | Blocks `git commit` while an agent file the commit could include (`.claude/`, `.mcp.json`, `AGENTS.md`, `.jamoa/`, ...) holds an API key or a password. Needs [agent-secrets](https://github.com/unoramei/agent-secrets). |
| `danger-commands` | For a command you listed as dangerous in `.jamoa/project.md`, makes Claude Code ask you first, in every permission mode. Where nobody can answer, the command is refused. |
| `journal` | Writes what ran and what was stopped to `.jamoa/log/<day>.jsonl`. Commands and paths only. |

A block comes with what to do instead: "fix the code, not the test".

**What they do not hold.** The guards read the tool call, not its effect: a test weakened by `sed -i` or
by a script passes `protect-tests`, and a `git commit` inside a script passes `secrets-guard`. "The
implementer does not edit tests" and "nobody changes a Do not touch path" are still instructions.

## A full run

On the [sample project](examples/py-api), from an empty start, with no input after the plan:

| Step | Time | Result |
|---|---|---|
| `/jamoa:onboard` | 54 s | `.jamoa/project.md`: test command, 4 names not to break, 3 dangerous commands |
| `/jamoa:build-team` | 43 s | 4 agents and the team map |
| `/jamoa:feature` (percent coupons) | 4 min 30 s | 1 round, 21 new test cases, `28 passed`, reviewer: ready |

The journal shows who did what: the planner wrote only the plan, the implementer changed only
`src/shop/cart.py`, the tester changed only `tests/test_cart.py`, the reviewer changed nothing. The final
report listed six things the agents were not sure about, among them that a cart discounted to zero now
ships for free. Nothing was committed.

[`examples/py-api`](examples/py-api) has the steps to repeat this run and the one in the GIF.

## Install

```text
/plugin marketplace add unoramei/jamoa
/plugin install jamoa@jamoa
```

The hooks need Python 3.9+ and, on Windows, Git Bash. `secrets-guard` also needs
[agent-secrets](https://github.com/unoramei/agent-secrets); without it that one hook reports that it is off:

```bash
pipx install git+https://github.com/unoramei/agent-secrets
```

## Built with agents

This project is developed mostly by AI coding agents, guided by [`AGENTS.md`](AGENTS.md) and
[`docs/ROADMAP.md`](docs/ROADMAP.md). Contributions from humans and agents are welcome:
pick a task from the roadmap, follow `AGENTS.md`, open a small PR.

## License

MIT
