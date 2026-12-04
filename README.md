<p align="center">
  <img src="assets/banner.svg" alt="Smart Assistant Organizer: your AI assistant never loses your projects" width="100%">
</p>

<p align="center">
  <a href="https://github.com/khdrgdo/smart-assistant-organizer/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/khdrgdo/smart-assistant-organizer/actions/workflows/ci.yml/badge.svg"></a>
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-blue.svg"></a>
  <img alt="Python 3.9+" src="https://img.shields.io/badge/python-3.9%2B-blue.svg">
  <img alt="Zero dependencies" src="https://img.shields.io/badge/dependencies-0-brightgreen.svg">
  <img alt="No telemetry" src="https://img.shields.io/badge/telemetry-none-brightgreen.svg">
</p>

<p align="center"><b>English</b> · <a href="README.ar.md">العربية</a></p>

> **Community project.** Smart Assistant Organizer is an independent, open-source project made by the community. It is **not** an official Instinct product and is not affiliated with or endorsed by Instinct. It works with any AI assistant.

# Smart Assistant Organizer

**Your AI assistant never loses your projects. And it never reads more than a fixed budget to find them.**

The example workspace costs your assistant about **1.2k tokens per session** (`organizer budget`, estimated as characters / 4). Run it on your own folder and see your bill.

Chat is a bad place to keep plans. Details scroll away, the assistant forgets, and you can no longer tell where a project stands. Smart Assistant Organizer moves the memory out of the chat and into a folder of plain Markdown files that you and your assistant both read and update.

