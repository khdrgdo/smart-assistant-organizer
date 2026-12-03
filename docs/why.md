# Why it is built this way

Before writing code we read what people complain about in similar tools: GitHub issues and discussions, Reddit threads, and write-ups by people who ran file-based assistant memory for months. This page lists what we found, what the design does about it, and what is still unsolved. Sources are linked. Dates and counts come from those pages as we read them on 2026-12-03.

## The tools we studied

| Tool | What it is | Link |
|---|---|---|
| Cline "Memory Bank" | A method: six Markdown files an agent re-reads each task | https://docs.cline.bot/best-practices/memory-bank |
| claude-mem | A plugin that records agent sessions and injects summaries | https://github.com/thedotmack/claude-mem |
| basic-memory | Markdown notes plus a knowledge graph, served over MCP | https://github.com/basicmachines-co/basic-memory |
| AGENTS.md | A one-page open format of instructions for coding agents | https://github.com/agentsmd/agents.md |
| Spec Kit | A toolkit of templates and commands for spec-driven development | https://github.com/github/spec-kit |

They solve neighbouring problems (coding sessions, knowledge graphs, specs). None is aimed at a person's own projects across many conversations, in more than one language, with any assistant. That is the gap.

## Problems reported, and the design response

### 1. Token cost grows with the memory

Reported: users of the Memory Bank pattern describe the agent re-reading the whole folder every task, and large token use after a few updates. See the discussion at https://github.com/cline/cline/discussions/2979, the Reddit thread "Memory bank eating 50% of tokens" at https://www.reddit.com/r/CLine/comments/1ldpvvs/memory_bank_eating_50_of_tokens_is_this_normal/, and the summary at https://research.meetless.ai/methods/memory-bank.

Response: a one-page index (`STATUS.md`) is the only file read every time. Project files are opened on demand. `organizer check` warns when a project file, `STATUS.md`, or `AGENTS.md` grows past a line budget (defaults 150, 80, 200), and `archive/` is where old detail goes.

### 2. Files go stale and quietly mislead

Reported: "the files drift", notes are only as current as the last time someone remembered to update them (https://kitforai.com/blog/memory-bank-for-cline). A long-running agent's author describes progress files that kept reporting state long after it had changed, and retired items that stayed "alive" in memory (https://www.practicalsystems.io/blog/seven-months-of-ai-agent-memory-what-rotted-what-survived).

Response: every project carries `updated` and `review_days`. `organizer check` flags a live project past its review window. The protocol tells the assistant to say the `updated` date when it answers and to ask before relying on an old file. `organizer touch` is the one-command way to confirm "still true".

### 3. "Updated" but nothing was written

Reported: a known Memory Bank failure where the agent says it updated the files but did not save the change (cited at https://research.meetless.ai/methods/memory-bank, from Cline issue reports).

Response: the protocol forbids saying "updated" without reading the file back. The generated table in `STATUS.md` must match `projects/`, and `organizer check` (also runnable in CI with `init --ci`) fails if it does not. A forgotten write becomes a visible error instead of a silent one.

### 4. A new fact overwrites the old one, or both stay

Reported: a Markdown line records what is written, not what it replaced or why. The agent either overwrites (history lost) or appends (the file now holds both) (https://www.getzep.com/blog/markdown-is-not-agent-memory/).

Response: decisions are append-only with an explicit `supersedes` link and an old line tagged `[superseded by D<n>]`. `organizer check` validates the links. The file always shows the current decision and how it got there. Honest limit: this covers decisions. A free-text note can still contradict another. The protocol says "one fact, one place" to reduce that.

### 5. Every tool wants its own rules file

Reported: each assistant looks for a different file name, and copies of the rules drift apart (https://blog.wikantik.com/agenticdev/entry/claude-md-vs-agents-md-vs-cursorrules-multi-tool-rules, https://masterprompting.net/blog/agents-md-vs-claude-md-vs-cursorrules).

Response: `AGENTS.md` is the single source. `organizer init --agents` writes `CLAUDE.md`, `GEMINI.md`, or `.github/copilot-instructions.md` as one-line pointers, never copies.

### 6. Trust: tools that send your data away

Reported: a widely used memory plugin drew criticism for uploading recent prompts to a hosted service by default and for telemetry (https://goremy.ai/blog/articles/claude-mem-privacy-upload-telemetry-costs, and the GitHub issue linked from Hacker News: https://github.com/thedotmack/claude-mem/issues/5176). Whatever the current state of that project, the lesson is that people notice when memory leaves the machine without a clear opt-in.

Response: no network code at all, no telemetry, no account. Only the standard library. A built-in `organizer guard` scans for personal data and secrets, and prints locations, never the matched text. This public repository uses it in CI.

### 7. Too much process for a small job

Reported: spec-driven toolkits are described as heavy for small tasks, generating long text and filling the context window (https://github.com/github/spec-kit/discussions/1784, https://simondevs.com/blog/the-inefficiencies-of-speckit/, https://www.martinfowler.com/articles/exploring-gen-ai/sdd-3-tools.html).

Response: five fixed sections. You can start with one project and two filled lines. There is no phase machinery.

### 8. Memory that only works inside one tool

Reported: the Memory Bank lives in one project folder for one tool, with no sync between machines or teammates (https://research.meetless.ai/methods/memory-bank).

Response: it is a folder. Put it in git (private) and it syncs. Any assistant that can read text can use it, including chat-only assistants through paste-back mode.

## Honest limits (not solved here)

- **Retrieval by meaning.** There is no semantic search. At a few dozen projects the index is enough. Beyond that, a real memory store is the right tool. See the argument in https://www.getzep.com/blog/markdown-is-not-agent-memory/.
- **Concurrent writers.** Two assistants editing the same file at once can conflict. Git shows it, the tool does not resolve it.
- **Automatic capture.** The assistant has to write the notes. `check` makes forgetting visible but cannot force remembering.
- **Fact validity over time.** We record dates and supersession for decisions. We do not model when every fact was true.

## What the most-starred repos have in common

We also studied how popular repos present themselves, because adoption depends on a repo that a professional can evaluate in a minute. The patterns we followed: a one-sentence promise, proof in the first screen, install in one or two lines, a README that reads as the product page, a sample file inside the README, a filled-in example workspace, small and readable file formats, a licence and contribution files from day one, and real CI. We did not copy the parts that depend on an existing audience (sponsor walls, star-history charts), and we state plainly what the tool is not.
