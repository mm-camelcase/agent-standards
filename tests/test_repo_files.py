"""This repo must meet its own standard, and the templates must match the shared block."""

import re
import unittest
from pathlib import Path
from xml.etree import ElementTree

from audit.checks import CHECKS, FAIL, f3, f4, f5, f6, parse_block, run_all
from audit.report import to_markdown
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



class Readme(unittest.TestCase):
    """The README repeats facts from the code. These tests keep it true."""

    def setUp(self):
        self.std = load_standard(ROOT)
        self.text = (ROOT / "README.md").read_text(encoding="utf-8")

    def test_it_shows_every_shared_line(self):
        lines = self.std.block_body.splitlines()
        self.assertEqual(len(lines), 10, "The README says ten lines. Change its wording too.")
        for line in lines:
            tier, rule = line[2:].split(": ", 1)
            row = "**%s** | %s |" % (tier, rule[0].upper() + rule[1:])
            self.assertIn(row, self.text, "README is missing or misquotes: " + line)

    def test_it_lists_every_check_with_its_tiers(self):
        for check in CHECKS:
            cells = " | ".join("\u25cf" if tier in check.tiers else "" for tier in "ABC")
            row = "| %s | %s | %s |" % (check.id, check.title, cells)
            self.assertIn(row, self.text, "README check table is out of date for " + check.id)
        self.assertIn("%d checks." % len(CHECKS), self.text)

    def test_its_badges_name_a_technology_and_nothing_else(self):
        badges = re.findall(r'img\.shields\.io/badge/([^"?)\s]+)', self.text)
        self.assertLessEqual(len(badges), 3, "README-STANDARD.md R5 allows three technology badges.")
        for badge in badges:
            name = badge.rsplit("-", 1)[0]
            self.assertNotRegex(name, r"[\d-]", "A badge with a number or a label goes out of date. Say it in text: " + badge)

    def test_its_sample_output_is_this_repos_real_result(self):
        repo = {"name": "agent-standards", "tier": "B", "stack": "python"}
        table = to_markdown([(repo, run_all(LocalRepo(ROOT), "B", "python", self.std))])
        row = [line for line in table.splitlines() if line.startswith("| `agent-standards`")][0]
        self.assertIn(row, self.text, "README sample output no longer matches the audit.")

    def test_its_local_links_and_images_exist(self):
        targets = re.findall(r'(?:src|href)="([^"]+)"', self.text) + re.findall(r"\]\(([^)]+)\)", self.text)
        for target in targets:
            if target.startswith(("http://", "https://", "#")):
                continue
            self.assertTrue((ROOT / target).exists(), "README points at a missing file: " + target)

    def test_images_are_well_formed(self):
        for path in sorted(ROOT.glob("docs/img/*.svg")):
            ElementTree.parse(path)
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("\u2014", text, path.name)
            self.assertNotIn("\u2013", text, path.name)


if __name__ == "__main__":
    unittest.main()
