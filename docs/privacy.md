# Privacy

## What the tool does

- It reads and writes files inside your workspace folder. That is all.
- It makes no network calls. It has no analytics, no telemetry, no update check, and no account. It uses only the Python standard library, so there is no dependency that could add any.
- You can verify this: the source is small. Search `src/smart_assistant_organizer` for `socket`, `urllib`, or `http`. There is none.

## What you should do

- Keep your workspace in a **private** repository, or only on disk.
- Do not put secrets in it: passwords, tokens, keys, card or ID numbers. `AGENTS.md` tells the assistant the same.
- Remember that your assistant provider sees whatever your assistant reads. Choose an assistant you trust with the content.

## `organizer guard`

Scans text files for:

- email addresses (except `example.com`, `example.org`, `example.net`, `.test`, `.invalid`, GitHub noreply addresses)
- phone numbers: international (`+...` or `00...`) and local (`0...`) forms (except obviously fictional ranges such as `555 01xx` or straight runs like `...1234567...`)
- secret-shaped strings (GitHub, AWS, Google, Slack tokens, private key headers) and lines like `password: ...`
- any word in `.organizer-deny.txt`, one per line (client names, your street, a nickname)

It prints `file:line: kind` and never the matched text, so a CI log cannot leak what it found. Add `organizer-guard: ignore` to a line you know is safe, or list literal values in `.organizer-allow.txt`.

Guard scans text files up to 2 MB each. A file it cannot scan — larger than that, or not valid UTF-8 such as an image — is listed as `SKIPPED <file> (<reason>)` instead of passing silently, so a run never reports "clean" while skipping files. Skipped files do not fail the run; review them yourself before sharing.

Lines like `password: ...` are flagged unless the value is clearly a placeholder (`your-api-key-here`, `xxxx...`). A value that merely contains a word like "your" or "none" is still flagged.

Guard is a safety net, not a guarantee. It cannot recognise a name or an address by itself. Use the deny list for those.

## This repository

The public repo contains the tool, documentation, and fictional examples only. CI runs `organizer guard` on every push and pull request. If you find real personal data in it, please report it as described in [SECURITY.md](../SECURITY.md).
