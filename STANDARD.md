# The standard

Version 1, 25 December 2026.

Each rule has an ID, a reason, how it is checked, and a public source. The audit reports against the IDs. A rule with no source does not belong here.

## Tiers

Not every repo needs every rule. `repos.json` gives each repo a tier.

| Tier | What it is | Rules that apply |
| --- | --- | --- |
| A | Active code that agents change | All |
| B | Small demo with code | F1 to F7, E1, S2, S3 |
| C | Documents or config only | F1 to F3, F5 to F7, S2, S3, and a `## Rules` heading |

## Files

**F1. One rules file, named `AGENTS.md`, at the repo root.**
Why: it is the open format that most coding agents read. Source: [agents.md](https://agents.md/). Check: audit F1.

**F2. `CLAUDE.md` contains the line `@AGENTS.md`.**
Why: Claude Code reads `CLAUDE.md`. A sentence that points to another file does not load it. The import line does. Source: [Claude Code memory docs](https://code.claude.com/docs/en/memory). Check: audit F2.

**F3. `AGENTS.md` is at most 100 lines.**
Why: long files are followed less well and cost more on every task. Sources: [Claude Code memory docs](https://code.claude.com/docs/en/memory), [OpenAI harness engineering](https://openai.com/index/harness-engineering/), [Gloaguen and others, 2026](https://arxiv.org/abs/2602.11988). Check: audit F3.

**F4. The same five headings, in the same order: Commands, Layering, Rules, Done means, Pointers.**
Why: commands first, limits stated plainly, and the same shape everywhere so a person or an agent knows where to look. Source: [GitHub, lessons from 2,500 agent files](https://github.blog/ai-and-ml/github-copilot/how-to-write-a-great-agents-md-lessons-from-over-2500-repositories/). Check: audit F4.

**F5. The shared rules block is present, current and unedited.**
The block lives in `shared/rules-block.md`. It is the only text copied into every repo. Repo rules go under it, outside the markers.
Why: a few limits hold everywhere, in three tiers: always, ask first, never. Source: same GitHub post. Check: audit F5.

**F6. No hidden characters in any agent file.**
Agent files are `AGENTS.md`, `CLAUDE.md`, anything under `.claude/`, `.mcp.json`, and other tools' rule files.
Why: invisible characters can carry instructions that a reviewer cannot see. Source: [coverage of the 2025 rules file research](https://thehackernews.com/2025/03/new-rules-file-backdoor-attack-lets.html). Check: audit F6.

**F7. No template placeholders left in `AGENTS.md`.**
Why: a placeholder is a rule that says nothing. Check: audit F7.

**Write it by hand. Leave out what an agent can read from the code.**
Why: files written by a model lowered task success in testing, and repository overviews did not help agents find files. Source: [Gloaguen and others, 2026](https://arxiv.org/abs/2602.11988), [Claude Code best practices](https://code.claude.com/docs/en/best-practices). Check: by review.

## Enforcement

**E1. One check command with the same name everywhere: `make check`.**
It runs format, lint, tests and the layering test.
Why: an agent needs one command that returns pass or fail. Source: [Claude Code best practices](https://code.claude.com/docs/en/best-practices). Check: audit E1.

**E2. CI runs `make check`.**
Why: the agent, the owner and CI should mean the same thing by "it passes". Source: [OpenAI harness engineering](https://openai.com/index/harness-engineering/). Check: audit E2.

**E3. The layering rule is a test, not a sentence.**
Java: ArchUnit. Go: `depguard`. JavaScript and TypeScript: dependency-cruiser or a small import test. Python: import-linter or a small import test.
Prove the test can fail before you trust it: plant a forbidden import and see it reported.
Why: a rules file is context, not enforcement. Rules that must hold belong in code, with a failure message that says how to fix it. Sources: [Claude Code memory docs](https://code.claude.com/docs/en/memory), [OpenAI harness engineering](https://openai.com/index/harness-engineering/). Check: audit E3.

## Security

**S1. A one-page threat model at `docs/SECURITY.md`.**
Why: it tells the agent what matters here, so it is careful in the right places. Source: [Boris Cherny, December 2026](https://threadreaderapp.com/thread/2135821781680509089.html). Check: audit S1.

**S2. Every action in a workflow is pinned to a commit.**
Why: a tag can be moved to different code. GitHub calls the commit the safest reference. Source: [GitHub, reusing workflows](https://docs.github.com/en/actions/how-tos/reuse-automations/reuse-workflows). Check: audit S2.

**S3. Every workflow sets `permissions:`.**
Why: least privilege for the workflow token. Source: [Microsoft, securing CI/CD in an agentic world](https://www.microsoft.com/en-us/security/blog/2026/06/05/securing-ci-cd-in-agentic-world-claude-code-github-action-case). Check: audit S3.

**S4. A pull request template that asks what was checked and what was not.**
Why: a merge should not rest on the author's own summary. Source: [OWASP agentic list, human trust](https://genai.owasp.org/top-10-for-agentic-applications-2026/). Check: audit S4.

**An agent job in CI never has all three: untrusted input, secrets, and a way to send data out.**
Why: text in an issue or pull request can steer an agent. Source: [Microsoft, same post](https://www.microsoft.com/en-us/security/blog/2026/06/05/securing-ci-cd-in-agentic-world-claude-code-github-action-case). Check: by review. No workflow here runs an agent yet.

**New dependencies are "ask first".**
Why: models sometimes invent package names, and those names can be registered by an attacker. Source: [Socket, 2026](https://socket.dev/blog/slopsquatting-targets-across-frontier-llms). Check: in the shared block.

## Upkeep

**The standard is reviewed once a month against `SOURCES.md`.**
Why: the advice changes quickly. Check: the date at the top of `SOURCES.md`.

**Rules are removed as well as added.**
Why: advice written for older models becomes noise. Check: `CHANGELOG.md`.
