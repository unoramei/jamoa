---
jamoa: 1
updated: YYYY-MM-DD
---

# <project name>

<!--
Format rules (delete this comment in the real file):
- Keep every `## ` heading below, spelled and ordered exactly like this. Agents and hooks find
  sections by heading. A section with nothing to say holds the single line `- none`.
- In "Commands", "Do not touch" and "Dangerous commands" the machine-read part is the FIRST
  `code span` of each row or bullet. Everything after it is for people.
- Write the prose in the user's language. Never put a credential, token or password in this file.
-->

## Brief

Two to five sentences: what the project is, who uses it, and what matters most here
(for example: correctness over speed, never break the public API).

## Stack

- Language and version, framework, package manager. One bullet each, taken from the manifest files.

## Layout

- `src/` — what lives here
- `tests/` — how tests are organised

## Commands

| Purpose | Command |
|---|---|
| test | `<the exact command that runs the whole test suite>` |
| lint | `<command, or leave the row out>` |
| build | `<command, or leave the row out>` |
| run | `<command, or leave the row out>` |

## Do not touch

- `path/or/glob` — why agents must not change it

## Dangerous commands

- `git push --force` — why; agents stop and ask the user before running it

## Review

Who reviews changes and what they care about. How a change lands (pull request, direct push).

## Conventions

- Rules every agent must follow, one line each. Point to the source (`AGENTS.md`, `CONTRIBUTING.md`)
  instead of copying long text.

## Unknowns

- What could not be learned from the code and the user did not answer.
