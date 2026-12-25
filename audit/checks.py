"""The checks. Pure functions only.

This file imports nothing else from this repo and never touches disk,
network or other programs. It is given a view of a repo (a set of paths
and a way to read a file) and returns results.
"""

import re
import unicodedata
from dataclasses import dataclass
from typing import Callable, Optional, Protocol

PASS, FAIL, NA = "pass", "fail", "n/a"

MAX_LINES = 100
HEADINGS = ("Commands", "Layering", "Rules", "Done means", "Pointers")
BLOCK_START = re.compile(r"<!-- agent-standards:rules v(\d+) -->")
BLOCK_END = "<!-- agent-standards:end -->"
IMPORT_LINE = "@AGENTS.md"

AGENT_FILE = re.compile(
    r"(^|/)(AGENTS|CLAUDE|CLAUDE\.local|GEMINI)\.md$"
    r"|(^|/)\.claude/.+\.(md|json)$"
    r"|(^|/)\.mcp\.json$"
    r"|(^|/)\.cursorrules$"
    r"|(^|/)\.cursor/rules/.+"
    r"|^\.github/copilot-instructions\.md$"
    r"|^\.github/instructions/.+\.md$"
)
WORKFLOW = re.compile(r"^\.github/workflows/[^/]+\.ya?ml$")
USES = re.compile(r"^\s*(?:-\s*)?uses:\s*[\"']?([^\s\"'#]+)", re.M)
PINNED = re.compile(r"@[0-9a-f]{40}$")
PLACEHOLDER = re.compile(r"<(?!!--)[^<>\n]+>")
PR_TEMPLATES = (
    ".github/pull_request_template.md",
    "pull_request_template.md",
    "docs/pull_request_template.md",
)


class RepoView(Protocol):
    def paths(self) -> frozenset: ...

    def read(self, path: str) -> Optional[str]: ...


@dataclass(frozen=True)
class Standard:
    block_version: int
    block_body: str
    placeholders: frozenset


@dataclass(frozen=True)
class Result:
    check: str
    status: str
    detail: str = ""


@dataclass(frozen=True)
class Check:
    id: str
    title: str
    tiers: str
    run: Callable


def hidden_chars(text: str) -> list:
    """Return (line number, code point) for each invisible or format character."""
    found = []
    line = 1
    for index, char in enumerate(text):
        if char == "\n":
            line += 1
            continue
        code = ord(char)
        if code == 0xFEFF and index == 0:
            continue
        category = unicodedata.category(char)
        if category in ("Cf", "Co") or 0xE0000 <= code <= 0xE007F:
            found.append((line, "U+%04X" % code))
    return found


def strip_fences(text: str) -> list:
    """Lines of the text that are outside fenced code blocks."""
    lines, inside = [], False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            inside = not inside
            continue
        if not inside:
            lines.append(line)
    return lines


def parse_block(text: str):
    """Return (version, body) of the shared rules block, or None."""
    start = BLOCK_START.search(text)
    if not start:
        return None
    end = text.find(BLOCK_END, start.end())
    if end < 0:
        return None
    return int(start.group(1)), normalise(text[start.end():end])


def normalise(text: str) -> str:
    return "\n".join(line.rstrip() for line in text.strip().splitlines())


def placeholders_in(template: str) -> frozenset:
    return frozenset(PLACEHOLDER.findall(template))


def workflows(repo: RepoView) -> list:
    return sorted(p for p in repo.paths() if WORKFLOW.match(p))


# --- Files ---------------------------------------------------------------


def f1(repo, tier, stack, std):
    ok = "AGENTS.md" in repo.paths()
    return Result("F1", PASS if ok else FAIL, "" if ok else "no AGENTS.md at the root")


def f2(repo, tier, stack, std):
    text = repo.read("CLAUDE.md") if "CLAUDE.md" in repo.paths() else None
    if text is None:
        return Result("F2", FAIL, "no CLAUDE.md at the root")
    if any(line.strip() == IMPORT_LINE for line in strip_fences(text)):
        return Result("F2", PASS)
    return Result("F2", FAIL, "CLAUDE.md has no `@AGENTS.md` line")


def f3(repo, tier, stack, std):
    text = _agents(repo)
    if text is None:
        return Result("F3", NA)
    count = len(text.splitlines())
    if count <= MAX_LINES:
        return Result("F3", PASS)
    return Result("F3", FAIL, "AGENTS.md is %d lines, limit %d" % (count, MAX_LINES))


def f4(repo, tier, stack, std):
    text = _agents(repo)
    if text is None:
        return Result("F4", NA)
    found = [l[3:].strip() for l in strip_fences(text) if l.startswith("## ")]
    wanted = ("Rules",) if tier == "C" else HEADINGS
    missing = [h for h in wanted if h not in found]
    if missing:
        return Result("F4", FAIL, "headings missing: " + ", ".join(missing))
    order = [found.index(h) for h in wanted]
    if order != sorted(order):
        return Result("F4", FAIL, "headings out of order, expected: " + ", ".join(wanted))
    return Result("F4", PASS)


def f5(repo, tier, stack, std):
    text = _agents(repo)
    if text is None:
        return Result("F5", NA)
    block = parse_block(text)
    if block is None:
        return Result("F5", FAIL, "no shared rules block")
    version, body = block
    if version != std.block_version:
        return Result("F5", FAIL, "block is v%d, current is v%d" % (version, std.block_version))
    if body != std.block_body:
        return Result("F5", FAIL, "shared rules block was edited")
    return Result("F5", PASS)


