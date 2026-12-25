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

## Known gaps

- No branch rule on this repo while it is private on a free plan.
- The audit checks that a layering test exists. It does not check that the test is a good one.
- The list of repos includes private repo names. Move them out before this repo is made public.
