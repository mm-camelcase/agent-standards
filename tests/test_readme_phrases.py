"""The README phrase check: rule R21 of README-STANDARD.md as a search."""

import contextlib
import io
import re
import tempfile
import unittest
from pathlib import Path

from readme.__main__ import main
from readme.phrases import PHRASES, Hit, find, to_text

ROOT = Path(__file__).resolve().parent.parent


def run(argv, remote=None):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = main(argv, remote) if remote else main(argv)
    return code, out.getvalue()


class Find(unittest.TestCase):
    def test_it_finds_every_listed_phrase(self):
        for phrase in PHRASES:
            hits = find("# Title\n\nThis part is %s, as the page says.\n" % phrase)
            self.assertEqual([(h.line, h.phrase) for h in hits], [(3, phrase)], phrase)

    def test_case_hyphens_and_plurals_do_not_hide_a_phrase(self):
        self.assertEqual([h.phrase for h in find("Not production-ready.")], ["not production ready"])
        self.assertEqual([h.phrase for h in find("Known gaps: two.")], ["known gap"])
        self.assertEqual([h.phrase for h in find("That has  not been\ttested.")], ["has not been tested"])

    def test_it_reports_the_line_as_written(self):
        self.assertEqual(find("one\n  - It is not built.  \n"), [Hit(2, "not built", "- It is not built.")])

    def test_one_line_can_hold_two_phrases(self):
        self.assertEqual([h.phrase for h in find("Not yet, and not built.")], ["not yet", "not built"])

    def test_code_blocks_and_code_spans_are_left_out(self):
        text = "Run it:\n\n```bash\necho 'not yet'\n```\n\n~~~\nnot built\n~~~\n\nThe flag `--for-now` exists.\n"
        self.assertEqual(find(text), [])

    def test_prose_after_a_code_block_is_read_again(self):
        self.assertEqual([h.line for h in find("```\nnot yet\n```\nIt is not yet there.\n")], [4])

    def test_a_phrase_inside_a_longer_word_is_not_a_hit(self):
        self.assertEqual(find("The knot yet holds, and the platform is there."), [])

    def test_a_clean_readme_has_no_hits(self):
        self.assertEqual(find("# Project\n\nIt does one thing and shows it working.\n"), [])


class Standard(unittest.TestCase):
    def test_the_list_is_the_list_in_rule_r21(self):
        text = (ROOT / "README-STANDARD.md").read_text(encoding="utf-8")
        line = next(line for line in text.splitlines() if line.startswith("These phrases fail review"))
        self.assertEqual(tuple(re.findall(r'"([^"]+)"', line)), PHRASES)

    def test_this_repos_readme_has_none(self):
        self.assertEqual(find((ROOT / "README.md").read_text(encoding="utf-8")), [])


class Report(unittest.TestCase):
    def test_it_names_the_repo_the_line_and_the_phrase(self):
        text = to_text([("demo", "README.md", [Hit(7, "not yet", "It is not yet wired in.")]), ("clean", "README.md", [])])
        self.assertIn('demo: README.md:7: "not yet": It is not yet wired in.', text)
        self.assertIn("1 of 2 READMEs have a phrase", text)

    def test_it_says_when_nothing_was_found(self):
        self.assertEqual(to_text([("clean", "README.md", [])]), "1 READMEs read. None has a phrase that rule R21 lists.\n")

    def test_a_repo_with_no_readme_is_said_and_not_counted(self):
        text = to_text([("bare", None, []), ("clean", "README.md", [])])
        self.assertIn("bare: no README.md", text)
        self.assertIn("1 READMEs read.", text)

    def test_a_long_line_is_cut(self):
        text = to_text([("demo", "README.md", [Hit(1, "for now", "for now " + "x" * 400)])])
        self.assertLess(len(text.splitlines()[0]), 220)


class FakeRemote:
    """Stands in for a repo on GitHub. The tests never use the network."""

    FILES = {"flagged": {"README.md": "It is not built.\n"}, "clean": {"readme.md": "It works.\n"}, "bare": {"main.py": ""}}

    def __init__(self, owner, name):
        self.files = self.FILES[name]

    def paths(self):
        return frozenset(self.files)

    def read(self, path):
        return self.files.get(path)


class CommandLine(unittest.TestCase):
    def checkout(self, text):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        (Path(folder.name) / "README.md").write_text(text, encoding="utf-8")
        return folder.name

    def repos(self, names):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name) / "repos.json"
        rows = ", ".join('{"name": "%s", "tier": "C", "stack": "other"}' % name for name in names)
        path.write_text('{"owner": "someone", "repos": [%s]}' % rows, encoding="utf-8")
        return str(path)

    def test_a_hit_is_listed_and_does_not_fail_the_run(self):
        code, out = run(["--local", self.checkout("# Demo\n\nThe login page is not built.\n")])
        self.assertEqual(code, 0)
        self.assertIn('README.md:3: "not built"', out)

    def test_strict_fails_the_run_on_a_hit(self):
        self.assertEqual(run(["--local", self.checkout("Known gaps: one.\n"), "--strict"])[0], 1)

    def test_strict_passes_a_clean_readme(self):
        code, out = run(["--local", self.checkout("# Demo\n\nIt runs.\n"), "--strict"])
        self.assertEqual(code, 0)
        self.assertIn("None has a phrase", out)

    def test_it_reads_every_repo_in_the_list(self):
        code, out = run(["--repos", self.repos(["flagged", "clean", "bare"])], FakeRemote)
        self.assertEqual(code, 0)
        self.assertIn('flagged: README.md:1: "not built"', out)
        self.assertIn("bare: no README.md", out)
        self.assertIn("1 of 2 READMEs have a phrase", out)

    def test_only_limits_the_run(self):
        code, out = run(["--repos", self.repos(["flagged", "clean"]), "--only", "clean", "--strict"], FakeRemote)
        self.assertEqual(code, 0)
        self.assertNotIn("flagged", out)


if __name__ == "__main__":
    unittest.main()
