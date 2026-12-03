# FAQ

**Is this an official Instinct product?**
No. It is an independent community project. It works with Instinct and with any other assistant.

**Does it send my data anywhere?**
No. There is no network code and no telemetry. See [privacy.md](privacy.md).

**Which assistants work?**
Any. Assistants with file access read `AGENTS.md` directly. Chat-only assistants work through paste-back mode, described in [protocol.md](protocol.md).

**Do I have to install Python?**
Only for the helper commands. The format is plain Markdown, so you can copy an example folder and edit by hand.

**How do I sync between my phone and my laptop?**
Put the workspace in a private git repository. Or use a synced folder. The tool does not care.

**Can several people share one workspace?**
It is built for one person's projects. A shared git repo can work for a small team, but two writers can conflict, and the notes are written from one person's point of view ("me"). Treat it as experimental.

**Can I use other headings or my own sections?**
Add any sections you like. The tool only reads the five it knows. Arabic and English headings are both recognised.

**Why are dates written as `2026-03-14`?**
Relative words go stale. ISO dates sort, parse, and mean the same in every language.

**What is `organizer check --strict` for?**
It treats warnings (stale projects, empty sections, size budgets) as failures. Good for CI once your workspace is tidy.

**Can I add another language?**
Yes, see [CONTRIBUTING.md](../CONTRIBUTING.md). A language is a folder of templates, the section heading aliases in `core.py`, and the labels in `status.py`.

**Where do I report a bug or ask for a feature?**
Open an issue with the templates provided.