Made for use with [Instinct](https://instinct.com): it keeps your projects organized while you work with Instinct, so they do not get lost in the chat. It works just as well with any other AI assistant.

- **A context budget it enforces.** By default `AGENTS.md` stays under 200 lines, `STATUS.md` under 80 and each project under 150 (configurable in `.organizer.toml`). `organizer check` warns when a file grows past it and `organizer budget` shows the estimated tokens an assistant reads per session.
- **One page to start from.** `STATUS.md` lists every project, its state, who is waiting on whom, and the next step.
- **One file per project.** Now, Agreed, Decisions, Waiting, Next step. Short and dated.
- **A rule book the assistant follows.** `AGENTS.md` tells any assistant how to read, update, and verify the files.
- **Guard rails against rot.** `organizer check` catches stale projects, a `STATUS.md` that was not refreshed, and broken decision history.
- **Private by design.** No network calls, no telemetry, no account. A scan (`organizer guard`) keeps personal data out of anything you share.
- **English and Arabic.** Full templates, instructions, and a right-to-left status page.

<p align="center">
  <img src="assets/status-page.png" alt="The generated status page: three fictional projects with state, next step and what each side is waiting on" width="860">
</p>

<p align="center">
  <img src="assets/1-demo.gif" alt="Terminal demo: status, touch with a partial name, budget and doctor on the example workspace" width="860">
</p>

## Quick start

You need Python 3.9 or newer. There is nothing else to install.

```bash
pipx install git+https://github.com/khdrgdo/smart-assistant-organizer   # or: uv tool install git+https://github.com/khdrgdo/smart-assistant-organizer
organizer init my-workspace            # add --lang ar for Arabic
cd my-workspace
organizer new "My first project"
```

Then tell your assistant: **"Read AGENTS.md in this folder and follow it."**

That is all. From now on the assistant opens `STATUS.md`, picks up where you stopped, and writes down what you agree on.

No Python? Copy the folder [`examples/workspace-en`](examples/workspace-en) (or `workspace-ar`), delete the example projects, and edit the files by hand. The format is just Markdown. See [docs/quickstart.md](docs/quickstart.md).

## What a day looks like

```text
You:        Where did we stop on the garden plan?
Assistant:  (reads STATUS.md, then projects/community-garden-plan.md)
            Last updated 2026-03-18. The council offered to pay for the water line, so we
            moved to a water line plus two rain barrels (D3). Waiting on you: the signed
            lot permit. Next step: you send the permit request by 2026-03-25.

You:        Budget cap is 1,500. Not sure about the grant yet.
Assistant:  (edits the Agreed section, marks the grant "unconfirmed", sets updated, runs
            `organizer check`, and tells you which file changed and what it wrote)
```

A project file is a small Markdown file with a few fixed sections:

```markdown
---
title: Community Garden Plan
status: active
updated: 2026-03-18
review_days: 14
---
# Community Garden Plan

## Now
The council approved the empty lot. We are choosing the layout and a budget.

## Decisions
- D2 2026-03-11: Rain barrels instead of a water line. [superseded by D3]
- D3 2026-03-18 (supersedes D2): Water line plus two rain barrels. Why: the council pays the connection.

## Waiting
- [ ] me: Ask the council for the signed lot permit
- [ ] assistant: Draft the volunteer sign-up form

## Next step
Me: send the permit request to the council by 2026-03-25.
```

See the whole thing filled in: [`examples/workspace-en`](examples/workspace-en) and [`examples/workspace-ar`](examples/workspace-ar). Every name in them is fictional.

## Works with any assistant

| Your assistant can... | What to do |
|---|---|
| Read and edit files, run commands (coding agents, desktop assistants) | Point it at the folder. It follows `AGENTS.md` and can run the `organizer` helpers. |
| Read and edit files only | Same. It edits by hand and refreshes the table in `STATUS.md`. |
| Only chat (a phone chat app, a web chat) | Paste `STATUS.md` and the one project file into the chat. The assistant gives you exact text to paste back. It must not claim anything is saved. |

`organizer init --agents claude,gemini,copilot` also writes tiny pointer files (`CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md`) that say "read `AGENTS.md`". The rules live in one place, so they cannot drift apart. More in [docs/protocol.md](docs/protocol.md).

## Why another memory tool?

File-based assistant memory has well-documented failure modes. We read the complaints and designed around them. Details and sources are in [docs/why.md](docs/why.md).

| Known problem | What Smart Assistant Organizer does |
|---|---|
| The assistant re-reads every memory file each time, so tokens and cost grow | A one-page index (`STATUS.md`). Project files are opened only when needed. Line budgets are checked. |
| Files go stale and quietly mislead | Every project has `updated` and `review_days`. `organizer check` flags stale ones. |
| "Updated the memory" but nothing was written | The protocol requires read-back. `organizer check` fails if `STATUS.md` does not match `projects/`. |
| Changing a fact overwrites the old one, so history is lost | Decisions are append-only and link with `supersedes`. `check` validates the links. |
| Each tool wants its own rules file and they drift | One `AGENTS.md`. Other files are one-line pointers. |
| Memory tools that send your data to a service | Nothing leaves your machine. No telemetry. A secrets and personal-data scan is built in. |
| Heavy process for a small job | Five fixed sections. Start with one project and one file. |

## Run it in CI

Add the doctor to any repository that holds a workspace. It fails the build when `organizer check` finds an error or `organizer guard` finds personal data or a secret, and it prints the context budget:

```yaml
# .github/workflows/organizer.yml
name: Organizer
on: [push, pull_request]
jobs:
  doctor:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: khdrgdo/smart-assistant-organizer@main
        with:
          path: .          # folder that holds .organizer.toml
          strict: false    # true also fails on warnings
```

Pin `@main` to a commit SHA if you want a fixed version. Locally the same report is `organizer doctor`.

## Commands

```text
organizer init [path] [--lang en|ar] [--agents claude,gemini,copilot] [--ci] [--force]
organizer new "Name" [--status active|waiting|idea|paused|done]
organizer status [--write] [--html page.html]   # --html writes a dashboard: stat cards, project cards, review timeline
organizer check [--strict] [--json]
organizer log "summary" [--project slug]
organizer decide <slug> "decision" [--supersedes N]
organizer touch <slug>        # confirm a project is still accurate today
organizer mark <slug> <status>
organizer archive <slug>
organizer doctor [--strict]   # check + guard + budget in one report, exit 1 when unhealthy
organizer budget [--json]     # estimated tokens an assistant reads per session
organizer guard [paths]       # personal data and secrets scan, safe for CI
organizer mcp                 # MCP server on stdio (see docs/assistants.md)
```

## Privacy

Your workspace holds real plans, so treat it like a private notebook.

- Keep the workspace in a **private** repository, or only on disk.
- The tool never opens a network connection and has no telemetry.
- `organizer guard` scans for emails, phone numbers (`+`, `00`, and local `0...` forms), secret-shaped strings, and words you list in `.organizer-deny.txt`. It prints where it found something, never the text. Run it before sharing any copy, and in CI.
- Guard scans text files up to 2 MB each. Anything it cannot scan — a larger file, or one that is not valid UTF-8 such as an image — is printed as `SKIPPED <file> (<reason>)`, never passed over silently. Skipped files do not fail the run; check them yourself before sharing.
- Guard is pattern-based: a safety net, not proof a file is clean. Placeholder values such as `your-api-key-here` are not flagged; real-looking values are, even when they happen to contain words like "your" or "none".
- This public repository holds the tool only. All example data is fictional, and CI scans for personal data on every change.

More in [docs/privacy.md](docs/privacy.md).

## What it is not

- It is not a database, a vector search, or a sync service. For many hundreds of projects or several assistants writing at the same moment, use a real memory system. For one person and a handful to a few dozen projects, plain files are enough. Sync them with git.
- It does not capture conversations by itself. Your assistant writes the notes, following `AGENTS.md`. `organizer check` makes forgetting visible, it does not make the assistant remember.
- It is version 0.1. The file format is small and stable on purpose, but expect polish and new commands.

## Documentation

[Quick start](docs/quickstart.md) · [The assistant protocol](docs/protocol.md) · [File format](docs/format.md) · [Why it is built this way](docs/why.md) · [Privacy](docs/privacy.md) · [FAQ](docs/faq.md) · [البدء السريع](docs/ar/quickstart.md)

## Contributing

Bug reports, ideas, translations, and example workspaces are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md). Please follow the [Code of Conduct](CODE_OF_CONDUCT.md). For security issues see [SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE). Community project, not an official Instinct product.
