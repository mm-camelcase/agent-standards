"""Work out which settings to switch on. Pure: no disk, no network, no other programs.

The plan is the audit's own answer. A settings check that fails becomes a
step. Nothing here can turn a setting off.
"""

from dataclasses import dataclass

from audit.checks import CHECKS, FAIL, NA, Result

# Settings this tool can switch on, by check ID.
SWITCHES = {
    "G1": "delete merged branches",
    "G2": "dependency alerts",
    "G3": "secret scanning and push protection",
    "G4": "private vulnerability reporting",
}
# Settings the audit checks but this tool does not set.
BY_HAND = {"G5": "rule on the main branch: import settings/rule-main.json in the repo's settings"}


@dataclass(frozen=True)
class Step:
    repo: str
    check: str
    what: str
    by_hand: bool = False


def settings_results(view, tier: str, stack: str, skip=()) -> list:
    """Run only the settings checks. They need no standard text, so none is passed."""
    results = []
    for check in CHECKS:
        if check.id not in SWITCHES and check.id not in BY_HAND:
            continue
        if tier not in check.tiers or check.id in skip:
            results.append(Result(check.id, NA))
        else:
            results.append(check.run(view, tier, stack, None))
    return results


def steps(repo: str, results, only=()) -> list:
    """One step for each failed settings check, limited to `only` when it is given."""
    found = []
    for result in results:
        if result.status != FAIL or (only and result.check not in only):
            continue
        if result.check in SWITCHES:
            found.append(Step(repo, result.check, SWITCHES[result.check]))
        elif result.check in BY_HAND:
            found.append(Step(repo, result.check, BY_HAND[result.check], by_hand=True))
    return found


def to_text(all_steps, applied: bool) -> str:
    """The plan or the outcome as plain lines."""
    switch = [s for s in all_steps if not s.by_hand]
    hand = [s for s in all_steps if s.by_hand]
    verb = "Switched on" if applied else "Would switch on"
    lines = ["%s %d setting(s) in %d repo(s)." % (verb, len(switch), len({s.repo for s in switch}))]
    lines += ["  %s  %s: %s" % (s.check, s.repo, s.what) for s in switch]
    if hand:
        lines += ["", "Set by hand, %d repo(s):" % len({s.repo for s in hand})]
        lines += ["  %s  %s: %s" % (s.check, s.repo, s.what) for s in hand]
    if not applied and switch:
        lines += ["", "Nothing was changed. Run again with --apply to switch them on."]
    return "\n".join(lines) + "\n"
