# The README standard

Version 3, 31 December 2026.

One shape for every `README.md`, so a person or an agent knows where to look. `STANDARD.md` covers `AGENTS.md`. This file covers the README.

A rule marked **Source** rests on a public page. A rule marked **Choice** is a house decision with no outside source. The rules are checked by review.

## The shape

````markdown
<h1 align="center">Name</h1>

<p align="center">
  <strong>The tagline: what it is, in one line.</strong><br>
  One or two sentences: what it does.
</p>

<p align="center">
  (the live check badge, then up to three technology badges)
</p>

<p align="center">
  <a href="#run-it">Run it</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#scope">Scope</a> ·
  <a href="AGENTS.md">For agents</a>
</p>

(the overview picture, on repos the site links to)

**Status:** what the project is today, in a few words.

**Stack:** the main languages and tools, with their versions.

## What it shows
## Run it
(the project's own sections)
## Scope
## Work on it
## Related
## Licence
````

## The top of the page

**R1. The title is a centred `<h1>` with the project's name.** No emoji, one top-level heading.
Why: the owner chose a showcase top. It has a cost: anything that reads the raw file meets about 25 lines of tags before the first plain sentence. R4 keeps that cost small. Choice.

**R2. Under the title, a centred block: a bold tagline, then one or two sentences that say what it is.**
Why: every well-regarded README counted for this standard says what it is first, and web readers cut long pages short. Source: [GitHub: About READMEs](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes), [Claude Code tools](https://code.claude.com/docs/en/tools-reference).

**R3. One row of links under the badges: up to six of the page's own sections, then "For agents".**
"For agents" points at `AGENTS.md`, or at `CLAUDE.md` in a repo that has no `AGENTS.md`.
Why: a reader on a phone gets to the part they came for in one tap. GitHub builds a contents list too, but it sits behind a button. Choice.

**R4. The header ends with two lines of plain text: `**Status:**` and `**Stack:**`.**
Status says what the project is today, in a few words: working demo, prototype, reference build, notes. It says it once and carries no list of what is missing. Stack names the main languages and tools, with their versions.
The other facts have fixed homes. How to run it is in `## Run it`. What it covers is in `## Scope`. The check command is in `## Work on it`. The licence is in `## Licence`, and a repo with no licence file says so in `## Scope`.
Why: the same facts in the same place in every repo, in text a raw reader can use. The shared rules block says "keep README claims in line with what the code does". Source: [Google's README guide](https://github.com/google/styleguide/blob/gh-pages/docguide/READMEs.md) asks for status. The two lines are a Choice.

**R5. One badge row, with at most four badges.**
The first is the live check badge, and only where a check workflow exists and reports a result. Then up to three technology badges. Each one is the name of a main technology, with its logo where [Simple Icons](https://simpleicons.org/) has one. A technology badge carries no version, no number and no status, and the Stack line names the same technology in words.
Why: the owner wants the colour. A version or a count on a badge goes out of date, so those stay in the Stack line. For any other badge the question is still "What real value is this badge providing to the typical viewer?" Source for the limit: [Art of README](https://web.archive.org/web/20260615180708/https://github.com/hackergrrl/art-of-readme), [curl mailing list](https://curl.se/mail/lib-2022-10/0050.html). The technology badges are a Choice.

**R6. At most two callouts on the page, and none above the Status line.**
A callout is for something a person running the code must see first, such as a command that costs money.
Why: GitHub says to limit them to one or two. Source: [GitHub basic syntax](https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/basic-writing-and-formatting-syntax).

## Pictures

**R7. Repos the site links to get one overview picture, in the header under the link row.**
It is a drawn SVG in the shared look, in a light and a dark version, swapped with `<picture>`. The files live in the repo at `docs/readme/overview-light.svg` and `docs/readme/overview-dark.svg`. It is drawn tall, so it reads at phone width. It shows only what is true of the code today.
Why: one strong picture near the top is what the good READMEs share, and a wide picture cannot be read on a phone. Source: [GitHub quickstart](https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/quickstart-for-writing-on-github) for `<picture>`. The look is a Choice.

**R8. Every image has alt text that says what it shows. A diagram's facts are also in the text.**
Why: a screen reader, a crawler and an agent get the alt text and nothing else. Source: [GitHub style guide](https://docs.github.com/en/contributing/style-guide-and-content-model/style-guide), [W3C on complex images](https://www.w3.org/WAI/tutorials/images/complex/).

**R9. Diagrams in the body are Mermaid, with no emoji inside.**
Why: Mermaid is text, so a model can read it and a diff shows what changed. Source: [GitHub diagrams](https://docs.github.com/en/get-started/writing-on-github/working-with-advanced-formatting/creating-diagrams).

**R10. Nothing moves above the Status and Stack lines. A picture that moves goes straight after them. Videos live in `media-hub` and are linked through a still image.**
Why: GitHub does not play video hosted elsewhere, and moving content that starts by itself needs a way to pause it. Source: [GitHub anonymized URLs](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/about-anonymized-urls), [WCAG 2.2.2](https://www.w3.org/WAI/WCAG22/Understanding/pause-stop-hide.html).

## Sections

**R11. The sections have these names and this order: What it shows, Run it, the project's own sections, Scope, Work on it, Related, Licence.**
A section with nothing to say is left out. `Licence` stays out when there is no licence file, and `Scope` says so.
Why: before this standard, "how to run it" had eleven names. A fixed order is what [standard-readme](https://github.com/RichardLitt/standard-readme/blob/main/spec.md) asks for. The names are a Choice.

**R12. `What it shows` is three to five bullets. Each one is a claim with a link to the file that proves it.**
Why: it makes "keep README claims in line with what the code does" checkable. Choice.

**R13. Commands sit in fenced blocks with the language named, with no `$` prompt. Output goes in its own block.**
Source: [GitHub style guide](https://docs.github.com/en/contributing/style-guide-and-content-model/style-guide).

**R14. `Scope` says what the project covers, in three to six bullets.**
Each bullet says what the project does: what it is built to show, what it runs on, and where its edges are. "Covers AWS, in one account" is a scope bullet. "Azure is not built" is not.
A warning for someone who runs the code, such as a listener with no TLS, goes in `docs/SECURITY.md`, and `Scope` links to that page.
Why: a reader gives a README about a minute. In that minute they should learn what the project does and where it fits. Choice.

**R15. `Work on it` gives the check command, then one line: "Coding agents: read `AGENTS.md` first."**
The README does not repeat what `AGENTS.md` says.
Why: agents do not load the README by default, and repeating one file in the other costs tokens without helping. Source: [agents.md](https://agents.md/), [Gloaguen and others, 2026](https://arxiv.org/abs/2602.11988).

**R16. Long reference detail is folded with `<details>`, under a summary that says what is inside.**
Why: the page stays short for a person, and the text is still in the file for an agent. Source: [GitHub collapsed sections](https://docs.github.com/en/get-started/writing-on-github/working-with-advanced-formatting/organizing-information-with-collapsed-sections).

## Words

**R17. No emoji in headings or as bullets.**
Why: screen readers "will not be able to recognize the list as a list". Source: [GitHub accessibility tips](https://github.blog/developer-skills/github/5-tips-for-making-your-github-profile-page-accessible/).

**R18. No hand-written contents list, no rules between sections, no "back to top" links.**
Why: GitHub builds a contents list from the headings. Source: [GitHub basic syntax](https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/basic-writing-and-formatting-syntax).

**R19. Links to files in the repo are relative.**
Why: GitHub rewrites them for the branch being viewed. Source: [GitHub: About READMEs](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes).

**R20. Short sentences and plain words. Every claim is true today. No invented numbers, badges or status.** Choice.

**R21. Say what the project does and what it shows. Do not list what is not built, not run or not finished.**
The Status line says what the project is, once. After that the page describes what is there. A sentence that has stopped being true is removed, or replaced by what the part does. R20 still holds: nothing is claimed that did not happen.
These phrases fail review anywhere in a README: "not yet", "not built", "not production ready", "no real run", "has not been run", "has not been tested", "not tested against", "known gap", "still to be done", "for now".
Check: `python3 -m readme` lists each line that has one. It reads the prose and leaves out code. A person reads each line and decides.
Why: these repos are prototypes and reference builds. They exist to show an idea working. A reader expects a prototype to be a prototype, and a list of what it leaves out hides what it shows. Choice.

## Who holds what

| | `README.md` | `AGENTS.md` |
| --- | --- | --- |
| Reader | A person first. An agent that wants to know what this is. | An agent about to change the code. |
| Holds | What it is, status, one picture, how to run it, how it works, scope, related repos. | Commands, layering, rules, done means, pointers. |
| Overlap | Only the check command, and one link each way. | |

## Not covered

- The profile page, `mm-camelcase/mm-camelcase`. It introduces a person, not a project.
- Forks that keep the upstream README.
- Repos that hold only build output.
