---
name: feature
description: Build a feature with the project's agent team, step by step. The planner plans, the user approves the plan, the implementer writes the code, the tester tests it and the reviewer checks the whole change. Each step leaves a handoff file in .jamoa/runs/. Use for /jamoa:feature, "build this with the team", "jamoa bilan yangi funksiya qo'sh", and when the user asks for a new behaviour in a project that has .jamoa/team.md.
---

# Feature: plan, build, test, review

Read `${CLAUDE_PLUGIN_ROOT}/skills/feature/workflow.md` first and follow it. It holds the rules for
every step: the run directory, how to start an agent, how to read a handoff, the plan approval, the
limit of 3 rounds and the final report. This file only gives the order.

The task is the text after the command. If there is none, ask the user what to build.

## Order

1. **planner** writes `plan.md`. Then get the user's OK on the plan.
2. **implementer** writes the code and `implement.md`.
3. **tester** writes tests, runs the whole suite and writes `test.md`.
   - `done`: go on.
   - `blocked` because the code fails the tests: next round, back to step 2.
4. **reviewer** checks the whole diff against the plan and runs the tests. Save its final message as
   `review.md`.
   - "ready": finish with the report.
   - "needs fixes": next round, back to step 2, then steps 3 and 4 again.

A round that would be the fourth does not start: stop and ask the user, as the rules say.
