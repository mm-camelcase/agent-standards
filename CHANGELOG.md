# Changelog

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
