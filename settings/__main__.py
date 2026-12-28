"""Command line for the settings tool.

    python3 -m settings                    show what would be switched on. Changes nothing.
    python3 -m settings --apply            switch it on
    python3 -m settings --only agentgate   one repo from repos.json; may repeat
    python3 -m settings --check G2         one setting; may repeat
    python3 -m settings --public-only      leave out the private repos in repos.local.json
"""

import argparse
import sys
from pathlib import Path

from audit.views import RemoteRepo, load_repos
from settings import github, plan

ROOT = Path(__file__).resolve().parent.parent


def main(argv=None, view=RemoteRepo, switch_on=github.switch_on) -> int:
    parser = argparse.ArgumentParser(prog="settings", description="Switch on the GitHub settings in STANDARD.md. Without --apply it only reads.")
    parser.add_argument("--apply", action="store_true", help="make the changes; without it nothing is changed")
    parser.add_argument("--repos", default=str(ROOT / "repos.json"), help="list of repos")
    parser.add_argument("--only", action="append", help="limit to this repo name; may repeat")
    parser.add_argument("--check", action="append", choices=sorted(plan.SWITCHES) + sorted(plan.BY_HAND), help="limit to this setting; may repeat")
    parser.add_argument("--public-only", action="store_true", help="leave out the private repos in repos.local.json")
    args = parser.parse_args(argv)

    config = load_repos(args.repos, include_private=not args.public_only)
    found, failed = [], []
    for repo in config["repos"]:
        if args.only and repo["name"] not in args.only:
            continue
        slug = "%s/%s" % (config["owner"], repo["name"])
        results = plan.settings_results(view(config["owner"], repo["name"]), repo["tier"], repo["stack"], repo.get("skip", ()))
        for step in plan.steps(repo["name"], results, args.check or ()):
            if args.apply and not step.by_hand:
                try:
                    switch_on(slug, step.check)
                except RuntimeError as error:
                    failed.append("%s %s: %s" % (step.check, step.repo, error))
                    continue
            found.append(step)

    sys.stdout.write(plan.to_text(found, applied=args.apply))
    for line in failed:
        sys.stdout.write("FAILED  %s\n" % line)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
