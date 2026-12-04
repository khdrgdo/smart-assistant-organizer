# Changelog

All notable changes are listed here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- `organizer status --html` now writes a dashboard: a stat-card strip (total, active, waiting, stale, done), the project cards as section 01, and a review timeline (section 02) listing each live project's next review date, with overdue reviews flagged. Works in English and Arabic, no JavaScript, no network.

### Added
- `organizer hook claude` prints a Claude Code `SessionStart` hook config that runs `organizer status`, so the project overview is re-injected when a session starts, resumes or is compacted. It only prints; you copy it into `.claude/settings.json`.
- Project files get an optional `## Tried and rejected` section (Arabic: `## جُرّب واستُبعد`) in the template and the `AGENTS.md` rules: dated ideas that were ruled out, with why, so a fresh session does not propose last week's dead end. Existing projects are unaffected.
- `organizer doctor`: one health report (check, guard and context budget). Exits 1 on guard findings or check errors, and on warnings with `--strict`. Also available to MCP clients as `organizer_doctor`.
- A composite GitHub Action (`uses: khdrgdo/smart-assistant-organizer@main`) that runs `organizer doctor` in CI.
- `organizer init` ends with a one-line invitation to star the repository (English or Arabic).
- `organizer mcp`: a small MCP server on stdio (standard library only). MCP-capable assistants get tools for status, check, budget, guard, log, decide, touch and new project, limited to the workspace it starts in. It speaks the `initialize` handshake of MCP revisions up to 2025-11-25; the newer stateless revision is not implemented yet.
- Project names can be shortened: `organizer touch web` finds `website-redesign` when only one project matches (exact name first, then prefix, then substring). Several matches are an error that lists them.
- Terminal messages follow `language` in `.organizer.toml`: workspaces set to `ar` get Arabic confirmations and errors for the project commands.
- `organizer budget` shows how many lines and estimated tokens (characters / 4) an assistant reads every session (`AGENTS.md` and `STATUS.md`) and per project, so the cost of the memory is measurable.
- `organizer status` shows each project's slug (the name `touch`, `mark`, `decide` and `archive` ask for) and marks cut titles with an ellipsis.
- `INSTALL_FOR_AGENTS.md`: instructions an assistant can follow to set the tool up itself.
- `docs/assistants.md`: how to point common assistants at `AGENTS.md`.

### Fixed
- `organizer status --html` no longer crashes when two live projects have the same next review date. They are ordered by date, then by slug.
- `guard` now flags `0912345678`, the example this changelog promised. Only a plain `0123456789` or `1234567890` ladder is treated as fictional, not any number that contains `1234567`. <!-- organizer-guard: ignore -->
- Unexpected errors print a short message with a link to the issue tracker. Set `ORGANIZER_DEBUG=1` to see the full traceback.

## [0.1.1] - 2026-12-03

The project was renamed from Instinct Organizer to Smart Assistant Organizer to avoid any trademark confusion. It remains an independent community project made for use with Instinct and other AI assistants; it is not an official Instinct product. The command is still `organizer`.

### Fixed
- `init --agents` no longer overwrites an existing `CLAUDE.md`, `GEMINI.md` or Copilot pointer file: the file is kept and reported as skipped, unless `--force` is given.
- Files saved with a UTF-8 byte-order mark (BOM) no longer break frontmatter parsing or corrupt the first line of `.organizer.toml`.
- `organizer guard` now lists the files it skips (larger than 2 MB or not valid UTF-8) instead of reporting "clean" while skipping them.
- `guard` no longer ignores a real secret only because its value contains a word like "your" or "none": placeholder detection now matches whole placeholder phrases, not substrings.
- `guard` detects local phone numbers (`0912345678`) and `00`-prefixed international numbers, not only `+` numbers. <!-- organizer-guard: ignore -->
- `organizer check` reports a corrupt project file (not UTF-8, unreadable) and keeps checking the rest instead of crashing.
- A decision line with a malformed date (for example `2026-1-2`) now warns instead of being silently ignored.
- `organizer new` fails with a clear message when `.organizer.toml` sets an unsupported `language`, instead of crashing. A trailing `# comment` after a config value is now stripped.
- Multi-line HTML comments no longer leak into the status table.
- `--root` works before or after the subcommand.
- Project names that are reserved on Windows (`CON`, `AUX`, `COM1`, ...) get a safe file name.
- All file writes are atomic (temporary file + rename), so an interrupted run cannot leave a half-written file.

### Changed
- CI and release workflows pin actions by commit SHA.
- The README and the privacy doc now spell out what `organizer guard` scans, what it skips, and its limits.
- Each fix above ships with a regression test.

## [0.1.0] - 2026-12-03

First public release.

### Added
- `organizer` command: `init`, `new`, `status`, `check`, `log`, `decide`, `touch`, `mark`, `archive`, `guard`.
- Workspace templates in English and Arabic, with an `AGENTS.md` protocol for any assistant.
- Generated `STATUS.md` table, static HTML status page (right-to-left for Arabic).
- `organizer check`: stale projects, out-of-date `STATUS.md`, decision history validation, size budgets.
- `organizer guard`: personal data and secrets scan that never prints matched text.
- Pointer files for Claude, Gemini and Copilot, optional workspace CI workflow.
- Fictional example workspaces in English and Arabic.
