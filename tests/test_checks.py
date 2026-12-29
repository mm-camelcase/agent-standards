import unittest
from dataclasses import replace

from audit import checks
from audit.checks import FAIL, NA, PASS, Standard

BLOCK = """<!-- agent-standards:rules v2 -->
- Always: one.
- Never: two.
<!-- agent-standards:end -->"""
STD = Standard(block_version=2, block_body="- Always: one.\n- Never: two.", placeholders=frozenset({"<repo>"}))

GOOD = """# demo: agent guide

## Commands
- `make check`

## Layering
- a -> b

## Rules

%s
- A repo rule.

## Done means
- passes

## Pointers
- docs
""" % BLOCK


class FakeRepo:
    def __init__(self, files, settings=None):
        self.files = files
        self.found = settings

    def paths(self):
        return frozenset(self.files)

    def read(self, path):
        return self.files.get(path)

    def settings(self):
        return self.found


def status(fn, files, tier="A", stack="other"):
    return fn(FakeRepo(files), tier, stack, STD).status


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


def setting(fn, **changes):
    return fn(FakeRepo({}, dict(ALL_ON, **changes)), "A", "other", STD).status


class FileChecks(unittest.TestCase):
    def test_f1_needs_agents_at_root(self):
        self.assertEqual(status(checks.f1, {"AGENTS.md": GOOD}), PASS)
        self.assertEqual(status(checks.f1, {"docs/AGENTS.md": GOOD}), FAIL)

    def test_f2_needs_the_import_line_not_a_sentence(self):
        self.assertEqual(status(checks.f2, {"CLAUDE.md": "@AGENTS.md\n"}), PASS)
        self.assertEqual(status(checks.f2, {"CLAUDE.md": "# Notes\n\n@AGENTS.md\n\n## Claude\n- x\n"}), PASS)
        self.assertEqual(status(checks.f2, {"CLAUDE.md": "Use `AGENTS.md` as the canonical file.\n"}), FAIL)
        self.assertEqual(status(checks.f2, {"CLAUDE.md": "See [AGENTS.md](AGENTS.md).\n"}), FAIL)
        self.assertEqual(status(checks.f2, {"CLAUDE.md": "```\n@AGENTS.md\n```\n"}), FAIL)
        self.assertEqual(status(checks.f2, {"AGENTS.md": GOOD}), FAIL)

    def test_f3_line_cap(self):
        self.assertEqual(status(checks.f3, {"AGENTS.md": "x\n" * 100}), PASS)
        self.assertEqual(status(checks.f3, {"AGENTS.md": "x\n" * 101}), FAIL)
        self.assertEqual(status(checks.f3, {}), NA)

    def test_f4_headings_present_and_in_order(self):
        self.assertEqual(status(checks.f4, {"AGENTS.md": GOOD}), PASS)
        swapped = GOOD.replace("## Commands", "## X").replace("## Pointers", "## Commands").replace("## X", "## Pointers")
        self.assertEqual(status(checks.f4, {"AGENTS.md": swapped}), FAIL)
        self.assertEqual(status(checks.f4, {"AGENTS.md": GOOD.replace("## Layering", "## Layout")}), FAIL)

    def test_f4_tier_c_needs_only_rules(self):
        self.assertEqual(status(checks.f4, {"AGENTS.md": "# x\n\n## Rules\n- a\n"}, tier="C"), PASS)
        self.assertEqual(status(checks.f4, {"AGENTS.md": "# x\n\n## Notes\n- a\n"}, tier="C"), FAIL)

    def test_f4_ignores_headings_inside_code_fences(self):
        fenced = GOOD.replace("## Layering", "```\n## Layering\n```")
        self.assertEqual(status(checks.f4, {"AGENTS.md": fenced}), FAIL)

    def test_f5_block_present_current_and_unedited(self):
        self.assertEqual(status(checks.f5, {"AGENTS.md": GOOD}), PASS)
        self.assertEqual(status(checks.f5, {"AGENTS.md": GOOD.replace(BLOCK, "")}), FAIL)
        self.assertEqual(status(checks.f5, {"AGENTS.md": GOOD.replace("rules v2", "rules v1")}), FAIL)
        self.assertEqual(status(checks.f5, {"AGENTS.md": GOOD.replace("- Never: two.", "- Never: three.")}), FAIL)
        self.assertEqual(status(checks.f5, {"AGENTS.md": GOOD.replace("- Never: two.", "- Never: two.  ")}), PASS)

    def test_f6_finds_hidden_characters_in_agent_files_only(self):
        self.assertEqual(status(checks.f6, {"AGENTS.md": GOOD}), PASS)
        self.assertEqual(status(checks.f6, {"AGENTS.md": GOOD + "be nice\u200b\u202e\n"}), FAIL)
        self.assertEqual(status(checks.f6, {".claude/rules/api.md": "ok\U000e0041\n"}), FAIL)
        self.assertEqual(status(checks.f6, {"sub/CLAUDE.md": "soft\u00adhyphen\n"}), FAIL)
        self.assertEqual(status(checks.f6, {"README.md": "x\u200b\n"}), PASS)

    def test_f6_allows_a_leading_byte_order_mark_and_normal_text(self):
        self.assertEqual(checks.hidden_chars("\ufeffhello"), [])
        self.assertEqual(checks.hidden_chars("caf\u00e9 \u2192 \u2014 ok"), [])
        self.assertEqual(checks.hidden_chars("a\nb\u200d"), [(2, "U+200D")])

    def test_f7_template_placeholders(self):
        self.assertEqual(status(checks.f7, {"AGENTS.md": GOOD}), PASS)
        self.assertEqual(status(checks.f7, {"AGENTS.md": GOOD.replace("# demo", "# <repo>")}), FAIL)

    def test_placeholders_skip_html_comments(self):
        found = checks.placeholders_in("# <repo>\n<!-- a comment -->\n`<command>`\n")
        self.assertEqual(found, frozenset({"<repo>", "<command>"}))


