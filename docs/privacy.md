# Privacy

## What the tool does

- It reads and writes files inside your workspace folder. That is all.
- It makes no network calls. It has no analytics, no telemetry, no update check, and no account. It uses only the Python standard library, so there is no dependency that could add any.
- You can verify this: the source is small. Search `src/instinct_organizer` for `socket`, `urllib`, or `http`. There is none.

## What you should do

- Keep your workspace in a **private** repository, or only on disk.
- Do not put secrets in it: passwords, tokens, keys, card or ID numbers. `AGENTS.md` tells the assistant the same.
- Remember that your assistant provider sees whatever your assistant reads. Choose an assistant you trust with the content.

## `organizer guard`

Scans text files for:

- email addresses (except `example.com`, `example.org`, `example.net`, `.test`, `.invalid`, GitHub noreply addresses)
- phone numbers in international form (except obviously fictional ranges such as `555 01xx`)
- secret-shaped strings (GitHub, AWS, Google, Slack tokens, private key headers) and lines like `password: ...`
- any word in `.organizer-deny.txt`, one per line (client names, your street, a nickname)

It prints `file:line: kind` and never the matched text, so a CI log cannot leak what it found. Add `organizer-guard: ignore` to a line you know is safe, or list literal values in `.organizer-allow.txt`.

Guard is a safety net, not a guarantee. It cannot recognise a name or an address by itself. Use the deny list for those.

## This repository

The public repo contains the tool, documentation, and fictional examples only. CI runs `organizer guard` on every push and pull request. If you find real personal data in it, please report it as described in [SECURITY.md](../SECURITY.md).
