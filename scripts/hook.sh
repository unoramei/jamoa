#!/bin/sh
# Starts one jamoa hook: hook.sh <name> runs <name>.py from this directory.
# In a project without .jamoa/project.md it leaves before Python is even looked for,
# so the plugin costs nothing where it is not used.
[ -f "$CLAUDE_PROJECT_DIR/.jamoa/project.md" ] || exit 0
py=$(command -v python3 || command -v python) || {
  echo "jamoa: Python 3 not found, the $1 hook is off" >&2
  exit 1
}
exec "$py" "$(dirname "$0")/$1.py"
