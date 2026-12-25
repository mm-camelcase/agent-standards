"""Turn results into text. Pure: no disk, no network."""

import json

from audit.checks import CHECKS, FAIL, NA, PASS

CELL = {PASS: "ok", FAIL: "**no**", NA: "-"}


def conforms(results) -> bool:
    return not any(r.status == FAIL for r in results)


def to_markdown(rows) -> str:
    """rows: list of (repo dict, list of Result)."""
    ids = [c.id for c in CHECKS]
    done = sum(1 for _, results in rows if conforms(results))
    lines = [
        "%d of %d repos meet the standard." % (done, len(rows)),
        "",
        "| Repo | Tier | " + " | ".join(ids) + " |",
        "| --- | --- | " + " | ".join("---" for _ in ids) + " |",
    ]
    for repo, results in rows:
        by_id = {r.check: r for r in results}
        cells = [CELL[by_id[i].status] for i in ids]
        lines.append("| `%s` | %s | %s |" % (repo["name"], repo["tier"], " | ".join(cells)))
    lines += ["", "Key: " + ". ".join("%s %s" % (c.id, c.title) for c in CHECKS) + "."]
    gaps = [(repo, [r for r in results if r.status == FAIL]) for repo, results in rows]
    gaps = [(repo, fails) for repo, fails in gaps if fails]
    if gaps:
        lines += ["", "## Gaps"]
        for repo, fails in gaps:
            lines += ["", "**`%s`** (tier %s)" % (repo["name"], repo["tier"]), ""]
            lines += ["- %s: %s" % (r.check, r.detail) for r in fails]
    return "\n".join(lines) + "\n"


def to_checklist(rows) -> str:
    """A task list for a tracking issue: one box per failed check."""
    titles = {c.id: c.title for c in CHECKS}
    lines = []
    for tier in "ABC":
        tier_rows = [(repo, results) for repo, results in rows if repo["tier"] == tier]
        if not tier_rows:
            continue
        lines += ["### Tier %s" % tier, ""]
        for repo, results in tier_rows:
            fails = [r for r in results if r.status == FAIL]
            if not fails:
                lines += ["- [x] `%s`: meets the standard" % repo["name"], ""]
                continue
            lines.append("**`%s`**" % repo["name"])
            lines += ["- [ ] %s %s" % (r.check, titles[r.check]) for r in fails]
            lines.append("")
    return "\n".join(lines)


def to_json(rows) -> str:
    out = []
    for repo, results in rows:
        out.append({
            "name": repo["name"],
            "tier": repo["tier"],
            "stack": repo["stack"],
            "conforms": conforms(results),
            "results": [{"check": r.check, "status": r.status, "detail": r.detail} for r in results],
        })
    return json.dumps(out, indent=2) + "\n"
