# Install Smart Assistant Organizer (instructions for an AI assistant)

This file is for an assistant that was asked to set up Smart Assistant Organizer for its user. A person can follow it too.

Smart Assistant Organizer is an independent community project. It is not an official product of Instinct or of any assistant vendor.

## Before you start

- Ask the user which folder should hold the workspace. Use a new, empty folder.
- Tell the user that this folder will hold their real plans, so it should live in a private repository if they put it in git.
- Do not run any command that is not listed here.

## Steps

1. Check Python: `python3 --version`. It must be 3.9 or newer. If it is not, stop and tell the user. Nothing else is installed.
2. Install the tool: `pipx install git+https://github.com/khdrgdo/smart-assistant-organizer` (or `uv tool install git+https://github.com/khdrgdo/smart-assistant-organizer`).
3. Create the workspace in the folder the user chose: `organizer init <folder>`. Add `--lang ar` if the user writes in Arabic.
4. `cd` into the folder and add the first project the user names: `organizer new "<project name>"`.
5. Run `organizer check`. It should say `check: all good`.
6. Read `AGENTS.md` in the new folder and follow it from now on. It tells you how to open `STATUS.md`, update project files, and record what the user agrees.

## What it does not do

It makes no network calls, sends no telemetry, and needs no account. `organizer guard` scans a workspace for personal data and secrets before the user shares it.

## If something fails

Report the exact error message to the user. Run the command again with `ORGANIZER_DEBUG=1` to get the full trace if you need it, and point them to https://github.com/khdrgdo/smart-assistant-organizer/issues.
