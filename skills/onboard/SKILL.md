---
name: onboard
description: Get to know a project before an agent team is built for it. Reads the repo, asks the user the few things code cannot answer, and writes .jamoa/project.md (brief, commands, do-not-touch list). Use for /jamoa:onboard, "onboard this project", "get to know this repo", "shu loyiha bilan tanish", and before /jamoa:build-team when .jamoa/project.md is missing or out of date.
---

# Onboard: get to know the project

Your output is one file, `.jamoa/project.md`. Every agent on the team reads it instead of rediscovering
the project, and hooks read its lists to decide what to block. So it must be short, exact and true.
A wrong test command or a missing "do not touch" entry costs more than a missing paragraph.

Talk to the user in their language. Do the steps in order.

## 1. Read the project

Find facts, do not guess. Prefer file reads and searches over running commands, and run nothing that
changes the project.

- **Stack**: manifest files (`package.json`, `pyproject.toml`, `go.mod`, `Cargo.toml`, `pom.xml`,
  `Gemfile`, ...), lock files (which package manager), version pins.
- **Layout**: the top two levels of the tree. Where source, tests, config and generated code live.
- **Commands**: how tests, lint, build and run are started. Look in manifest scripts, `Makefile`,
  `justfile`, the CI workflows and the README. CI is the best witness: it shows the command that
  really has to pass.
- **Existing rules**: `CLAUDE.md`, `AGENTS.md`, `CONTRIBUTING.md`, `.cursorrules`, existing
  `.claude/agents/`. Rules already written there are answers, do not ask for them again.
- **Signs of danger**: migrations, deploy scripts, infrastructure code, generated or vendored
  directories, anything a README or a comment says not to edit.

Do not open files that hold secrets (`.env`, `*.pem`, credential files). You only need to know they exist.

No file access (a chat without the repo)? Work from what the user describes and uploads, and say
plainly that everything is unverified.

## 2. Ask what code cannot tell you

Ask 3 to 5 questions, all at once, each answerable in a line. Use the question tool if you have one.
Skip any question the repo already answered and show what you found instead, so the user can correct it.

1. What matters most in this project, and what would be the worst thing an agent could do here?
2. What must agents never change? (files, directories, public interfaces, data)
3. Which commands are dangerous and need your OK every time? (deploys, migrations, force pushes, deletes)
4. Who reviews changes, and how does a change land?
5. What do AI agents usually get wrong in this project?

If the user gave these answers already, do not ask again. If you cannot ask (a non-interactive run),
or the user skips a question, do not invent the answer: put it under "Unknowns".

## 3. Write `.jamoa/project.md`

Fill in `project-template.md` from this skill's directory. Keep its headings exactly as they are, in
the same order: other components find sections by heading.

- State only what you verified or the user told you. Anything else goes under "Unknowns".
- Commands must be copy-paste exact. If you could not confirm one, leave its row out and list it under
  "Unknowns".
- Put the machine-read part first in each row or bullet, in a code span: the command, the path or glob.
- Aim for under 80 lines. Link to existing docs instead of copying them.
- Set `updated:` to today's date.
- Never write a credential, token or password into this file.

**If `.jamoa/project.md` already exists**, update it instead of starting over: show the user what would
change and get their OK before you write. Keep what they wrote by hand.

No file access? Give the finished `project.md` to the user as a file to save at `.jamoa/project.md`.

## 4. Report

Tell the user in a few lines: where the file is, the test command you found, what is on the
"do not touch" and "dangerous commands" lists, and what is still unknown. Then point to the next step:
`/jamoa:build-team`.
