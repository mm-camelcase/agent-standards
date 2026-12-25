# agent-standards

One standard for how coding agents work in my repos, and a tool that checks every repo against it.

The advice on working with agents changes quickly. Keeping rules in many repos by hand does not last. So the shared parts live here, each with a source and a date, and the other repos hold only what is special to them.

## How it works

| Lives here | Lives in each repo |
| --- | --- |
| [STANDARD.md](STANDARD.md): the rules, each with its check and its public source | A thin `AGENTS.md`: commands, layers, limits |
| [shared/rules-block.md](shared/rules-block.md): ten lines of limits, the only text copied into every repo | `CLAUDE.md` with the one import line |
| [templates/](templates/): starting files for a repo | Its own layering test and `make check` |
| [audit/](audit/): a read-only tool that reports where each repo falls short | Its own threat model, `docs/SECURITY.md` |
| [SOURCES.md](SOURCES.md): what to read each month, and how a rule gets in or out | |

A rules file is advice to an agent. It cannot ensure anything. Where a rule must hold, the standard asks for a test or a lint rule that fails.

## Run the audit

It needs Python 3 and the `gh` command, signed in. It only reads.

```bash
python3 -m audit
```

```bash
python3 -m audit --only agentgate
```

```bash
python3 -m audit --local ../some-repo --tier A --stack java --strict
```

`--format checklist` prints a task list for a tracking issue. `--format json` prints the raw results.

## Bring a repo up to the standard

1. Copy `templates/AGENTS.md` to the repo root and replace every line in angle brackets. Keep the shared block as it is.
2. Copy `templates/CLAUDE.md` to the repo root.
3. For a tier A repo, also copy `templates/SECURITY.md` to `docs/SECURITY.md` and `templates/pull_request_template.md` to `.github/`.
4. Add `make check`, have CI run it, and add the layering test for the stack.
5. Run the audit on the checkout until it is clean.

## Status

| Part | State |
| --- | --- |
| The standard, version 1 | Done |
| Templates | Done |
| Audit tool, with tests | Done. 14 checks. Reads GitHub or a local checkout. |
| CI on this repo | Done. Runs `make check`. |
| Shared CI workflow that other repos call | Not built. It needs this repo to be public before public repos can call it. |
| Script to refresh the shared block in every repo | Not built. Done by hand for now. |
| Scheduled monthly audit | Not built. Run by hand for now. |
| Plugin with shared skills and hooks | Not built. |
| Repos that meet the standard | See the tracking issue. |

## Tiers

Each repo in [repos.json](repos.json) has a tier. Tier A is active code and gets every rule. Tier B is small demos. Tier C is documents and config. The table in [STANDARD.md](STANDARD.md) says which rules apply to each.
