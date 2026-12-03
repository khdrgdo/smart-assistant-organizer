# The assistant protocol

`AGENTS.md` is the contract between you and your assistant. This page explains why each rule exists. The file itself stays short (under 70 lines) because long instruction files get skimmed.

## The loop

1. **Start.** Read `STATUS.md`. Open only the project files the conversation needs.
2. **Work.** When something changes, write it down in the same conversation.
3. **Verify.** Read the file back or run `organizer check`. Tell the person which file changed and what was written.

## Rules and reasons

| Rule | Reason |
|---|---|
| Read the one-page index first, open project files on demand | Loading every file every time wastes the assistant's context window and costs tokens. |
| Say the `updated` date when answering "where are we?" | The person can judge how much to trust the answer. |
| Ask before relying on a project older than `review_days` | Old notes are the most common way memory misleads. |
| Decisions are append-only, with `supersedes` | History stays readable and facts cannot silently contradict each other. |
| Absolute dates only | "Next week" is meaningless a month later. |
| Mark gaps `unconfirmed` | Memory that guesses becomes false memory. |
| Never store secrets | Notes get copied, synced, and shared. |
| Never say "updated" without checking | Assistants sometimes report an update that was not written. A read-back catches it. |

## Three ways to run it

**Full access (files and commands).** The assistant uses the helpers: `organizer log`, `decide`, `touch`, `status --write`, `check`. They keep `STATUS.md` in sync automatically.

**Files only.** The assistant edits by hand. After changing a project, it refreshes the table in `STATUS.md` (or asks you to run `organizer status --write`). `organizer check` will tell you if that was forgotten.

**Chat-only assistants.** Many people talk to an assistant in a chat app that cannot touch files. Paste `STATUS.md` plus the one project file at the start. At the end, the assistant gives you the exact new text for the changed sections and names the file. You paste it in. The assistant must say "this is not saved until you paste it". `organizer check` is your safety net.

## Pointer files

Some tools look for `CLAUDE.md`, `GEMINI.md`, or `.github/copilot-instructions.md`. `organizer init --agents claude,gemini,copilot` writes each as a short pointer to `AGENTS.md`. Never copy the rules into them: copies drift.

## Customising

Edit `AGENTS.md` freely. Keep it short, and keep the rules that stop rot (append-only decisions, absolute dates, `unconfirmed`, verify before saying updated). Settings such as `stale_days` and the line budgets live in `.organizer.toml`.
