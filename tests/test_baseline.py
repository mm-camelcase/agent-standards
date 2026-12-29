"""The baseline: which known gaps the monthly audit accepts, and what counts as a slip."""

import io
import json
import re
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from audit import report
from audit.__main__ import FILES_ONLY_NOTE, SETTINGS_CHECKS, main
from audit.checks import CHECKS, FAIL, NA, PASS, Result
from audit.views import load_repos

ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = ROOT / ".github" / "workflows" / "monthly-audit.yml"


def rows(name="demo", **statuses):
    repo = {"name": name, "tier": "A", "stack": "go"}
    return [(repo, [Result(check, status, "why") for check, status in statuses.items()])]


class Comparison(unittest.TestCase):
    def test_a_known_gap_is_not_a_slip(self):
        found = rows(F1=PASS, E3=FAIL)
        self.assertEqual(report.slipped(found, {"demo": ["E3"]}), [])
        self.assertIn("No repo has slipped.", report.to_comparison(found, {"demo": ["E3"]}))

    def test_a_new_gap_is_a_slip_and_is_named(self):
        found = rows(F1=FAIL, E3=FAIL)
        self.assertEqual([(n, r.check) for n, r in report.slipped(found, {"demo": ["E3"]})], [("demo", "F1")])
        text = report.to_comparison(found, {"demo": ["E3"]})
        self.assertIn("**Slipped:** `demo` F1: why", text)
        self.assertNotIn("No repo has slipped.", text)

    def test_a_repo_that_is_not_in_the_baseline_has_no_accepted_gaps(self):
        self.assertEqual(len(report.slipped(rows(E3=FAIL), {})), 1)

    def test_a_closed_gap_is_reported_but_a_check_that_was_left_out_is_not(self):
        text = report.to_comparison(rows(E3=PASS, G1=NA), {"demo": ["E3", "G1"]})
        self.assertIn("Closed: `demo` E3.", text)
        self.assertNotIn("G1", text)

    def test_a_fresh_baseline_accepts_exactly_what_fails_today(self):
        found = rows("one", F1=PASS, E3=FAIL) + rows("two", F1=PASS)
        baseline = json.loads(report.to_baseline(found))
        self.assertEqual(baseline, {"one": ["E3"], "two": []})
        self.assertEqual(report.slipped(found, baseline), [])


class CommandLine(unittest.TestCase):
    """Runs the real command on a small checkout that fails some checks."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.repo = Path(folder.name) / "demo"
        self.repo.mkdir()
        self.baseline = Path(folder.name) / "baseline.json"

    def run_audit(self, *options):
        out = io.StringIO()
        with redirect_stdout(out), redirect_stderr(io.StringIO()):
            code = main(["--local", str(self.repo), "--tier", "C", *options])
        return code, out.getvalue()

    def test_it_exits_1_only_when_a_repo_has_slipped(self):
        _, written = self.run_audit("--format", "baseline")
        self.baseline.write_text(written)
        self.assertEqual(self.run_audit("--baseline", str(self.baseline))[0], 0)
        self.baseline.write_text("{}")
        self.assertEqual(self.run_audit("--baseline", str(self.baseline))[0], 1)

    def test_files_only_says_what_it_left_out(self):
        self.assertIn(FILES_ONLY_NOTE, self.run_audit("--files-only")[1])
        self.assertNotIn(FILES_ONLY_NOTE, self.run_audit()[1])

    def test_a_baseline_goes_with_the_table_only(self):
        with self.assertRaises(SystemExit):
            self.run_audit("--baseline", str(self.baseline), "--format", "json")

    def test_the_settings_checks_are_the_five_g_checks(self):
        self.assertEqual(SETTINGS_CHECKS, ("G1", "G2", "G3", "G4", "G5"))


class CommittedBaseline(unittest.TestCase):
    def setUp(self):
        self.baseline = json.loads((ROOT / "baseline.json").read_text(encoding="utf-8"))

    def test_it_covers_the_public_list_and_no_other_repo(self):
        listed = {repo["name"] for repo in load_repos(ROOT / "repos.json", include_private=False)["repos"]}
        # The message names no repo, so a private name cannot reach a public log.
        self.assertTrue(set(self.baseline) == listed, "baseline.json and repos.json must name the same repos.")

    def test_it_lists_only_file_checks_that_exist(self):
        allowed = {check.id for check in CHECKS} - set(SETTINGS_CHECKS)
        for name, checks in self.baseline.items():
            self.assertLessEqual(set(checks), allowed, name)


class Workflow(unittest.TestCase):
    """The monthly audit reads, and does nothing else."""

    def setUp(self):
        self.text = WORKFLOW.read_text(encoding="utf-8")

    def test_it_has_read_access_to_contents_and_no_secret(self):
        found = re.findall(r"^[ ]*permissions:.*\n((?:[ ]+[\w-]+: \w+\n)+)", self.text, re.M)
        self.assertEqual([block.split() for block in found], [["contents:", "read"]])
        self.assertNotIn("secrets.", self.text)

    def test_it_audits_public_repos_only_and_compares_with_the_baseline(self):
        for option in ("--public-only", "--files-only", "--baseline baseline.json"):
            self.assertIn(option, self.text)

    def test_a_failed_audit_is_not_hidden_by_the_pipe(self):
        self.assertIn("shell: bash", self.text)


if __name__ == "__main__":
    unittest.main()
