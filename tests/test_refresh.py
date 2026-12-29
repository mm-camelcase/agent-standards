"""The refresh command: it changes the shared block, and nothing else."""

import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from audit.checks import FAIL, PASS, f5
from audit.views import LocalRepo, load_standard
from refresh.__main__ import main

ROOT = Path(__file__).resolve().parent.parent
BLOCK = (ROOT / "shared" / "rules-block.md").read_bytes().strip()
OLD = b"<!-- agent-standards:rules v0 -->\n- Always: an old rule.\n<!-- agent-standards:end -->"
# Odd bytes on purpose: trailing spaces, a tab and an accent must all survive.
BEFORE = "\ufeff# demo  \n\n## Rules\n\n".encode("utf-8")
AFTER = "\n- A repo rule, caf\u00e9.\t\n\n\n## Pointers\n- docs".encode("utf-8")


class Refresh(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.file = self.folder / "AGENTS.md"

    def run_on(self, data, *options):
        if data is not None:
            self.file.write_bytes(data)
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main([str(self.folder), *options])
        return code, out.getvalue() + err.getvalue()

    def audit(self):
        return f5(LocalRepo(self.folder), "A", "other", load_standard(ROOT)).status

    def test_a_stale_block_is_replaced_and_every_other_byte_is_kept(self):
        code, _ = self.run_on(BEFORE + OLD + AFTER)
        self.assertEqual(code, 0)
        self.assertEqual(self.file.read_bytes(), BEFORE + BLOCK + AFTER)
        self.assertEqual(self.audit(), PASS)

    def test_an_edited_block_with_the_current_version_is_replaced(self):
        self.run_on(BEFORE + BLOCK.replace(b"- Never: push", b"- Maybe: push") + AFTER)
        self.assertEqual(self.file.read_bytes(), BEFORE + BLOCK + AFTER)

    def test_a_current_block_is_left_alone(self):
        for block in (BLOCK, BLOCK.replace(b".\n", b".  \n")):
            data = BEFORE + block + AFTER
            self.assertEqual(self.run_on(data, "--check")[0], 0)
            self.assertEqual(self.run_on(data)[0], 0)
            self.assertEqual(self.file.read_bytes(), data)
            self.assertEqual(self.audit(), PASS)

    def test_a_missing_block_is_an_error_and_changes_nothing(self):
        unclosed = b"<!-- agent-standards:rules v0 -->\n- a\n\n## Mine\n\n" + OLD
        for data in (BEFORE + AFTER, BEFORE + unclosed + AFTER):
            for options in ((), ("--check",), ("--dry-run",)):
                code, text = self.run_on(data, *options)
                self.assertEqual(code, 2)
                self.assertIn("no shared rules block", text)
                self.assertEqual(self.file.read_bytes(), data)
            self.assertEqual(self.audit(), FAIL)

    def test_windows_line_endings_are_kept(self):
        windows = lambda data: data.replace(b"\n", b"\r\n")
        self.run_on(windows(BEFORE + OLD + AFTER))
        self.assertEqual(self.file.read_bytes(), windows(BEFORE + BLOCK + AFTER))
        self.assertEqual(self.run_on(None, "--check")[0], 0)

    def test_the_block_may_be_the_last_thing_in_the_file(self):
        for tail in (b"", b"\n"):
            self.run_on(BEFORE + OLD + tail)
            self.assertEqual(self.file.read_bytes(), BEFORE + BLOCK + tail)

    def test_check_fails_on_a_stale_block_and_changes_nothing(self):
        data = BEFORE + OLD + AFTER
        code, text = self.run_on(data, "--check")
        self.assertEqual(code, 1)
        self.assertIn("block is v0", text)
        self.assertEqual(self.file.read_bytes(), data)

    def test_dry_run_prints_the_diff_and_changes_nothing(self):
        data = BEFORE + OLD + AFTER
        code, text = self.run_on(data, "--dry-run")
        self.assertEqual(code, 0)
        self.assertIn("\n-- Always: an old rule.\n", text)
        self.assertIn("\n+- Never: push to `main`", text)
        self.assertEqual(self.file.read_bytes(), data)

    def test_no_agents_file_is_an_error(self):
        self.assertEqual(self.run_on(None)[0], 2)

    def test_a_link_that_leaves_the_checkout_is_refused(self):
        with tempfile.TemporaryDirectory() as other:
            outside = Path(other) / "AGENTS.md"
            outside.write_bytes(OLD)
            self.file.symlink_to(outside)
            self.assertEqual(self.run_on(None)[0], 2)
            self.assertEqual(outside.read_bytes(), OLD)


if __name__ == "__main__":
    unittest.main()
