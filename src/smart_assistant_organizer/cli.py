"""Command line entry point."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import List, Optional

from . import __version__, workspace
from .check import run_checks
from .core import find_root, write_text_atomic
from .core import load_config
from .guard import scan
from .messages import msg
from .status import html_page, terminal_view, write_status


def _lang(root: Path) -> str:
    return load_config(root).get("language", "en")


def _lang_or_en(root: Path) -> str:
    try:
        return _lang(root)
    except Exception:
        return "en"


def _root(args) -> Path:
    if args.root:
        root = Path(args.root).resolve()
        if not (root / ".organizer.toml").is_file():
            raise workspace.OrganizerError("%s is not an organizer workspace (no .organizer.toml). Run `organizer init`." % root)
        return root
    root = find_root()
    if root is None:
        raise workspace.OrganizerError("not inside an organizer workspace (no .organizer.toml found). Run `organizer init`.")
    return root


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="organizer", description="Plain-Markdown project memory for you and your AI assistant.")
    p.add_argument("--root", help="workspace folder (default: search upward from the current folder)")
    p.add_argument("--version", action="version", version="organizer " + __version__)
    sub = p.add_subparsers(dest="cmd", required=True)

    def root_opt(s):
        # Allow --root after the subcommand too, not only before it.
        s.add_argument("--root", default=argparse.SUPPRESS, help="workspace folder (same as --root before the command)")

    s = sub.add_parser("init", help="create a new workspace")
    s.add_argument("path", nargs="?", default=".")
    s.add_argument("--lang", choices=["en", "ar"], default="en")
    s.add_argument("--agents", default="", help="comma list of pointer files to add: claude,gemini,copilot")
    s.add_argument("--ci", action="store_true", help="add a GitHub Actions workflow that runs `organizer check`")
    s.add_argument("--force", action="store_true", help="overwrite existing pointer files (e.g. CLAUDE.md) instead of keeping them")

    s = sub.add_parser("new", help="add a project")
    s.add_argument("name")
    s.add_argument("--status", default="active")
    root_opt(s)

    s = sub.add_parser("status", help="show the project overview")
    s.add_argument("--write", action="store_true", help="refresh the table inside STATUS.md")
    s.add_argument("--html", metavar="FILE", help="write a self-contained HTML page")
    root_opt(s)

    s = sub.add_parser("check", help="lint the workspace (stale files, drift, broken decisions)")
    s.add_argument("--strict", action="store_true", help="treat warnings as errors")
    s.add_argument("--json", action="store_true")
    root_opt(s)

    s = sub.add_parser("budget", help="show how much text an assistant reads per session (estimated tokens)")
    s.add_argument("--json", action="store_true")
    root_opt(s)

    s = sub.add_parser("log", help="add a dated line to the conversation log")
    s.add_argument("text")
    s.add_argument("--project", "-p")
    root_opt(s)

    s = sub.add_parser("decide", help="record a decision in a project")
    s.add_argument("project")
    s.add_argument("text")
    s.add_argument("--supersedes", type=int, metavar="N", help="the earlier decision number this replaces")
    root_opt(s)

    s = sub.add_parser("touch", help="confirm a project is still accurate (sets updated to today)")
    s.add_argument("project")
    root_opt(s)

    s = sub.add_parser("mark", help="change a project's status")
    s.add_argument("project")
    s.add_argument("status")
    root_opt(s)

    s = sub.add_parser("archive", help="move a finished project to archive/")
    s.add_argument("project")
    root_opt(s)

    s = sub.add_parser("mcp", help="run an MCP server on stdio so MCP-capable assistants can use this workspace")
    root_opt(s)

    s = sub.add_parser("doctor", help="one health report: check + guard + context budget (exit 1 when unhealthy)")
    s.add_argument("--strict", action="store_true", help="treat check warnings as failures")
    root_opt(s)

    s = sub.add_parser("hook", help="print a ready-made hook config that re-injects STATUS after a session starts or is compacted")
    s.add_argument("assistant", choices=["claude"], help="which assistant's settings format to print")

    s = sub.add_parser("guard", help="scan for personal data and secrets (safe to run in CI)")
    s.add_argument("paths", nargs="*", help="files or folders (default: the whole workspace or the current folder)")
    root_opt(s)
    return p


def _utf8_streams() -> None:
    """Arabic titles must print on consoles whose default encoding is not UTF-8 (older Windows)."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def main(argv: Optional[List[str]] = None) -> int:
    _utf8_streams()
    args = build_parser().parse_args(argv)
    try:
        return _run(args)
    except workspace.OrganizerError as e:
        print("organizer: %s" % e, file=sys.stderr)
        return 2
    except Exception as e:  # unexpected: short message by default, full trace with ORGANIZER_DEBUG=1
        if os.environ.get("ORGANIZER_DEBUG"):
            raise
        print("organizer: unexpected error (%s: %s). Set ORGANIZER_DEBUG=1 for the full trace and "
              "please open an issue: https://github.com/khdrgdo/smart-assistant-organizer/issues" % (type(e).__name__, e), file=sys.stderr)
        return 70


