"""`organizer check`: lint the workspace so memory does not rot silently."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import List

from .core import (
    DECISION_RE,
    STATUSES,
    cfg_int,
    list_projects,
    load_config,
    read_text,
    today,
)
from .status import is_stale, status_is_current


@dataclass
class Issue:
    level: str  # "error" | "warn"
    where: str
    message: str


def run_checks(root: Path) -> List[Issue]:
    cfg = load_config(root)
    issues: List[Issue] = []

    def err(where, msg):
        issues.append(Issue("error", where, msg))

    def warn(where, msg):
        issues.append(Issue("warn", where, msg))

    agents = root / "AGENTS.md"
    if not agents.is_file():
        err("AGENTS.md", "missing. The assistant has no instructions to follow.")
    else:
        n = len(read_text(agents).splitlines())
        if n > cfg_int(cfg, "max_agents_lines"):
            warn("AGENTS.md", "%d lines (budget %d). Long instruction files get skimmed." % (n, cfg_int(cfg, "max_agents_lines")))

    status = root / "STATUS.md"
    if not status.is_file():
        err("STATUS.md", "missing. Run `organizer status --write`.")
    else:
        n = len(read_text(status).splitlines())
        if n > cfg_int(cfg, "max_status_lines"):
            warn("STATUS.md", "%d lines (budget %d). Keep the index to one page." % (n, cfg_int(cfg, "max_status_lines")))
        if not status_is_current(root):
            err("STATUS.md", "out of date with projects/. Run `organizer status --write`.")

    stale_days = cfg_int(cfg, "stale_days")
    max_lines = cfg_int(cfg, "max_project_lines")
    t = today()
    for p in list_projects(root):
        where = "projects/%s.md" % p.slug
        if p.frontmatter_error:
            err(where, p.frontmatter_error)
            continue
        if p.status not in STATUSES:
            err(where, "status %r is not one of: %s" % (p.meta.get("status", ""), ", ".join(STATUSES)))
        if "updated" not in p.meta:
            err(where, "missing `updated: YYYY-MM-DD` in frontmatter")
        elif p.updated is None:
            err(where, "`updated` is not a valid YYYY-MM-DD date: %r" % p.meta["updated"])
        elif p.updated > t:
            err(where, "`updated` is in the future (%s)" % p.meta["updated"])
        elif is_stale(p, stale_days):
            warn(where, "not updated for %d days (review every %d). Confirm it is still true, then touch it."
                 % ((t - p.updated).days, p.review_days(stale_days)))
        for key, label in (("now", "Now"), ("next", "Next step")):
            if key not in p.sections:
                warn(where, "no `## %s` section" % label)
            elif not p._first_line(key):
                warn(where, "`## %s` is empty. Fill it in so the assistant knows where things stand." % label)
        if p.line_count > max_lines:
            warn(where, "%d lines (budget %d). Move old detail to archive/." % (p.line_count, max_lines))

        # A line that looks like a decision but does not parse (bad date such as
        # 2026-1-2, missing colon) must warn, not vanish silently.
        for idx, line in enumerate(p.sections.get("decisions", [])):
            s = line.strip()
            if s and re.match(r"^-\s*(?:~~\s*)?D\d+\b", s) and not DECISION_RE.match(s):
                warn(where, "decision line %d is ignored: it does not match `- D<number> YYYY-MM-DD: text` (check the date)" % (idx + 1))

        decisions = p.decisions()
        seen = {}
        for d in decisions:
            if d.num in seen:
                err(where, "decision D%d appears twice" % d.num)
            seen[d.num] = d
            from .core import parse_date

            if parse_date(d.day) is None:
                err(where, "decision D%d has an invalid date %r" % (d.num, d.day))
        for d in decisions:
            if d.supersedes is not None and d.supersedes not in seen:
                err(where, "decision D%d supersedes D%d, which does not exist" % (d.num, d.supersedes))
            if d.supersedes is not None and d.supersedes >= d.num:
                err(where, "decision D%d can only supersede an earlier decision" % d.num)

        for w in p.waiting():
            if w.owner not in ("me", "assistant"):
                warn(where, "waiting item has unknown owner %r (use me: or assistant:)" % w.owner)
        if p.status == "done" and any(not w.done for w in p.waiting()):
            warn(where, "marked done but still has open waiting items")
    return issues
