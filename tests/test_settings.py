"""The settings tool: what it plans, what it sends, and that it changes nothing unless told to."""

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from audit.checks import FAIL, NA, PASS, Result
from settings import github, plan
from settings.__main__ import main

RULE = {"active": True, "default_branch": True, "bypass": 0, "types": ["deletion", "non_fast_forward", "pull_request"]}
ALL_ON = {
    "public": True,
    "delete_branch_on_merge": True,
    "dependency_alerts": True,
    "secret_scanning": True,
    "push_protection": True,
    "vulnerability_reporting": True,
    "rules": [RULE],
}


class FakeView:
    """Stands in for a repo on GitHub. Holds settings by repo name."""

    by_name = {}

    def __init__(self, owner, name):
        self.name = name

    def settings(self):
        return self.by_name[self.name]


class Plan(unittest.TestCase):
    def test_a_failed_switch_becomes_a_step(self):
        found = plan.steps("demo", [Result("G1", FAIL, "x"), Result("G2", PASS), Result("G4", NA)])
        self.assertEqual([(s.repo, s.check, s.by_hand) for s in found], [("demo", "G1", False)])

    def test_the_rule_on_main_is_listed_as_by_hand(self):
        found = plan.steps("demo", [Result("G5", FAIL, "x")])
        self.assertEqual([(s.check, s.by_hand) for s in found], [("G5", True)])

    def test_only_limits_the_steps(self):
        results = [Result("G1", FAIL), Result("G2", FAIL)]
        self.assertEqual([s.check for s in plan.steps("demo", results, only=("G2",))], ["G2"])

    def test_checks_that_are_not_settings_never_become_steps(self):
        self.assertEqual(plan.steps("demo", [Result("F1", FAIL), Result("S2", FAIL)]), [])

    def test_settings_results_respects_the_skip_list(self):
        FakeView.by_name = {"demo": dict(ALL_ON, delete_branch_on_merge=False)}
        by_id = {r.check: r.status for r in plan.settings_results(FakeView("o", "demo"), "A", "other", skip=("G1",))}
        self.assertEqual(by_id, {"G1": NA, "G2": PASS, "G3": PASS, "G4": PASS, "G5": PASS})

    def test_the_plan_says_nothing_was_changed(self):
        text = plan.to_text([plan.Step("demo", "G1", "delete merged branches")], applied=False)
        self.assertIn("Would switch on 1 setting(s) in 1 repo(s).", text)
        self.assertIn("Nothing was changed.", text)
        self.assertNotIn("Nothing was changed.", plan.to_text([plan.Step("demo", "G1", "x")], applied=True))


class Calls(unittest.TestCase):
    def sent(self, check):
        seen = []
        github.switch_on("someone/demo", check, runner=lambda *call: seen.append(call))
        return seen

    def test_every_switch_has_a_call(self):
        self.assertEqual(sorted(github.CALLS), sorted(plan.SWITCHES))

    def test_each_call_goes_to_the_named_repo_and_only_turns_things_on(self):
        for check in github.CALLS:
            (method, endpoint, body), = self.sent(check)
            self.assertIn(method, ("PUT", "PATCH"), check)
            self.assertTrue(endpoint.startswith("repos/someone/demo"), check)
            text = json.dumps(body)
            self.assertNotIn("false", text, check)
            self.assertNotIn("disabled", text, check)

    def test_the_bodies_are_the_documented_ones(self):
        self.assertEqual(self.sent("G1")[0][2], {"delete_branch_on_merge": True})
        self.assertIsNone(self.sent("G2")[0][2])
        on = {"status": "enabled"}
        self.assertEqual(self.sent("G3")[0][2], {"security_and_analysis": {"secret_scanning": on, "secret_scanning_push_protection": on}})
        self.assertTrue(self.sent("G4")[0][1].endswith("/private-vulnerability-reporting"))


class CommandLine(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.repos = Path(folder.name) / "repos.json"
        self.repos.write_text(json.dumps({"owner": "someone", "repos": [
            {"name": "behind", "tier": "A", "stack": "go"},
            {"name": "done", "tier": "C", "stack": "other"},
            {"name": "excused", "tier": "B", "stack": "js", "skip": ["G1"], "why": "a reason"},
        ]}))
        FakeView.by_name = {
            "behind": dict(ALL_ON, delete_branch_on_merge=False, dependency_alerts=False, rules=[]),
            "done": ALL_ON,
            "excused": dict(ALL_ON, delete_branch_on_merge=False),
        }
        self.sent = []

    def run_tool(self, *argv, switch_on=None):
        out = io.StringIO()
        with redirect_stdout(out):
            code = main(["--repos", str(self.repos), *argv], view=FakeView, switch_on=switch_on or (lambda slug, check: self.sent.append((slug, check))))
        return code, out.getvalue()

    def test_without_apply_it_changes_nothing(self):
        code, text = self.run_tool()
        self.assertEqual(code, 0)
        self.assertEqual(self.sent, [])
        self.assertIn("Would switch on 2 setting(s) in 1 repo(s).", text)
        self.assertIn("Nothing was changed.", text)

    def test_apply_switches_on_only_what_is_off(self):
        code, text = self.run_tool("--apply")
        self.assertEqual(code, 0)
        self.assertEqual(self.sent, [("someone/behind", "G1"), ("someone/behind", "G2")])
        self.assertIn("Switched on 2 setting(s) in 1 repo(s).", text)

    def test_apply_never_touches_a_skipped_setting_or_the_rule(self):
        self.run_tool("--apply")
        self.assertNotIn(("someone/excused", "G1"), self.sent)
        self.assertEqual([call for call in self.sent if call[1] == "G5"], [])

    def test_the_rule_is_reported_as_set_by_hand(self):
        _, text = self.run_tool()
        self.assertIn("Set by hand, 1 repo(s):", text)
        self.assertIn("G5  behind", text)

    def test_only_and_check_narrow_the_run(self):
        self.run_tool("--apply", "--only", "behind", "--check", "G2")
        self.assertEqual(self.sent, [("someone/behind", "G2")])

    def test_a_refused_call_is_reported_and_fails_the_run(self):
        def refuse(slug, check):
            raise RuntimeError("no")

        code, text = self.run_tool("--apply", switch_on=refuse)
        self.assertEqual(code, 1)
        self.assertIn("FAILED  G1 behind", text)
        self.assertIn("Switched on 0 setting(s)", text)


if __name__ == "__main__":
    unittest.main()