def _run(args) -> int:
    if args.cmd == "init":
        agents = [a.strip() for a in args.agents.split(",") if a.strip()]
        created = workspace.init(Path(args.path), args.lang, agents, args.ci, force=args.force)
        print(msg(args.lang, "init_created", str(Path(args.path).resolve())))
        for c in created:
            print("  " + c)
        for skipped in created.skipped:
            print(msg(args.lang, "init_kept", skipped))
        print(msg(args.lang, "init_next"))
        print(msg(args.lang, "init_private"))
        print("\n" + msg(args.lang, "star"))
        return 0

    if args.cmd == "guard":
        root = find_root() or Path.cwd()
        if args.root:
            root = Path(args.root).resolve()
        targets = [Path(p).resolve() for p in args.paths] or None
        report = scan(root, targets)
        for f in report:
            print("%s:%d: %s" % (f.path, f.line, f.kind))
        for skipped in report.skipped:
            print("SKIPPED %s (%s)" % (skipped.path, skipped.reason))
        if report:
            print("\n%d finding(s). Matched text is not printed. Fix them, or add `organizer-guard: ignore` to a line that is safe." % len(report))
            return 1
        if report.skipped:
            print("\nguard: no findings, but %d file(s) were not scanned (see SKIPPED above)." % len(report.skipped))
        else:
            print(msg(_lang_or_en(root), "guard_clean"))
        return 0

    if args.cmd == "hook":
        # Claude Code: a SessionStart command hook adds its stdout to the model's context.
        # Source: https://code.claude.com/docs/en/hooks-guide ("Re-inject context after compaction").
        config = {"hooks": {"SessionStart": [{
            "matcher": "startup|resume|clear|compact",
            "hooks": [{"type": "command", "command": "organizer status"}],
        }]}}
        print(json.dumps(config, indent=2))
        return 0

    root = _root(args)
    if args.cmd == "mcp":
        from .mcp import serve
        return serve(root)
    if args.cmd == "doctor":
        from .doctor import diagnose, render
        healthy, details = diagnose(root, args.strict)
        print(render(details, healthy))
        return 0 if healthy else 1
    if args.cmd == "new":
        path = workspace.new_project(root, args.name, args.status)
        print(msg(_lang(root), "created", str(path.relative_to(root))))
    elif args.cmd == "status":
        if args.write:
            changed = write_status(root)
            print("STATUS.md updated" if changed else "STATUS.md already current")
        if args.html:
            write_text_atomic(Path(args.html), html_page(root))
            print("Wrote %s" % args.html)
        if not args.write and not args.html:
            print(terminal_view(root))
    elif args.cmd == "check":
        issues = run_checks(root)
        errors = [i for i in issues if i.level == "error"]
        warns = [i for i in issues if i.level == "warn"]
        if args.json:
            print(json.dumps([i.__dict__ for i in issues], indent=2, ensure_ascii=False))
        else:
            for i in issues:
                print("%-5s %s: %s" % (i.level.upper(), i.where, i.message))
            print(msg(_lang_or_en(root), "check_sum", len(errors), len(warns)) if issues else msg(_lang_or_en(root), "check_ok"))
        return 1 if errors or (args.strict and warns) else 0
    elif args.cmd == "budget":
        rows = workspace.budget(root)
        if args.json:
            print(json.dumps(rows, indent=2, ensure_ascii=False))
        else:
            for r in rows["files"]:
                print("%-34s %6d lines  ~%5d tokens  %s" % (r["file"], r["lines"], r["tokens"], r["when"]))
            L = _lang_or_en(root)
            print(msg(L, "bud_every", rows["start_tokens"]))
            print(msg(L, "bud_project", rows["avg_project_tokens"]))
            print(msg(L, "bud_total", rows["total_tokens"]))
            print(msg(L, "bud_note"))
    elif args.cmd == "log":
        path = workspace.log(root, args.text, args.project)
        print(msg(_lang(root), "logged", str(path.relative_to(root))))
    elif args.cmd == "decide":
        slug = workspace.resolve_slug(root, args.project)
        n = workspace.decide(root, slug, args.text, args.supersedes)
        print(msg(_lang(root), "decided", n, slug))
    elif args.cmd == "touch":
        slug = workspace.resolve_slug(root, args.project)
        workspace.touch(root, slug)
        print(msg(_lang(root), "touched", slug))
    elif args.cmd == "mark":
        slug = workspace.resolve_slug(root, args.project)
        workspace.mark(root, slug, args.status)
        print(msg(_lang(root), "marked", slug, args.status))
    elif args.cmd == "archive":
        dest = workspace.archive(root, args.project)
        print(msg(_lang(root), "archived", str(dest.relative_to(root))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
