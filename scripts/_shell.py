"""Splitting a shell command line, shared by the hooks. Standard library only."""

import re
import shlex


def simple_commands(command):
    """Each simple command of a shell line as a list of words.

    A leading sudo or VAR=value is dropped, and so are git's own options, so that
    `git -C dir -c a=b push` reads as `git push`.

    shortcut: knows quotes and the operators ; | & ( ), but not heredocs, aliases, `sh -c "..."` or
    what a script does. A hook that must not be fooled by those has to check the result, not the command.
    """
    command = command.replace("\n", " ; ")
    try:
        lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
        lexer.whitespace_split = True
        tokens = list(lexer)
    except ValueError:  # unbalanced quotes
        tokens = re.sub(r"(&&|\|\||[;|&()])", r" \1 ", command).split()
    words = []
    for token in [*tokens, ";"]:
        if not re.fullmatch(r"[;|&()]+", token):
            words.append(token)
            continue
        while words and (words[0] == "sudo" or re.match(r"\w+=", words[0])):
            words.pop(0)
        if words[:1] == ["git"]:
            at = 1
            while at < len(words) and words[at].startswith("-"):
                at += 2 if words[at] in ("-C", "-c") else 1
            words = ["git", *words[at:]]
        if words:
            yield words
        words = []
