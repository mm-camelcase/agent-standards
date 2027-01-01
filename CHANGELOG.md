# Changelog

## 2027-01-01

- New command, `python3 -m readme`. It lists each README line that uses a phrase rule R21 rules out, for every repo in `repos.json` or for one checkout with `--local`. It reads the prose and leaves out code. It only reads, and it exits 0 unless `--strict` is given: a person reads each line and decides. It is a check of its own and is not one of the audit's 19.
- Rule R21's list: "known gaps" becomes "known gap", which covers both, and "has not been tested" is added. A test keeps the list in the rule and the list in the code the same.

## 2026-12-31

- README standard version 3. `Limits` becomes `Scope`: three to six bullets that say what the project covers. The Status line says what the project is, once. Warnings for someone who runs the code go in `docs/SECURITY.md`.
- New rule R21: a README says what the project does and what it shows, with a short list of phrases that fail review.
- This repo's README follows the new shape.

## 2026-12-29

- New command, `python3 -m refresh <path>`. It rewrites the shared rules block in a local checkout's `AGENTS.md` and nothing else. `--check` and `--dry-run` change nothing. It shares its definition of the block with check F5.
- F5 reports a start marker with no end marker before the next start as a missing block. It called that an edited block before. It fails either way.
- New monthly audit, `.github/workflows/monthly-audit.yml`. It runs on a schedule and on demand, reads the public repos, and writes only to its own run summary. It fails when a repo fails a check that is not in `baseline.json`.
- New audit options: `--baseline` compares with a file of known gaps, `--format baseline` writes one, and `--files-only` leaves out the G checks.
- New shared workflow, `.github/workflows/make-check.yml`. Another repo calls it at a pinned commit to run its own `make check`. `.github/workflows/shared-ci-test.yml` calls it from this repo, once for each set-up.
- E2 accepts a call to that workflow, if it is pinned to a commit. Its address is `shared_ci` in `repos.json`.

## 2026-12-28

- Standard version 2: five rules for GitHub settings, G1 to G5. Merged branches are deleted, dependency alerts are on, secret scanning and push protection are on, private vulnerability reporting is on, and the main branch has a rule with nobody on its bypass list.
- The audit has 19 checks. The five new ones read a repo's settings from GitHub with GET requests. On a checkout on disk they do not apply.
- New settings tool, `python3 -m settings`. It lists the settings that are off and, with `--apply`, switches G1 to G4 on. `settings/github.py` is the only file that writes to GitHub, and a test fails if it could switch anything off.
- `repos.json` can skip a check for a repo, with the reason beside it. Three repos do.
- The rule for the main branch is in `settings/rule-main.json`, to import by hand. The tool does not set it yet.

## 2026-12-27

- Licence added: Apache 2.0, in `LICENSE`. The README has a Licence section, and a test keeps it in line with the file.
- The repo is public. `main` now has a branch rule: pull request only, `make check` must pass, no bypass. Secret scanning and push protection are on. `docs/SECURITY.md` says so, and the known gap about the missing rule is gone.
- The README no longer links to a tracking issue. The issue named private repos and moved to a private repo.
- Private repos moved out of `repos.json`. The audit reads them from `repos.local.json`, which git ignores, when that file exists. `--public-only` leaves them out of a run.

## 2026-12-26

- README standard version 2, in `README-STANDARD.md`: one shape for every README. A centred header with a tagline, a badge row and a link row, then Status and Stack as two lines of text. It is checked by review. Version 1, a table of facts under a plain title, was drafted the same day and was never merged.
- This README moved to that shape. Its three badges that stated a count or a fact are gone, and one technology badge is in the badge row. The test line that kept one of the old badges in step is replaced by one that fails if a badge carries a number or a label.

## 2026-12-25

- Standard version 1: seven file rules, three enforcement rules, four security rules.
- E3 accepts a small import test (`tests/layering.test.js` or `.ts`) for JavaScript and TypeScript, so a repo with no dependencies can keep none. E3 now also says to prove the test can fail.
- Shared rules block version 1.
- Templates for `AGENTS.md`, `CLAUDE.md`, `docs/SECURITY.md` and the pull request template.
- Audit tool with 14 checks.
- Watch list of sources, all read on this date.
- README rewritten around an overview diagram. Tests keep its tables in line with the code.
