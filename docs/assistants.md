# Using it with your assistant

The workspace is plain Markdown. Any assistant that can read files in a folder can use it. The one instruction that matters is:

> Read `AGENTS.md` in this folder and follow it.

`AGENTS.md` is an open convention for giving coding assistants project instructions, and several tools read it by name. For tools that look for their own file name, `organizer init` can add a short pointer file:

```bash
organizer init my-workspace --agents claude,gemini,copilot
```

This creates `CLAUDE.md`, `GEMINI.md` and a Copilot instructions file. Each one only points the assistant to `AGENTS.md`, so there is one rulebook, not three.

| If your assistant looks for | Use |
|---|---|
| `AGENTS.md` | nothing extra, it is already there |
| `CLAUDE.md` | `--agents claude` |
| `GEMINI.md` | `--agents gemini` |
| Copilot instructions | `--agents copilot` |
| nothing (a plain chat) | say the sentence above at the start of the chat |

Which tool reads which file name changes over time. Check your tool's own documentation if the assistant does not pick the file up, and fall back to the sentence above, which always works.

## Check that it works

1. Ask: "Where did we stop on `<project>`?" The assistant should open `STATUS.md` and then the project file, and answer from them.
2. Run `organizer budget` to see how much text the assistant reads each session.
3. Run `organizer check` after a long session. It flags stale projects and a `STATUS.md` that was not refreshed.
