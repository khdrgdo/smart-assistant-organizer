"""`organizer doctor`: one health report for the workspace (check + guard + context budget)."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Tuple

from .check import run_checks
from .guard import scan
from .workspace import budget


def diagnose(root: Path, strict: bool = False) -> Tuple[bool, Dict]:
    """Return (healthy, details). Healthy means: no guard findings, no check errors,
    and, with strict=True, no check warnings either."""
    issues = run_checks(root)
    errors = [i for i in issues if i.level == "error"]
    warns = [i for i in issues if i.level == "warn"]
    report = scan(root, None)
    findings = [(str(f.path), f.line, f.kind) for f in report]
    skipped = [(str(s.path), s.reason) for s in report.skipped]
    b = budget(root)
    healthy = not findings and not errors and not (strict and warns)
    return healthy, {
        "errors": errors,
        "warnings": warns,
        "guard_findings": findings,
        "guard_skipped": skipped,
        "budget": b,
    }


def render(details: Dict, healthy: bool) -> str:
    lines: List[str] = []
    b = details["budget"]
    lines.append("Context budget: ~%d tokens every session, ~%d per project (%d files)."
                 % (b["start_tokens"], b["avg_project_tokens"], len(b["files"])))
    errors, warns = details["errors"], details["warnings"]
    lines.append("Check: %d error(s), %d warning(s)." % (len(errors), len(warns)))
    for i in errors + warns:
        lines.append("  %-5s %s: %s" % (i.level.upper(), i.where, i.message))
    g = details["guard_findings"]
    lines.append("Guard: %s." % ("clean" if not g else "%d finding(s) (matched text is not printed)" % len(g)))
    for path, line, kind in g:
        lines.append("  %s:%d: %s" % (path, line, kind))
    for path, reason in details["guard_skipped"]:
        lines.append("  SKIPPED %s (%s)" % (path, reason))
    lines.append("")
    lines.append("doctor: healthy" if healthy else "doctor: needs attention")
    return "\n".join(lines)
