"""Command line for refreshing the shared rules block in one checkout on disk.

    python3 -m refresh <path>             rewrite the block in <path>/AGENTS.md
    python3 -m refresh <path> --dry-run   print the diff. Changes nothing.
    python3 -m refresh <path> --check     exit 1 if the block is stale. Changes nothing.

Exit 2 means there is no block to refresh. It works on that one local file only:
it never runs git, never calls GitHub, and never commits, pushes or opens a pull request.
"""

import argparse
import sys
from pathlib import Path

from audit.checks import block_problem, find_block
from audit.views import load_standard
from refresh.block import diff, refreshed

ROOT = Path(__file__).resolve().parent.parent
NAME = "AGENTS.md"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="refresh", description="Bring the shared rules block in a local checkout up to date.")
    parser.add_argument("path", help="a checkout on disk")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="change nothing; exit 1 if the block is stale")
    mode.add_argument("--dry-run", action="store_true", help="change nothing; print the diff")
    args = parser.parse_args(argv)

    checkout = Path(args.path).resolve()
    target = (checkout / NAME).resolve()
    if checkout not in target.parents or not target.is_file():
        return _stop("no %s in %s" % (NAME, checkout))
    try:
        # Bytes, not text mode: text mode would change the line endings.
        old = target.read_bytes().decode("utf-8")
    except UnicodeDecodeError:
        return _stop("%s is not UTF-8" % target)

    standard = load_standard(ROOT)
    source = (ROOT / "shared" / "rules-block.md").read_text(encoding="utf-8")
    start, end = find_block(source)
    problem = block_problem(old, standard)
    try:
        new = refreshed(old, source[start:end], standard)
    except ValueError as error:
        return _stop("%s in %s. Copy it in from shared/rules-block.md first." % (error, target))

    if not problem:
        print("current: %s" % target)
        return 0
    if args.check:
        print("stale: %s: %s" % (target, problem))
        return 1
    if args.dry_run:
        sys.stdout.write(diff(old, new, NAME))
        return 0
    target.write_bytes(new.encode("utf-8"))
    print("refreshed: %s: %s" % (target, problem))
    return 0


def _stop(message: str) -> int:
    print("error: " + message, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