class EnforcementChecks(unittest.TestCase):
    def test_e1_make_check(self):
        self.assertEqual(status(checks.e1, {"Makefile": "check: test\n\ntest:\n\tgo test ./...\n"}), PASS)
        self.assertEqual(status(checks.e1, {"Makefile": "test:\n\tgo test\n"}), FAIL)
        self.assertEqual(status(checks.e1, {}), FAIL)

    def test_e2_ci_runs_make_check(self):
        wf = ".github/workflows/ci.yml"
        self.assertEqual(status(checks.e2, {wf: "steps:\n  - run: make check\n"}), PASS)
        self.assertEqual(status(checks.e2, {wf: "steps:\n  - run: mvn verify\n"}), FAIL)

    def test_e2_accepts_a_pinned_call_to_the_shared_workflow(self):
        ours = "someone/agent-standards/.github/workflows/make-check.yml"
        std = replace(STD, shared_ci=ours)
        sha = "a" * 40

        def result(line, standard=std):
            text = "jobs:\n  check:\n    %s\n" % line
            return checks.e2(FakeRepo({".github/workflows/ci.yml": text}), "A", "other", standard).status

        self.assertEqual(result("uses: %s@%s" % (ours, sha)), PASS)
        self.assertEqual(result("uses: '%s@%s' # main" % (ours, sha)), PASS)
        self.assertEqual(result("uses: %s@main" % ours), FAIL)
        self.assertEqual(result("# uses: %s@%s" % (ours, sha)), FAIL)
        self.assertEqual(result("uses: %s@%s" % (ours.replace("someone", "stranger"), sha)), FAIL)
        self.assertEqual(result("uses: %s@%s" % (ours.replace("make-check", "other"), sha)), FAIL)
        self.assertEqual(result("uses: %s@%s" % (ours, sha), STD), FAIL)

    def test_e3_layering_test_by_stack(self):
        self.assertEqual(status(checks.e3, {"src/test/java/x/ArchitectureTest.java": ""}, stack="java"), PASS)
        self.assertEqual(status(checks.e3, {"src/test/java/x/TaskTest.java": ""}, stack="java"), FAIL)
        self.assertEqual(status(checks.e3, {".golangci.yml": "linters:\n  enable:\n    - depguard\n"}, stack="go"), PASS)
        self.assertEqual(status(checks.e3, {".golangci.yml": "linters:\n  default: none\n"}, stack="go"), FAIL)
        self.assertEqual(status(checks.e3, {".dependency-cruiser.cjs": ""}, stack="js"), PASS)
        self.assertEqual(status(checks.e3, {"tests/layering.test.ts": ""}, stack="js"), PASS)
        self.assertEqual(status(checks.e3, {"test/layering.test.js": ""}, stack="js"), PASS)
        self.assertEqual(status(checks.e3, {"tests/other.test.js": ""}, stack="js"), FAIL)
        self.assertEqual(status(checks.e3, {"package.json": "{}"}, stack="js"), FAIL)
        self.assertEqual(status(checks.e3, {"tests/test_layering.py": ""}, stack="python"), PASS)
        self.assertEqual(status(checks.e3, {"tests/test_x.py": ""}, stack="python"), FAIL)
        self.assertEqual(status(checks.e3, {}, stack="other"), NA)


class SecurityChecks(unittest.TestCase):
    WF = ".github/workflows/ci.yml"

    def test_s1_threat_model(self):
        self.assertEqual(status(checks.s1, {"docs/SECURITY.md": "x"}), PASS)
        self.assertEqual(status(checks.s1, {"SECURITY.md": "x"}), FAIL)

    def test_s2_actions_pinned_to_a_commit(self):
        sha = "a" * 40
        self.assertEqual(status(checks.s2, {self.WF: "    - uses: actions/checkout@%s # v4\n" % sha}), PASS)
        self.assertEqual(status(checks.s2, {self.WF: "    - uses: actions/checkout@v4\n"}), FAIL)
        self.assertEqual(status(checks.s2, {self.WF: "      uses: ./.github/workflows/x.yml\n"}), PASS)
        self.assertEqual(status(checks.s2, {self.WF: "    - uses: $/.github/actions/home\n"}), PASS)
        self.assertEqual(status(checks.s2, {self.WF: "    - uses: 'org/act@main'\n"}), FAIL)
        self.assertEqual(status(checks.s2, {}), NA)

    def test_s3_every_workflow_sets_permissions(self):
        self.assertEqual(status(checks.s3, {self.WF: "permissions:\n  contents: read\njobs: {}\n"}), PASS)
        self.assertEqual(status(checks.s3, {self.WF: "jobs:\n  a:\n    permissions:\n      contents: read\n"}), PASS)
        self.assertEqual(status(checks.s3, {self.WF: "jobs: {}\n"}), FAIL)
        self.assertEqual(status(checks.s3, {}), NA)

    def test_s4_pull_request_template(self):
        self.assertEqual(status(checks.s4, {".github/PULL_REQUEST_TEMPLATE.md": "x"}), PASS)
        self.assertEqual(status(checks.s4, {}), FAIL)


