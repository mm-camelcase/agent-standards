"""Put the current shared rules block into a text. Pure: no disk, no network.

What counts as the block, and what counts as stale, is decided in
`audit/checks.py`, the same code the audit's F5 check uses.
"""

import difflib

from audit.checks import NO_BLOCK, block_problem, find_block


def refreshed(text: str, block: str, std) -> str:
    """The text with the shared block replaced by `block`. Everything outside the markers is unchanged.

    A block that already passes F5 is left alone. The new block takes the line endings of the old one.
    """
    problem = block_problem(text, std)
    if not problem:
        return text
    if problem == NO_BLOCK:
        raise ValueError(problem)
    start, end = find_block(text)
    ending = "\r\n" if "\r\n" in text[start:end] else "\n"
    return text[:start] + ending.join(block.splitlines()) + text[end:]


def diff(old: str, new: str, name: str) -> str:
    lines = difflib.unified_diff(old.splitlines(), new.splitlines(), "a/" + name, "b/" + name, lineterm="")
    return "".join(line + "\n" for line in lines)
