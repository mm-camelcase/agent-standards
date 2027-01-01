"""Command line for the README phrase check. Rule R21 of README-STANDARD.md.

    python3 -m readme                     every repo in repos.json, read from GitHub
    python3 -m readme --only agentgate    one repo from repos.json
    python3 -m readme --public-only       leave out the private repos in repos.local.json
    python3 -m readme --local <path>      a checkout on disk
    python3 -m readme --strict            exit 1 if a README has a listed phrase

It only reads. It lists the lines and a person decides: a phrase can be an honest use.
"""

import argparse
import sys
from pathlib import Path

from audit.views import LocalRepo, RemoteRepo, load_repos
from readme.phrases import find, to_text

ROOT = Path(__file__).resolve().parent.parent
NAME = "readme.md"


def main(argv=None, remote=RemoteRepo) -> int:
    parser = argparse.ArgumentParser(prog="readme", description="List the phrases rule R21 bans from a README. Read-only.")
    parser.add_argument("--local", metavar="PATH", help="check a checkout on disk")
    parser.add_argument("--repos", default=str(ROOT / "repos.json"), help="list of repos to read from GitHub")
    parser.add_argument("--only", action="append", help="limit to this repo name; may repeat")
    parser.add_argument("--public-only", action="store_true", help="leave out the private repos in repos.local.json")
    parser.add_argument("--strict", action="store_true", help="exit 1 if a README has a listed phrase")
    args = parser.parse_args(argv)

    views = []
    if args.local:
        views.append((Path(args.local).resolve().name, LocalRepo(args.local)))
    else:
        config = load_repos(args.repos, include_private=not args.public_only)
        for repo in config["repos"]:
            if args.only and repo["name"] not in args.only:
                continue
            views.append((repo["name"], remote(config["owner"], repo["name"])))

    rows = []
    for name, view in views:
        path = next((p for p in sorted(view.paths()) if p.lower() == NAME), None)
        rows.append((name, path, find(view.read(path) or "") if path else []))

    sys.stdout.write(to_text(rows))
    found = any(hits for _, _, hits in rows)
    return 1 if (args.strict and found) else 0


if __name__ == "__main__":
    sys.exit(main())
