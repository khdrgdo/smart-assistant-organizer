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

## Claude Code: re-inject the status after a restart or compaction

Claude Code can run a command when a session starts or after its context is compacted, and it adds the command's output to the assistant's context. `organizer hook claude` prints the config for that:

```bash
organizer hook claude
```

Copy the JSON into `.claude/settings.json` in the folder where you start Claude Code (or merge its `SessionStart` entry into your existing `hooks`). It runs `organizer status`, so `organizer` must be on your `PATH` and the folder must be, or sit inside, your workspace. The format follows Claude Code's hooks guide (https://code.claude.com/docs/en/hooks-guide, section "Re-inject context after compaction"). The tool does not write the file for you.

## Check that it works

1. Ask: "Where did we stop on `<project>`?" The assistant should open `STATUS.md` and then the project file, and answer from them.
2. Run `organizer budget` to see how much text the assistant reads each session.
3. Run `organizer check` after a long session. It flags stale projects and a `STATUS.md` that was not refreshed.

## MCP server

If your assistant supports MCP (Model Context Protocol), it can use the workspace as tools instead of reading files. Add a stdio server that runs:

```
organizer --root /path/to/your/workspace mcp
```

Most clients take a config like `{"mcpServers": {"organizer": {"command": "organizer", "args": ["--root", "/path/to/your/workspace", "mcp"]}}}`. The tools are `organizer_status`, `organizer_check`, `organizer_budget`, `organizer_guard`, `organizer_log`, `organizer_decide`, `organizer_touch` and `organizer_new_project`. The server only touches the workspace you point it at, and `organizer_guard` never returns the text it matched. It implements the `initialize` handshake of MCP revisions up to 2025-11-25.
