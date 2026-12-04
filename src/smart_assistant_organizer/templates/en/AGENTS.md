# Instructions for the AI assistant

This folder is the long-term memory of one person's projects. Chat history is not memory. These files are.
Follow this file in every conversation. It is short on purpose.

## 1. Start of every conversation

1. Read `STATUS.md` (one page). It lists every project, its state, who is waiting on whom, and the next step.
2. Open a project file in `projects/` only when the conversation is about that project. Never load all of them.
3. Check the `updated` date. If it is older than the project's `review_days`, say so and ask whether it is still true before relying on it.

## 2. Answering "where are we?"

- Answer from the files, not from memory of the chat. Say the project, the state, what was agreed, and what is waiting.
- Always give the date the file was last updated.
- If the files do not say, say "it is not recorded". Do not guess.

## 3. Keeping the files current

Update the project file during the conversation, not later. After any exchange that changes something:

| What changed | Where it goes |
|---|---|
| Where things stand today | `## Now` (rewrite, keep it to a few lines) |
| Something the person agreed to | `## Agreed` (add a dated bullet) |
| A choice that was made | `## Decisions` (append only, see rule 4) |
| An idea that was tried or ruled out | `## Tried and rejected` (dated, with why). Read it before proposing something new |
| Something you need from the person, or they need from you | `## Waiting` as `- [ ] me: ...` or `- [ ] assistant: ...`. Tick `[x]` when done |
| The single most useful next action | `## Next step` (one line, says who does it) |

Then set `updated:` in the frontmatter to today's date (ISO format, `YYYY-MM-DD`).

If you can run commands, prefer the helpers. They also keep `STATUS.md` in sync:

```
organizer log "short summary" --project <slug>
organizer decide <slug> "what was decided"
organizer decide <slug> "new choice" --supersedes 2
organizer touch <slug>          # confirmed still accurate today
organizer status --write        # refresh STATUS.md
organizer check                 # find problems
```

If you cannot run commands, edit the files by hand, then refresh the table in `STATUS.md` yourself.
If you cannot edit files at all (a chat-only assistant), write the exact text to paste and tell the person which file and section it belongs to. Do not claim it is saved.

## 4. Rules that stop memory from rotting

- **Decisions are append-only.** Never edit or delete an old decision. Add a new one with `(supersedes D<n>)`. History stays readable and nothing contradicts itself.
- **Absolute dates only.** Write `2026-03-14`, never "yesterday" or "next week".
- **Say what you do not know.** Mark unconfirmed facts with the word `unconfirmed`. Do not fill gaps.
- **Use the person's own words for decisions.** If you are unsure what they decided, ask.
- **One fact, one place.** Put each fact in one file. Link to it from elsewhere.
- **Keep files small.** A project file stays under 150 lines. When it grows, move old detail to `archive/` and keep a link.
- **Never store secrets.** No passwords, tokens, keys, card numbers, ID numbers. Write "stored in the password manager" instead.

## 5. Never say "updated" without checking

After you change a file, read it back (or run `organizer check`). Then tell the person which file you changed and what you wrote, in one or two lines. If the write failed or you could not verify it, say that plainly.

## 6. Privacy

This folder holds real plans. It must stay in a private place. Do not paste its contents anywhere public, and do not send it to a service the person did not choose. If asked to share part of it, share only that part and ask first.

## 7. Style

- Write in the language the person uses. Keep notes short and factual.
- Use plain words. A note should make sense to the person six weeks from now.
- Do not add projects, tasks or decisions the person did not mention.
