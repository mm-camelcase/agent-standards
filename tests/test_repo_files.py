"""This repo must meet its own standard, and the templates must match the shared block."""

import json
import re
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree

from audit.checks import CHECKS, FAIL, RULE_TYPES, f3, f4, f5, f6, parse_block, run_all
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

    def test_every_skipped_check_is_real_and_says_why(self):
        known = {check.id for check in CHECKS}
        for repo in load_repos(ROOT / "repos.json", include_private=False)["repos"]:
            for check_id in repo.get("skip", ()):
                self.assertIn(check_id, known, "%s skips a check that does not exist" % repo["name"])
            if repo.get("skip"):
                self.assertTrue(repo.get("why", "").strip(), "%s skips a check without a reason" % repo["name"])

    def test_the_rule_file_is_the_rule_the_audit_asks_for(self):
        rule = json.loads((ROOT / "settings" / "rule-main.json").read_text(encoding="utf-8"))
        self.assertEqual(rule["enforcement"], "active")
        self.assertEqual(rule["bypass_actors"], [], "Nobody is on the bypass list.")
        self.assertIn("~DEFAULT_BRANCH", rule["conditions"]["ref_name"]["include"])
        self.assertLessEqual(set(RULE_TYPES), {r["type"] for r in rule["rules"]})


class PrivateRepos(unittest.TestCase):
    """Private repos are audited from a file git ignores, so their names stay out of this repo."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.listed = self.folder / "repos.json"
        self.listed.write_text(json.dumps({"owner": "someone", "repos": [{"name": "open-one", "tier": "A", "stack": "go"}]}))

    def write_private(self, name):
        (self.folder / "repos.local.json").write_text(json.dumps({"repos": [{"name": name, "tier": "B", "stack": "js"}]}))

    def names(self, **options):
        return [r["name"] for r in load_repos(self.listed, **options)["repos"]]

    def test_the_private_file_is_optional(self):
        self.assertEqual(self.names(), ["open-one"])

    def test_private_repos_are_added_after_the_listed_ones(self):
        self.write_private("closed-one")
        self.assertEqual(self.names(), ["open-one", "closed-one"])

    def test_public_only_leaves_them_out(self):
        self.write_private("closed-one")
        self.assertEqual(self.names(include_private=False), ["open-one"])

    def test_a_repo_in_both_files_is_an_error(self):
        self.write_private("open-one")
        with self.assertRaises(ValueError):
            self.names()

    def test_git_ignores_the_private_file(self):
        ignored = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
        self.assertIn("repos.local.json", ignored, "repos.local.json names private repos. Keep it out of git.")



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

    def test_its_licence_section_matches_the_licence_file(self):
        licence = (ROOT / "LICENSE").read_text(encoding="utf-8")
        self.assertIn("Apache License", licence)
        self.assertIn("Version 2.0", licence)
        section = self.text.split("## Licence", 1)[1]
        self.assertIn("Apache 2.0", section)
        self.assertIn("(LICENSE)", section)

    def test_images_are_well_formed(self):
        for path in sorted(ROOT.glob("docs/img/*.svg")):
            ElementTree.parse(path)
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("\u2014", text, path.name)
            self.assertNotIn("\u2013", text, path.name)


if __name__ == "__main__":
    unittest.main()
