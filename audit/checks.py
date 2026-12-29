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
NO_BLOCK = "no shared rules block"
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
RULE_TYPES = ("deletion", "non_fast_forward", "pull_request")
PR_TEMPLATES = (
    ".github/pull_request_template.md",
    "pull_request_template.md",
    "docs/pull_request_template.md",
)


class RepoView(Protocol):
    def paths(self) -> frozenset: ...

    def read(self, path: str) -> Optional[str]: ...

    def settings(self) -> Optional[dict]: ...


@dataclass(frozen=True)
class Standard:
    block_version: int
    block_body: str
    placeholders: frozenset
    shared_ci: str = ""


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


def find_block(text: str):
    """Where the shared rules block is: (start, end) offsets with both markers inside, or None.

    The audit and `refresh/` both use this, so they cannot disagree on what the block is.
    A start marker with no end marker before the next start is not a block.
    """
    start = BLOCK_START.search(text)
    if not start:
        return None
    end = text.find(BLOCK_END, start.end())
    if end < 0 or BLOCK_START.search(text, start.end(), end):
        return None
    return start.start(), end + len(BLOCK_END)


def parse_block(text: str):
    """Return (version, body) of the shared rules block, or None."""
    span = find_block(text)
    if span is None:
        return None
    start = BLOCK_START.match(text, span[0])
    return int(start.group(1)), normalise(text[start.end():span[1] - len(BLOCK_END)])


def block_problem(text: str, std) -> str:
    """Why the shared rules block in this text fails F5, or an empty string."""
    block = parse_block(text)
    if block is None:
        return NO_BLOCK
    version, body = block
    if version != std.block_version:
        return "block is v%d, current is v%d" % (version, std.block_version)
    if body != std.block_body:
        return "shared rules block was edited"
    return ""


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
    problem = block_problem(text, std)
    return Result("F5", FAIL, problem) if problem else Result("F5", PASS)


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
    texts = [repo.read(p) or "" for p in workflows(repo)]
    calls = {ref for text in texts for ref in USES.findall(text) if PINNED.search(ref)}
    shared = std.shared_ci and any(ref.rpartition("@")[0] == std.shared_ci for ref in calls)
    if shared or any("make check" in text for text in texts):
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
            if ref.startswith(("./", "$/", "docker://")):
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


# --- GitHub settings -----------------------------------------------------


def g1(repo, tier, stack, std):
    return _switch("G1", repo.settings(), "delete_branch_on_merge", "merged branches are kept")


def g2(repo, tier, stack, std):
    return _switch("G2", repo.settings(), "dependency_alerts", "dependency alerts are off")


def g3(repo, tier, stack, std):
    found = _public(repo)
    if found is None:
        return Result("G3", NA)
    names = (("secret scanning", "secret_scanning"), ("push protection", "push_protection"))
    off = [name for name, key in names if not found.get(key)]
    return Result("G3", FAIL, " and ".join(off) + " off") if off else Result("G3", PASS)


def g4(repo, tier, stack, std):
    return _switch("G4", _public(repo), "vulnerability_reporting", "private vulnerability reporting is off")


def g5(repo, tier, stack, std):
    found = _public(repo)
    if found is None:
        return Result("G5", NA)
    rules = [r for r in found.get("rules", ()) if r.get("active") and r.get("default_branch")]
    if not rules:
        return Result("G5", FAIL, "no active rule on the default branch")
    if all(r.get("bypass") for r in rules):
        return Result("G5", FAIL, "the rule on the default branch can be bypassed")
    held = {kind for r in rules if not r.get("bypass") for kind in r.get("types", ())}
    missing = [kind for kind in RULE_TYPES if kind not in held]
    if missing:
        return Result("G5", FAIL, "the rule on the default branch lacks: " + ", ".join(missing))
    return Result("G5", PASS)


def _switch(check, found, key, detail):
    if found is None:
        return Result(check, NA)
    return Result(check, PASS) if found.get(key) else Result(check, FAIL, detail)


def _public(repo):
    """Settings of a public repo, else None. GitHub Free offers these three only on public repos."""
    found = repo.settings()
    return found if found and found.get("public") else None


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
    Check("G1", "Merged branches deleted", "ABC", g1),
    Check("G2", "Dependency alerts", "ABC", g2),
    Check("G3", "Secret scanning", "ABC", g3),
    Check("G4", "Vulnerability reporting", "ABC", g4),
    Check("G5", "Rule on the main branch", "ABC", g5),
)


def run_all(repo: RepoView, tier: str, stack: str, std: Standard, skip=()) -> list:
    """Run every check. Checks outside the repo's tier, or in its skip list, come back as n/a."""
    results = []
    for check in CHECKS:
        if tier not in check.tiers or check.id in skip:
            results.append(Result(check.id, NA))
        else:
            results.append(check.run(repo, tier, stack, std))
    return results
