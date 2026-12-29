"""The shared CI workflow: what it may do, and that the docs and the audit point at it."""

import json
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FOLDER = ROOT / ".github" / "workflows"
SETUPS = ("node", "python", "java", "go")


class SharedWorkflow(unittest.TestCase):
    def setUp(self):
        self.text = (FOLDER / "make-check.yml").read_text(encoding="utf-8")
        self.readme = (ROOT / "README.md").read_text(encoding="utf-8")

    def test_the_audit_looks_for_the_workflow_that_is_here(self):
        address = json.loads((ROOT / "repos.json").read_text(encoding="utf-8"))["shared_ci"]
        owner, repo, path = address.split("/", 2)
        self.assertTrue((ROOT / path).is_file(), "repos.json points at a missing workflow: " + path)
        self.assertIn("uses: %s@" % address, self.readme)

    def test_it_can_only_read_contents_and_takes_no_secret(self):
        found = re.findall(r"^[ ]*permissions:.*\n((?:[ ]+[\w-]+: \w+\n)+)", self.text, re.M)
        self.assertEqual([block.split() for block in found], [["contents:", "read"]])
        self.assertNotIn("secrets", self.text)

    def test_it_runs_make_check_with_a_time_limit(self):
        self.assertIn("- run: make check\n", self.text)
        self.assertIn("timeout-minutes: ${{ inputs.timeout-minutes }}", self.text)

    def test_no_input_is_pasted_into_a_script(self):
        for script in re.findall(r"run: \|\n((?:[ ]{10}.*\n|\n)+)", self.text):
            self.assertNotIn("${{", script, "Pass inputs through env, so they are never run as code.")

    def test_every_setup_has_a_step_and_is_tried_in_ci(self):
        tried = (FOLDER / "shared-ci-test.yml").read_text(encoding="utf-8")
        for setup in SETUPS:
            self.assertIn("if: inputs.setup == '%s'\n        uses: actions/setup-%s@" % (setup, setup), self.text)
        for setup in SETUPS + ("none",):
            self.assertIn("- setup: %s\n" % setup, tried)
            self.assertIn("`%s`" % setup, self.readme)

    def test_the_input_check_refuses_a_bad_call(self):
        script = re.search(r"run: \|\n((?:[ ]{10}.*\n)+)", self.text).group(1)

        def code(setup, version="", version_file=""):
            env = {"SETUP": setup, "VERSION": version, "VERSION_FILE": version_file}
            return subprocess.run(["bash", "-c", script], env=env, capture_output=True).returncode

        self.assertEqual(code("none"), 0)
        self.assertEqual(code("go", version_file="go.mod"), 0)
        self.assertEqual(code("node", version="24"), 0)
        self.assertEqual(code("ruby", version="3"), 1)
        self.assertEqual(code("node"), 1)
        self.assertEqual(code("node", version="24", version_file=".nvmrc"), 1)


if __name__ == "__main__":
    unittest.main()
