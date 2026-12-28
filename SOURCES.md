# Sources and upkeep

Last full read: 25 December 2026.

## Watch list

| Source | What it is for |
| --- | --- |
| [Claude Code docs: memory](https://code.claude.com/docs/en/memory) | How rules files load. Imports, path rules, size. |
| [Claude Code docs: best practices](https://code.claude.com/docs/en/best-practices) | What belongs in a rules file. Hooks against instructions. |
| [Claude Code docs: security](https://code.claude.com/docs/en/security) | Built-in protections and their limits. |
| [Claude Code docs: plugins](https://code.claude.com/docs/en/plugins) | Sharing skills and hooks across repos. |
| [agents.md](https://agents.md/) | The file format and which tools read it. |
| [OpenAI Codex: AGENTS.md guide](https://developers.openai.com/codex/guides/agents-md) | How another agent finds and merges rules files. |
| [OpenAI: harness engineering](https://openai.com/index/harness-engineering/) | Layering enforced by tests. Short rules file as a map. |
| [GitHub: lessons from 2,500 agent files](https://github.blog/ai-and-ml/github-copilot/how-to-write-a-great-agents-md-lessons-from-over-2500-repositories/) | What good rules files contain. |
| [Gloaguen and others: Evaluating AGENTS.md](https://arxiv.org/abs/2602.11988) | Measured effect of rules files on real tasks. |
| [OWASP Top 10 for Agentic Applications](https://genai.owasp.org/top-10-for-agentic-applications-2026/) | The threat list. |
| [Microsoft: securing CI/CD in an agentic world](https://www.microsoft.com/en-us/security/blog/2026/06/05/securing-ci-cd-in-agentic-world-claude-code-github-action-case) | Agents inside workflows. |
| [GitHub docs: best practices for repositories](https://docs.github.com/en/repositories/creating-and-managing-repositories/best-practices-for-repositories) | Which repo settings to switch on. |
| [GitHub docs: about rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets) | Rules on a branch, and which plans enforce them. |
| [OpenSSF Scorecard checks](https://github.com/ossf/scorecard/blob/main/docs/checks.md) | What an outside scorer looks for in a repo. |
| [Boris Cherny's threads](https://threadreaderapp.com/thread/2135821781680509089.html) | How the tool's author uses it. Read through a mirror. |

## Monthly review

1. Read each source for changes since the date at the top.
2. Compare with `STANDARD.md`. Note anything new, changed or withdrawn.
3. Open one pull request with the proposed changes. Each change links its source.
4. The owner approves or rejects. Nothing merges on an agent's say.
5. Update the date at the top and add a line to `CHANGELOG.md`.

## How a rule gets in

- It has a public source, or it answers a problem seen in one of these repos.
- If it can be a check, it is a check. Prose is the last resort.
- It is dated.

## How a rule gets out

- Its source withdraws it, or the tools now do it by themselves.
- It has not caught or prevented anything and nobody can say why it is there.
