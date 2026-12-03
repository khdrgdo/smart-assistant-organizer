# Changelog

All notable changes are listed here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- `organizer status --html` now writes a dashboard: a stat-card strip (total, active, waiting, stale, done), the project cards as section 01, and a review timeline (section 02) listing each live project's next review date, with overdue reviews flagged. Works in English and Arabic, no JavaScript, no network.

## [0.1.1] - 2026-12-03

The project was renamed from Instinct Organizer to Smart Assistant Organizer to avoid any trademark confusion. It remains an independent community project made for use with Instinct and other AI assistants; it is not an official Instinct product. The command is still `organizer`.

### Fixed
- `init --agents` no longer overwrites an existing `CLAUDE.md`, `GEMINI.md` or Copilot pointer file: the file is kept and reported as skipped, unless `--force` is given.
- Files saved with a UTF-8 byte-order mark (BOM) no longer break frontmatter parsing or corrupt the first line of `.organizer.toml`.
- `organizer guard` now lists the files it skips (larger than 2 MB or not valid UTF-8) instead of reporting "clean" while skipping them.
- `guard` no longer ignores a real secret only because its value contains a word like "your" or "none": placeholder detection now matches whole placeholder phrases, not substrings.
- `guard` detects local phone numbers (`0912345678`) and `00`-prefixed international numbers, not only `+` numbers.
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
