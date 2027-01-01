"""Rule R21 of README-STANDARD.md as a search. Pure: it takes text and returns what it found."""

import re
from typing import NamedTuple

# The list in rule R21. A test fails if the two drift apart.
PHRASES = (
    "not yet",
    "not built",
    "not production ready",
    "no real run",
    "has not been run",
    "has not been tested",
    "not tested against",
    "known gap",
    "still to be done",
    "for now",
)

_FENCE = re.compile(r"^\s*(```|~~~)")
_CODE_SPAN = re.compile(r"`[^`]*`")
_SPACING = re.compile(r"[\s\-]+")
_PATTERNS = tuple((phrase, re.compile(r"(?<![a-z])" + re.escape(phrase))) for phrase in PHRASES)


class Hit(NamedTuple):
    line: int
    phrase: str
    text: str


def find(text: str) -> list:
    """Every listed phrase in the prose of a README, with its line number.

    Code blocks and code spans are left out: a command's output is not a claim.
    Case, hyphens and line spacing do not matter, so "Not production-ready" is found.
    """
    hits = []
    fence = None
    for number, raw in enumerate(text.splitlines(), start=1):
        mark = _FENCE.match(raw)
        if mark:
            if fence is None:
                fence = mark.group(1)
            elif mark.group(1) == fence:
                fence = None
            continue
        if fence is not None:
            continue
        prose = _SPACING.sub(" ", _CODE_SPAN.sub(" ", raw).lower())
        for phrase, pattern in _PATTERNS:
            if pattern.search(prose):
                hits.append(Hit(number, phrase, raw.strip()))
    return hits


def to_text(rows) -> str:
    """The report. `rows` is a list of (repo name, README path or None, hits)."""
    lines = []
    flagged = 0
    for name, path, hits in rows:
        if path is None:
            lines.append("%s: no README.md" % name)
            continue
        flagged += bool(hits)
        for hit in hits:
            lines.append('%s: %s:%d: "%s": %s' % (name, path, hit.line, hit.phrase, _short(hit.text)))
    read = sum(1 for _, path, _ in rows if path is not None)
    if flagged:
        lines.append("%d of %d READMEs have a phrase that rule R21 lists. Read each line: a person decides." % (flagged, read))
    else:
        lines.append("%d READMEs read. None has a phrase that rule R21 lists." % read)
    return "\n".join(lines) + "\n"


def _short(text: str, limit: int = 160) -> str:
    return text if len(text) <= limit else text[: limit - 3] + "..."
