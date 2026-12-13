# How a jamoa workflow runs

Shared by `/jamoa:feature` and `/jamoa:bugfix`. The skill that sent you here gives the order of the
steps. This file gives the rules every step follows.

You are the conductor. You start the agents, read what they hand over and decide what runs next.
**You never write code or tests yourself in a workflow, not even a one-line fix**: the point of the
team is that the one who writes is never the one who checks. Talk to the user in their language.

## Before the first step

1. Check that `.jamoa/project.md` exists and that `.claude/agents/` holds `planner.md`,
   `implementer.md`, `tester.md` and `reviewer.md`. If something is missing, stop and point the user to
   `/jamoa:onboard` or `/jamoa:build-team`.
2. If the task is too vague to plan (no behaviour named, no way to tell when it is done), ask the user
   one question before starting. Do not let the planner guess.
3. Create the run directory `.jamoa/runs/<run id>/`. The run id is today's date and a short slug of the
   task: `2026-03-14-export-csv`. If it exists already, add `-2`.

## Starting an agent

Start each agent by its name (`planner`, `implementer`, `tester`, `reviewer`) with the Agent tool. If
Claude Code does not know the agents, they were created in this session: ask the user to start a new
session and run the command again.

The message that starts an agent holds only:

- the task, in the user's words, plus any answer the user gave later;
- the run directory;
- the round number, when it is not the first.

Do not summarise earlier steps for the agent and do not tell it what to conclude. It reads the handoff
files itself. One agent at a time, never two in parallel.

## Reading a handoff

Every step leaves one file in the run directory: `plan.md`, `implement.md`, `test.md`, `review.md`.
The planner, the implementer and the tester write their own. The reviewer cannot write: **save its
final message, word for word, as `review.md`**. If the message does not start with the frontmatter,
put it in front yourself (`run`, `step: review`, `agent: reviewer`, `status: done`) and change nothing
else.

Read the file when the agent is done. Its frontmatter `status` decides what happens next:

- `done`: go on to the next step.
- `needs-input`: only the user can decide. Show them what the agent asks, get the answer, and start
  the same agent again with it.
- `blocked`: the agent could not finish. The skill that sent you here says what a `blocked` test or
  review means for the order. Anything else that is blocked (a wrong plan, a missing tool, a "Do not
  touch" path in the way): stop and tell the user. Do not work around it.

If the file is missing or has no `status`, start the agent once more and say so. If it is still
missing, stop and tell the user.

A handoff is a claim, not proof. Do not repeat "tests pass" to the user because `implement.md` says
so: the tester and the reviewer run them.

**Never overwrite a handoff.** Before a step runs again, rename its earlier file to
`<step>-<round>.md` (`implement-1.md`, `test-1.md`, `review-1.md`, `plan-1.md`).

## The plan needs the user's OK

After the planner, show the user the plan: its steps, the files it will touch, "Done when", "Out of
scope" and "Not sure about". Ask: go on, change it, or stop. Nothing is written before they say go on.
If they want changes, start the planner again with their words.

Skip the question only if the message that started the workflow says the plan is approved in advance.

## Rounds

A round is one pass of the implementer plus the checks after it. When a check sends the work back
(a `blocked` test or a "needs fixes" review), that starts the next round: the implementer runs again
and reads `test.md` and `review.md`.

**Stop after 3 rounds.** If the third round also ends with failing tests or "needs fixes", do not
start a fourth. Tell the user what still fails, what was tried in each round, and ask what to do:
change the plan, take over by hand, or drop it. Three failed rounds mean the plan or the task is
wrong, not that the agents need one more try.

## When a hook stops an agent

jamoa's hooks block weakening a test, committing a secret and running a listed dangerous command. If
an agent reports that a hook stopped it, that is the system working. Do not retry the call yourself
and do not look for another way to do the same thing. A blocked test change goes back to the
implementer as "fix the code". A dangerous command goes to the user.

## The end

When the reviewer says "ready", or when you stop early, tell the user in a few lines:

- the verdict and how many rounds it took;
- what changed (`git status --short`, `git diff --stat`);
- the test result the reviewer got;
- every "Not sure about" item still open, from all handoffs. Do not drop these: they are where the
  next bug is;
- the run directory, where the whole story is.

Do not commit, push or open a pull request. Ask the user what they want done with the change.
