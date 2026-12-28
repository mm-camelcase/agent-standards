"""Command line for the audit.

    python3 -m audit                      every repo in repos.json, read from GitHub
    python3 -m audit --only agentgate     one repo from repos.json
    python3 -m audit --public-only        leave out the private repos in repos.local.json
    python3 -m audit --local . --tier B --stack python --strict
"""

import argparse
import sys
from pathlib import Path

from audit import report
from audit.checks import FAIL, run_all
from audit.views import LocalRepo, RemoteRepo, load_repos, load_standard

ROOT = Path(__file__).resolve().parent.parent


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="audit", description="Check repos against STANDARD.md. Read-only.")
    parser.add_argument("--local", metavar="PATH", help="check a checkout on disk")
    parser.add_argument("--tier", choices="ABC", default="A", help="tier for --local")
    parser.add_argument("--stack", default="other", help="stack for --local: java, go, js, python, other")
    parser.add_argument("--repos", default=str(ROOT / "repos.json"), help="list of repos to read from GitHub")
    parser.add_argument("--only", action="append", help="limit to this repo name; may repeat")
    parser.add_argument("--public-only", action="store_true", help="leave out the private repos in repos.local.json")
    parser.add_argument("--format", choices=("md", "json", "checklist"), default="md")
    parser.add_argument("--strict", action="store_true", help="exit 1 if any check fails")
    args = parser.parse_args(argv)

    standard = load_standard(ROOT)
    rows = []
    if args.local:
        repo = {"name": Path(args.local).resolve().name, "tier": args.tier, "stack": args.stack}
        rows.append((repo, run_all(LocalRepo(args.local), args.tier, args.stack, standard)))
    else:
        config = load_repos(args.repos, include_private=not args.public_only)
        for repo in config["repos"]:
            if args.only and repo["name"] not in args.only:
                continue
            view = RemoteRepo(config["owner"], repo["name"])
            rows.append((repo, run_all(view, repo["tier"], repo["stack"], standard, repo.get("skip", ()))))

    render = {"md": report.to_markdown, "json": report.to_json, "checklist": report.to_checklist}[args.format]
    sys.stdout.write(render(rows))
    failed = any(r.status == FAIL for _, results in rows for r in results)
    return 1 if (args.strict and failed) else 0


if __name__ == "__main__":
    sys.exit(main())