class SettingsChecks(unittest.TestCase):
    def test_a_checkout_has_no_settings_so_nothing_applies(self):
        for fn in (checks.g1, checks.g2, checks.g3, checks.g4, checks.g5):
            self.assertEqual(status(fn, {}), NA, fn.__name__)

    def test_every_switch_on_passes(self):
        for fn in (checks.g1, checks.g2, checks.g3, checks.g4, checks.g5):
            self.assertEqual(setting(fn), PASS, fn.__name__)

    def test_g1_merged_branches_are_deleted(self):
        self.assertEqual(setting(checks.g1, delete_branch_on_merge=False), FAIL)

    def test_g2_dependency_alerts(self):
        self.assertEqual(setting(checks.g2, dependency_alerts=False), FAIL)
        self.assertEqual(setting(checks.g2, dependency_alerts=False, public=False), FAIL)

    def test_g3_needs_both_scanning_and_push_protection(self):
        self.assertEqual(setting(checks.g3, secret_scanning=False), FAIL)
        self.assertEqual(setting(checks.g3, push_protection=False), FAIL)

    def test_g4_vulnerability_reporting(self):
        self.assertEqual(setting(checks.g4, vulnerability_reporting=False), FAIL)

    def test_g3_to_g5_do_not_apply_to_a_private_repo(self):
        for fn in (checks.g3, checks.g4, checks.g5):
            self.assertEqual(setting(fn, public=False, secret_scanning=False, vulnerability_reporting=False, rules=[]), NA, fn.__name__)

    def test_g5_needs_an_active_rule_on_the_default_branch(self):
        self.assertEqual(setting(checks.g5, rules=[]), FAIL)
        self.assertEqual(setting(checks.g5, rules=[dict(RULE, active=False)]), FAIL)
        self.assertEqual(setting(checks.g5, rules=[dict(RULE, default_branch=False)]), FAIL)

    def test_g5_fails_a_rule_that_can_be_bypassed(self):
        self.assertEqual(setting(checks.g5, rules=[dict(RULE, bypass=1)]), FAIL)

    def test_g5_needs_all_three_parts(self):
        for kind in ("deletion", "non_fast_forward", "pull_request"):
            partial = dict(RULE, types=[t for t in RULE["types"] if t != kind])
            self.assertEqual(setting(checks.g5, rules=[partial]), FAIL, kind)

    def test_g5_accepts_the_parts_spread_over_two_rules(self):
        first = dict(RULE, types=["pull_request"])
        second = dict(RULE, types=["deletion", "non_fast_forward"])
        self.assertEqual(setting(checks.g5, rules=[first, second]), PASS)


class Tiers(unittest.TestCase):
    def test_a_skipped_check_is_not_applied(self):
        repo = FakeRepo({}, dict(ALL_ON, delete_branch_on_merge=False))
        results = {r.check: r.status for r in checks.run_all(repo, "A", "other", STD, skip=("G1",))}
        self.assertEqual(results["G1"], NA)
        results = {r.check: r.status for r in checks.run_all(repo, "A", "other", STD)}
        self.assertEqual(results["G1"], FAIL)

    def test_checks_outside_the_tier_are_not_applied(self):
        results = {r.check: r.status for r in checks.run_all(FakeRepo({}), "C", "other", STD)}
        for check_id in ("E1", "E2", "E3", "S1", "S4"):
            self.assertEqual(results[check_id], NA)
        self.assertEqual(results["F1"], FAIL)

    def test_a_complete_repo_passes_everything(self):
        files = {
            "AGENTS.md": GOOD,
            "CLAUDE.md": "@AGENTS.md\n",
            "Makefile": "check:\n\ttrue\n",
            ".github/workflows/ci.yml": "permissions:\n  contents: read\nsteps:\n  - uses: a/b@%s\n  - run: make check\n" % ("b" * 40),
            ".github/pull_request_template.md": "x",
            "docs/SECURITY.md": "x",
            "src/test/java/ArchitectureTest.java": "",
        }
        results = checks.run_all(FakeRepo(files), "A", "java", STD)
        self.assertEqual([r for r in results if r.status == FAIL], [])


if __name__ == "__main__":
    unittest.main()
