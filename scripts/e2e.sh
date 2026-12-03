#!/usr/bin/env bash
# Fresh-install smoke test: build the wheel, install it in a clean virtualenv, and follow the README
# quick start as a new user would. Fails on the first problem.
set -euo pipefail

repo="$(cd "$(dirname "$0")/.." && pwd)"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
export ORGANIZER_TODAY=2026-03-20

python3 -m venv "$work/venv"
# shellcheck disable=SC1091
. "$work/venv/bin/activate"
python -m pip install --quiet --upgrade pip build
python -m build --wheel --outdir "$work/dist" "$repo" >/dev/null
python -m pip install --quiet "$work"/dist/*.whl

organizer --version
cd "$work"

echo "--- English workspace"
organizer init my-workspace --agents claude,gemini,copilot --ci
cd my-workspace
test -f AGENTS.md && test -f STATUS.md && test -f CLAUDE.md && test -f .github/workflows/organizer.yml
organizer new "Community Garden Plan"
organizer log "Talked to the council" --project community-garden-plan
organizer decide community-garden-plan "Raised beds only"
organizer decide community-garden-plan "Containers instead" --supersedes 1
organizer mark community-garden-plan waiting
organizer status
organizer status --write
organizer status --html status.html
test -s status.html
organizer check || true            # empty Now/Next warn on purpose
organizer guard
grep -q "superseded by D2" projects/community-garden-plan.md
organizer archive community-garden-plan
test -f archive/community-garden-plan.md
organizer check
cd ..

echo "--- Arabic workspace"
organizer init مساحتي --lang ar --agents claude
cd مساحتي
organizer new "تعلّم الإسبانية"
test -f "projects/تعلّم-الإسبانية.md"
organizer status --html s.html
grep -q "dir='rtl'" s.html
organizer check || true
organizer guard
cd ..

echo "--- guard catches personal data and does not print it"
mkdir leak && cd leak
printf 'contact: jane.doe@gmail.com\n' > note.md  # organizer-guard: ignore
if out="$(organizer guard 2>&1)"; then echo "guard should have failed"; exit 1; fi
if echo "$out" | grep -q "jane.doe"; then echo "guard printed the matched text"; exit 1; fi
cd ..

echo "--- repository checks"
cd "$repo"
organizer --root examples/workspace-en check
organizer --root examples/workspace-ar check || true
organizer guard
echo "e2e: OK"
