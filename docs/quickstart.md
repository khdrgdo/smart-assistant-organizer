# Quick start

Five minutes, one project. You need Python 3.9 or newer.

## 1. Install

```bash
pipx install git+https://github.com/khdrgdo/smart-assistant-organizer
```

`uv tool install git+https://github.com/khdrgdo/smart-assistant-organizer` works too. Check with `organizer --version`.

You can also run it without installing: `uvx --from git+https://github.com/khdrgdo/smart-assistant-organizer organizer init my-workspace`.

## 2. Create your workspace

```bash
organizer init my-workspace            # --lang ar for Arabic, --agents claude,gemini,copilot for pointer files
cd my-workspace
git init                               # optional, recommended. Use a PRIVATE remote.
```

You get `AGENTS.md`, `STATUS.md`, `projects/`, `log/`, `archive/`, and a `.organizer.toml` settings file.

## 3. Add your first project

```bash
organizer new "Community Garden Plan"
```

Open `projects/community-garden-plan.md` and fill in **Now** and **Next step**. Two lines are enough.

## 4. Tell your assistant

Say this once per assistant or per conversation:

> Read AGENTS.md in this folder and follow it. Start with STATUS.md.

If your assistant cannot see files, paste `STATUS.md` and the project file instead. See [protocol.md](protocol.md), "Chat-only assistants".

## 5. Use it

- Ask "where did we stop on X?" The assistant answers from the file and tells you when it was last updated.
- After a conversation changes something, the assistant updates the file and runs `organizer check`.
- Once a week run `organizer check` yourself. It lists stale projects and anything out of sync.
- `organizer status --html status.html` makes a one-page dashboard you can open in a browser.

## Without Python

Copy [`examples/workspace-en`](../examples/workspace-en) (or `workspace-ar`) to a new folder, delete the example projects, and keep `AGENTS.md`, `STATUS.md`, and one project file as your template. Everything is Markdown. You lose the helper commands and `check`, nothing else.

## Next

[How the assistant is told to behave](protocol.md) · [File format](format.md) · [Privacy](privacy.md)
