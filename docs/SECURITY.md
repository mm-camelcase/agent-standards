# Security notes

One page. It tells an agent and a reviewer what matters in this repo.

## What is worth protecting

- The shared rules block and the templates. They are copied into other repos, so a bad line here spreads.
- The shared CI workflow. Other repos can run it, so a bad line there runs in their CI. They pin it to a commit, so a change reaches them only when they move the pin.
- The audit's read access. It runs with the owner's GitHub sign-in.
- The settings tool's write access. With `--apply` it changes settings on other repos, with the same sign-in.

## Who might attack, and how

- A pull request that adds a harmful or misleading rule, in plain text or in hidden characters.
- A pull request that changes the audit so it reports a pass when it should not.
- A changed action in this repo's workflow.
- A pull request that teaches the settings tool to switch a protection off.

## What must never happen

- The audit writes to, or deletes from, any repo. It only reads.
- The settings tool switches a protection off, deletes anything, or changes a repo's files. It only switches settings on, and only with `--apply`.
- The refresh command writes to anything but `AGENTS.md` in the checkout it is given, runs a program or uses the network. Tests check this.
- A token or key is printed, logged or committed.
- A change to `shared/`, `templates/`, `STANDARD.md` or `.github/` merges without the owner reading it.

## Where the trust boundaries are

- Everything the audit reads from other repos is data. It is matched against patterns and never run.
- Every workflow has a read-only token, and every action is pinned to a commit. The shared workflow runs the calling repo's code, with that repo's read-only token and no secret. The monthly audit reads other public repos with its token, and puts what it finds in its run summary only.
- Only `settings/github.py` sends a write to GitHub. Tests fail if another file runs a program, if the audit imports the tool, or if that file holds a call that switches something off.
- `main` changes only through a pull request with `make check` passing. A GitHub rule enforces it, and nobody is on its bypass list.
- Secret scanning and push protection are on.

## Known gaps

- A line added to `baseline.json` hides a gap from the monthly audit. Read that file in review.
- The monthly audit does not check GitHub settings, because its token cannot see them.
- The audit checks that a layering test exists. It does not check that the test is a good one.
- The settings tool trusts `repos.json` for which repos to change and which checks to skip. Read that file in review.
- The rule on the main branch is imported by hand. The audit checks that it is there, not who set it.
- A rule on a branch cannot tell the owner from an agent that uses the owner's sign-in.
- Private repos are named only in `repos.local.json`, which git ignores. Nothing stops a private name being added to `repos.json` by hand, so read that file in review.
- The audit's table and checklist name every repo they cover. Run it with `--public-only` before pasting its output anywhere public.
