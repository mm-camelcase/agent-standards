"""Command line for the audit.

    python3 -m audit                      every repo in repos.json, read from GitHub
    python3 -m audit --only agentgate     one repo from repos.json
    python3 -m audit --public-only        leave out the private repos in repos.local.json
    python3 -m audit --files-only         leave out the G checks, which need an owner's sign-in
    python3 -m audit --baseline baseline.json   exit 1 if a repo fails a check the file does not list
    python3 -m audit --local . --tier B --stack python --strict
"""

import argparse
import json
import sys
from pathlib import Path

from audit import report
from audit.checks import CHECKS, FAIL, run_all
from audit.views import LocalRepo, RemoteRepo, load_repos, load_standard

ROOT = Path(__file__).resolve().parent.parent
SETTINGS_CHECKS = tuple(check.id for check in CHECKS if check.id.startswith("G"))
FILES_ONLY_NOTE = "\nThe G checks were left out of this run. Their columns show `-`, which does not mean they pass.\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="audit", description="Check repos against STANDARD.md. Read-only.")
    parser.add_argument("--local", metavar="PATH", help="check a checkout on disk")
    parser.add_argument("--tier", choices="ABC", default="A", help="tier for --local")
    parser.add_argument("--stack", default="other", help="stack for --local: java, go, js, python, other")
    parser.add_argument("--repos", default=str(ROOT / "repos.json"), help="list of repos to read from GitHub")
    parser.add_argument("--only", action="append", help="limit to this repo name; may repeat")
    parser.add_argument("--public-only", action="store_true", help="leave out the private repos in repos.local.json")
    parser.add_argument("--format", choices=("md", "json", "checklist", "baseline"), default="md")
    parser.add_argument("--strict", action="store_true", help="exit 1 if any check fails")
    parser.add_argument("--files-only", action="store_true", help="leave out the GitHub settings checks, G1 to G5")
    parser.add_argument("--baseline", metavar="FILE", help="exit 1 if a repo fails a check that FILE does not list")
    args = parser.parse_args(argv)
    if args.baseline and args.format != "md":
        parser.error("--baseline works with --format md only")

    left_out = SETTINGS_CHECKS if args.files_only else ()
    baseline = json.loads(Path(args.baseline).read_text(encoding="utf-8")) if args.baseline else None
    standard = load_standard(ROOT)
    rows = []
    if args.local:
        repo = {"name": Path(args.local).resolve().name, "tier": args.tier, "stack": args.stack}
        rows.append((repo, run_all(LocalRepo(args.local), args.tier, args.stack, standard, left_out)))
    else:
        config = load_repos(args.repos, include_private=not args.public_only)
        for repo in config["repos"]:
            if args.only and repo["name"] not in args.only:
                continue
            view = RemoteRepo(config["owner"], repo["name"])
            skip = tuple(repo.get("skip", ())) + left_out
            rows.append((repo, run_all(view, repo["tier"], repo["stack"], standard, skip)))

    render = {"md": report.to_markdown, "json": report.to_json, "checklist": report.to_checklist, "baseline": report.to_baseline}[args.format]
    sys.stdout.write(render(rows))
    if args.files_only and args.format == "md":
        sys.stdout.write(FILES_ONLY_NOTE)
    if baseline is not None:
        sys.stdout.write(report.to_comparison(rows, baseline))
        if report.slipped(rows, baseline):
            return 1
    failed = any(r.status == FAIL for _, results in rows for r in results)
    return 1 if (args.strict and failed) else 0


if __name__ == "__main__":
    sys.exit(main())
