"""PostToolUse hook: records what ran to .jamoa/log/<day>.jsonl. It only records.

One line per Bash, PowerShell, Write or Edit call that went through. The guards add their own lines
when they block or ask, so the journal also shows what did not happen. The retro reads it.
"""

from _hook import load, record

if __name__ == "__main__":
    try:
        record(*load(), "ran")
    except ValueError:  # input that is not JSON: nothing to record, and nothing to complain about
        pass
