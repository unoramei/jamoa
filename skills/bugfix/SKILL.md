---
name: bugfix
description: Fix a bug with the project's agent team, test first. The planner finds the cause, the user approves the plan, the tester writes a test that fails because of the bug, the implementer fixes the code and the reviewer checks the fix. Each step leaves a handoff file in .jamoa/runs/. Use for /jamoa:bugfix, "fix this bug with the team", "jamoa bilan xatoni tuzat", and when the user reports wrong behaviour in a project that has .jamoa/team.md.
---

# Bug fix: reproduce, then fix

Read `${CLAUDE_PLUGIN_ROOT}/skills/feature/workflow.md` first and follow it. It holds the rules for
every step: the run directory, how to start an agent, how to read a handoff, the plan approval, the
limit of 3 rounds and the final report. This file only gives the order.

The task is the bug report after the command: what happens, what should happen, how to see it. If the
user cannot say how to see it, ask before starting.

## Order

1. **planner** finds how to reproduce the bug and its most likely cause, and writes `plan.md`. Then get
   the user's OK on the plan.
2. **tester** writes a test that fails because of the bug and writes `test.md`. Tell it in the starting
   message that the fix does not exist yet.
   - `blocked` with a test that fails for the bug's reason: that is the goal of this step. Go on.
   - The new test passes, or fails for another reason: the bug is not reproduced. Stop and tell the
     user. Do not let the implementer fix something nobody can show.
3. **implementer** fixes the code until that test passes, without touching it, and writes
   `implement.md`.
4. **reviewer** checks that the fix removes the cause and not only the symptom, and runs the tests.
   Save its final message as `review.md`.
   - "ready": finish with the report.
   - "needs fixes": next round, back to step 3, then step 4 again.

A round that would be the fourth does not start: stop and ask the user, as the rules say.