def f6(repo, tier, stack, std):
    bad = []
    for path in sorted(p for p in repo.paths() if AGENT_FILE.search(p)):
        hits = hidden_chars(repo.read(path) or "")
        if hits:
            bad.append("%s line %d %s" % (path, hits[0][0], hits[0][1]))
    if bad:
        return Result("F6", FAIL, "hidden characters: " + "; ".join(bad))
    return Result("F6", PASS)


def f7(repo, tier, stack, std):
    text = _agents(repo)
    if text is None:
        return Result("F7", NA)
    left = sorted(p for p in std.placeholders if p in text)
    if left:
        return Result("F7", FAIL, "template placeholders left: " + ", ".join(left[:3]))
    return Result("F7", PASS)


# --- Enforcement ---------------------------------------------------------


def e1(repo, tier, stack, std):
    text = repo.read("Makefile") if "Makefile" in repo.paths() else None
    if text and re.search(r"^check\s*:", text, re.M):
        return Result("E1", PASS)
    return Result("E1", FAIL, "no `make check`")


def e2(repo, tier, stack, std):
    files = workflows(repo)
    if any("make check" in (repo.read(p) or "") for p in files):
        return Result("E2", PASS)
    return Result("E2", FAIL, "no workflow runs `make check`")


def e3(repo, tier, stack, std):
    paths = repo.paths()
    if stack == "java":
        ok = any(re.search(r"Arch(itecture)?\w*Test\.java$", p) for p in paths)
        want = "an ArchUnit test"
    elif stack == "go":
        configs = [p for p in (".golangci.yml", ".golangci.yaml") if p in paths]
        ok = any("depguard" in (repo.read(p) or "") for p in configs)
        want = "`depguard` in the lint config"
    elif stack == "js":
        ok = any(p.split("/")[-1].startswith(".dependency-cruiser.") for p in paths) or any(
            re.search(r"(^|/)tests?/layering\.test\.(js|mjs|cjs|ts)$", p) for p in paths
        )
        want = "a dependency-cruiser config or `tests/layering.test.js`"
    elif stack == "python":
        ok = ".importlinter" in paths or any(
            re.search(r"(^|/)tests?/test_layering\.py$", p) for p in paths
        )
        want = "an import-linter config or `tests/test_layering.py`"
    else:
        return Result("E3", NA)
    return Result("E3", PASS if ok else FAIL, "" if ok else "no layering test: expected " + want)


# --- Security ------------------------------------------------------------


def s1(repo, tier, stack, std):
    ok = "docs/SECURITY.md" in repo.paths()
    return Result("S1", PASS if ok else FAIL, "" if ok else "no docs/SECURITY.md")


def s2(repo, tier, stack, std):
    files = workflows(repo)
    if not files:
        return Result("S2", NA)
    loose = []
    for path in files:
        for ref in USES.findall(repo.read(path) or ""):
            if ref.startswith("./") or ref.startswith("docker://"):
                continue
            if not PINNED.search(ref):
                loose.append(ref)
    if loose:
        return Result("S2", FAIL, "%d action(s) not pinned to a commit, e.g. %s" % (len(loose), loose[0]))
    return Result("S2", PASS)


def s3(repo, tier, stack, std):
    files = workflows(repo)
    if not files:
        return Result("S3", NA)
    bare = [p for p in files if not re.search(r"^\s*permissions:", repo.read(p) or "", re.M)]
    if bare:
        return Result("S3", FAIL, "no `permissions:` in " + ", ".join(p.split("/")[-1] for p in bare))
    return Result("S3", PASS)


def s4(repo, tier, stack, std):
    lowered = {p.lower() for p in repo.paths()}
    ok = any(p in lowered for p in PR_TEMPLATES)
    return Result("S4", PASS if ok else FAIL, "" if ok else "no pull request template")


def _agents(repo):
    return repo.read("AGENTS.md") if "AGENTS.md" in repo.paths() else None


CHECKS = (
    Check("F1", "`AGENTS.md` exists", "ABC", f1),
    Check("F2", "`CLAUDE.md` imports it", "ABC", f2),
    Check("F3", "At most 100 lines", "ABC", f3),
    Check("F4", "Standard headings", "ABC", f4),
    Check("F5", "Shared rules block", "ABC", f5),
    Check("F6", "No hidden characters", "ABC", f6),
    Check("F7", "No placeholders left", "ABC", f7),
    Check("E1", "`make check` exists", "AB", e1),
    Check("E2", "CI runs `make check`", "A", e2),
    Check("E3", "Layering test", "A", e3),
    Check("S1", "`docs/SECURITY.md`", "A", s1),
    Check("S2", "Actions pinned", "ABC", s2),
    Check("S3", "Workflow permissions", "ABC", s3),
    Check("S4", "Pull request template", "A", s4),
)


def run_all(repo: RepoView, tier: str, stack: str, std: Standard) -> list:
    """Run every check. Checks outside the repo's tier come back as n/a."""
    results = []
    for check in CHECKS:
        if tier not in check.tiers:
            results.append(Result(check.id, NA))
        else:
            results.append(check.run(repo, tier, stack, std))
    return results
