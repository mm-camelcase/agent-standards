"""The layering rule from AGENTS.md, as a test.

__main__ -> report -> checks. views is the only audit file that touches disk,
network or other programs. checks imports nothing else from this repo.
The audit never imports the settings or refresh tools, and settings/github.py
is the only file that writes to GitHub. refresh only touches local files.
The README phrase check only reads, and its search is pure.
"""

import ast
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IO_MODULES = {"os", "subprocess", "pathlib", "urllib", "shutil", "socket", "http", "io", "sys"}
MAX_LINES = 400


def imports(path):
    names = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module)
    return names


def top_level(names):
    return {name.split(".")[0] for name in names}


class Layering(unittest.TestCase):
    def test_checks_is_pure_and_imports_nothing_from_this_repo(self):
        found = imports(ROOT / "audit" / "checks.py")
        self.assertEqual(top_level(found) & IO_MODULES, set(), "checks.py must not touch disk, network or programs. Move that code to views.py.")
        self.assertEqual({n for n in found if n.startswith("audit")}, set(), "checks.py must not import other files in this repo.")

    def test_report_is_pure_and_uses_only_checks(self):
        found = imports(ROOT / "audit" / "report.py")
        self.assertEqual(top_level(found) & IO_MODULES, set(), "report.py only builds text. Print it from __main__.py.")
        self.assertLessEqual({n for n in found if n.startswith("audit")}, {"audit.checks"}, "report.py may import only audit.checks.")

    def test_views_does_not_reach_up(self):
        found = imports(ROOT / "audit" / "views.py")
        self.assertLessEqual({n for n in found if n.startswith("audit")}, {"audit.checks"}, "views.py may import only audit.checks.")

    def test_views_never_writes_to_github(self):
        text = (ROOT / "audit" / "views.py").read_text(encoding="utf-8")
        for word in ("POST", "PATCH", "PUT", "DELETE", "git push", "write_text", "open("):
            self.assertNotIn(word, text, "The audit is read-only. views.py must not contain %r." % word)

    def test_the_audit_never_imports_the_settings_tool(self):
        for path in sorted(ROOT.glob("audit/*.py")):
            self.assertEqual({n for n in imports(path) if n.startswith("settings")}, set(), "%s must not import settings. The audit only reads." % path.name)

    def test_the_audit_never_imports_the_refresh_command(self):
        for path in sorted(ROOT.glob("audit/*.py")):
            self.assertEqual({n for n in imports(path) if n.startswith("refresh")}, set(), "%s must not import refresh. The audit only reads." % path.name)

    def test_the_audit_never_imports_the_readme_check(self):
        for path in sorted(ROOT.glob("audit/*.py")):
            self.assertEqual({n for n in imports(path) if n.startswith("readme")}, set(), "%s must not import readme. The audit does not depend on it." % path.name)

    def test_the_readme_search_is_pure(self):
        found = imports(ROOT / "readme" / "phrases.py")
        self.assertEqual(top_level(found) & IO_MODULES, set(), "phrases.py only searches text. Read the README from __main__.py.")
        self.assertEqual({n for n in found if n.startswith(("audit", "readme", "settings", "refresh"))}, set(), "phrases.py must not import other files in this repo.")

    def test_the_readme_check_only_reads(self):
        for path in sorted(ROOT.glob("readme/*.py")):
            found = imports(path)
            self.assertEqual(top_level(found) & {"subprocess", "os", "urllib", "http", "socket", "shutil", "settings", "refresh"}, set(), "%s must read through audit/views.py and import neither settings nor refresh." % path.name)
            text = path.read_text(encoding="utf-8")
            for word in ("POST", "PATCH", "PUT", "DELETE", "git push", "write_text", "open("):
                self.assertNotIn(word, text, "The README check is read-only. %s must not contain %r." % (path.name, word))

    def test_refresh_only_works_on_local_files(self):
        self.assertEqual(top_level(imports(ROOT / "refresh" / "block.py")) & IO_MODULES, set(), "block.py only builds text. Read and write from __main__.py.")
        for path in sorted(ROOT.glob("refresh/*.py")):
            found = top_level(imports(path))
            self.assertEqual(found & {"subprocess", "os", "urllib", "http", "socket", "settings"}, set(), "%s must not run programs, use the network or import settings." % path.name)
            self.assertNotIn("RemoteRepo", path.read_text(encoding="utf-8"), "%s must not read GitHub." % path.name)

    def test_the_settings_plan_is_pure(self):
        found = imports(ROOT / "settings" / "plan.py")
        self.assertEqual(top_level(found) & IO_MODULES, set(), "plan.py only decides. Read and write from __main__.py and github.py.")
        self.assertLessEqual({n for n in found if n.startswith(("audit", "settings"))}, {"audit.checks"}, "plan.py may import only audit.checks.")

    def test_only_one_settings_file_writes_to_github(self):
        for path in sorted(ROOT.glob("settings/*.py")):
            if path.name == "github.py":
                continue
            found = top_level(imports(path))
            self.assertNotIn("subprocess", found, "%s must not run programs. Only settings/github.py writes to GitHub." % path.name)

    def test_the_settings_tool_can_only_switch_things_on(self):
        text = (ROOT / "settings" / "github.py").read_text(encoding="utf-8")
        for word in ("DELETE", "disabled", "False", "git push", "write_text", "open("):
            self.assertNotIn(word, text, "settings/github.py only switches protections on. It must not contain %r." % word)

    def test_no_source_file_over_the_limit(self):
        for path in sorted(ROOT.glob("audit/*.py")) + sorted(ROOT.glob("settings/*.py")) + sorted(ROOT.glob("refresh/*.py")) + sorted(ROOT.glob("readme/*.py")) + sorted(ROOT.glob("tests/*.py")):
            count = len(path.read_text(encoding="utf-8").splitlines())
            self.assertLessEqual(count, MAX_LINES, "%s is %d lines. Split it." % (path.name, count))


if __name__ == "__main__":
    unittest.main()
