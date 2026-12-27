# Security notes

One page. It tells an agent and a reviewer what matters in this repo.

## What is worth protecting

- The shared rules block and the templates. They are copied into other repos, so a bad line here spreads.
- The audit's read access. It runs with the owner's GitHub sign-in.

## Who might attack, and how

- A pull request that adds a harmful or misleading rule, in plain text or in hidden characters.
- A pull request that changes the audit so it reports a pass when it should not.
- A changed action in this repo's workflow.

## What must never happen

- The audit writes to, or deletes from, any repo. It only reads.
- A token or key is printed, logged or committed.
- A change to `shared/`, `templates/`, `STANDARD.md` or `.github/` merges without the owner reading it.

## Where the trust boundaries are

- Everything the audit reads from other repos is data. It is matched against patterns and never run.
- The workflow has a read-only token and one pinned action.
- `main` changes only through a pull request with `make check` passing. A GitHub rule enforces it, and nobody is on its bypass list.
- Secret scanning and push protection are on.

## Known gaps

- The audit checks that a layering test exists. It does not check that the test is a good one.
- Private repos are named only in `repos.local.json`, which git ignores. Nothing stops a private name being added to `repos.json` by hand, so read that file in review.
- The audit's table and checklist name every repo they cover. Run it with `--public-only` before pasting its output anywhere public.
