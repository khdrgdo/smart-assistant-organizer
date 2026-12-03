# Contributing

Thank you for helping. Smart Assistant Organizer is a small community project and it stays small on purpose. Good contributions make it clearer, safer, or easier to adopt.

## Ground rules

- **No personal data, ever.** Examples, tests, issues, and screenshots must be fictional. Use `example.com` addresses and `555 01xx` numbers. CI runs `organizer guard` and will fail a pull request that contains real-looking data.
- **No network code and no telemetry.** This is a core promise. Pull requests that add either will be declined.
- **No runtime dependencies.** The tool uses the Python standard library only.
- **Keep the format small.** New sections or commands need a clear reason and an example.

## Set up

```bash
git clone https://github.com/khdrgdo/smart-assistant-organizer
cd smart-assistant-organizer
python -m venv .venv && . .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -e .
python -m unittest discover -s tests
bash scripts/e2e.sh                               # fresh-install smoke test
organizer guard                                   # must print "guard: clean"
```

Python 3.9 is the minimum supported version, so avoid newer syntax (`match`, `X | Y` types at runtime).

## Making a change

1. Open an issue first for anything bigger than a typo or a small fix.
2. Branch from `main`. Keep the change focused.
3. Add or update tests in `tests/`. Bug fixes need a test that fails without the fix.
4. Update the docs and `CHANGELOG.md` (under "Unreleased") when behaviour changes.
5. Run the checks above, then open a pull request using the template.

## Documentation and translations

- Docs are Markdown in `docs/`. Keep sentences short and concrete.
- To add a language, add a folder under `src/smart_assistant_organizer/templates/<code>/` (copy `en/`), add the section heading aliases in `core.py` and the labels in `status.py`, add tests, and add a `README.<code>.md`. Right-to-left languages also need `dir="rtl"` handling like Arabic.

## Examples

Example workspaces in `examples/` must pass `organizer check` and `organizer guard` with `ORGANIZER_TODAY=2026-03-20`. A test enforces this.

## Reporting problems

Use the issue templates. For security, see [SECURITY.md](SECURITY.md).

By contributing you agree that your contribution is licensed under the [MIT License](LICENSE).
