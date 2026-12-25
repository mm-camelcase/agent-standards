"""This repo must meet its own standard, and the templates must match the shared block."""

import unittest
from pathlib import Path

from audit.checks import FAIL, f3, f4, f5, f6, normalise, parse_block, run_all
from audit.views import LocalRepo, load_repos, load_standard

ROOT = Path(__file__).resolve().parent.parent


class Templates(unittest.TestCase):
    def setUp(self):
        self.std = load_standard(ROOT)
        self.repo = LocalRepo(ROOT)

    def test_the_template_carries_the_current_block(self):
        block = parse_block((ROOT / "templates" / "AGENTS.md").read_text(encoding="utf-8"))
        self.assertEqual(block, (self.std.block_version, self.std.block_body))

    def test_the_template_has_the_standard_shape(self):
        class Template:
            def paths(_):
                return frozenset({"AGENTS.md"})

            def read(_, path):
                return (ROOT / "templates" / "AGENTS.md").read_text(encoding="utf-8")

        for check in (f3, f4, f5, f6):
            self.assertNotEqual(check(Template(), "A", "other", self.std).status, FAIL, check.__name__)

    def test_the_block_has_all_three_tiers(self):
        for word in ("- Always:", "- Ask first:", "- Never:"):
            self.assertIn(word, self.std.block_body)

    def test_this_repo_meets_its_own_tier(self):
        fails = [r for r in run_all(self.repo, "B", "python", self.std) if r.status == FAIL]
        self.assertEqual(fails, [])

    def test_no_long_dashes_in_the_documents(self):
        for path in sorted(ROOT.glob("*.md")) + sorted(ROOT.glob("*/*.md")):
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("\u2014", text, path.name)
            self.assertNotIn("\u2013", text, path.name)

    def test_the_repo_list_is_well_formed(self):
        config = load_repos(ROOT / "repos.json")
        names = [r["name"] for r in config["repos"]]
        self.assertEqual(len(names), len(set(names)))
        for repo in config["repos"]:
            self.assertIn(repo["tier"], "ABC")
            self.assertIn(repo["stack"], ("java", "go", "js", "python", "other"))


if __name__ == "__main__":
    unittest.main()
