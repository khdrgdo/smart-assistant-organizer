"""Parsing and data model. Standard library only, Python 3.9+."""

from __future__ import annotations

import os
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Dict, List, Optional

STATUSES = ("idea", "active", "waiting", "paused", "done")
LIVE_STATUSES = ("active", "waiting")

# Canonical section keys -> accepted headings (lower-case). English and Arabic.
SECTION_ALIASES: Dict[str, List[str]] = {
    "now": ["now", "الآن", "الان"],
    "agreed": ["agreed", "المتفق عليه"],
    "decisions": ["decisions", "القرارات"],
    "waiting": ["waiting", "بانتظار", "في الانتظار"],
    "next": ["next step", "next", "الخطوة التالية"],
}

OWNER_ALIASES = {
    "me": "me",
    "you": "me",
    "أنا": "me",
    "assistant": "assistant",
    "المساعد": "assistant",
}

DEFAULT_CONFIG = {
    "language": "en",
    "stale_days": "14",
    "max_project_lines": "150",
    "max_status_lines": "80",
    "max_agents_lines": "200",
}

START_MARK = "<!-- organizer:start -->"
END_MARK = "<!-- organizer:end -->"


def today() -> date:
    """Today's date. ORGANIZER_TODAY (YYYY-MM-DD) overrides it, for tests and demos."""
    override = os.environ.get("ORGANIZER_TODAY")
    if override:
        return datetime.strptime(override, "%Y-%m-%d").date()
    return date.today()


def parse_date(value: str) -> Optional[date]:
    try:
        return datetime.strptime(value.strip(), "%Y-%m-%d").date()
    except (ValueError, AttributeError):
        return None


def load_config(root: Path) -> Dict[str, str]:
    """Read the flat `key = value` file .organizer.toml. Unknown keys are kept."""
    cfg = dict(DEFAULT_CONFIG)
    path = root / ".organizer.toml"
    if path.is_file():
        for raw in path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, val = line.partition("=")
            cfg[key.strip()] = val.strip().strip('"').strip("'")
    return cfg


def cfg_int(cfg: Dict[str, str], key: str) -> int:
    try:
        return int(cfg[key])
    except (KeyError, ValueError):
        return int(DEFAULT_CONFIG[key])


def split_frontmatter(text: str):
    """Return (meta dict, body, error). Frontmatter is a flat `key: value` block."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, text, "missing frontmatter (the file must start with ---)"
    meta: Dict[str, str] = {}
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            return meta, "\n".join(lines[i + 1 :]), None
        line = lines[i]
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if ":" not in line:
            return meta, text, "bad frontmatter line %d: %r" % (i + 1, line[:40])
        key, _, val = line.partition(":")
        val = val.strip()
        if val[:1] not in ('"', "'"):
            val = re.sub(r"\s+#\s.*$", "", val)  # trailing comment: `status: active  # note`
        meta[key.strip()] = val.strip().strip('"').strip("'")
    return meta, text, "frontmatter is not closed (missing second ---)"


def canonical_section(heading: str) -> Optional[str]:
    h = heading.strip().lower()
    for key, names in SECTION_ALIASES.items():
        if h in names:
            return key
    return None


def split_sections(body: str) -> Dict[str, List[str]]:
    sections: Dict[str, List[str]] = {}
    current: Optional[str] = None
    in_fence = False
    for line in body.splitlines():
        if line.strip().startswith("```"):
            in_fence = not in_fence
        m = None if in_fence else re.match(r"^##\s+(.+?)\s*$", line)
        if m:
            current = canonical_section(m.group(1))
            if current:
                sections.setdefault(current, [])
            continue
        if current:
            sections[current].append(line)
    return sections


WAIT_RE = re.compile(r"^\s*-\s*\[( |x|X)\]\s*([^\s:：]+)\s*[:：]\s*(.*)$")
DECISION_RE = re.compile(
    r"^\s*-\s*(?:~~)?\s*D(\d+)\s+(\d{4}-\d{2}-\d{2})(?:\s*\(supersedes\s+D(\d+)\))?\s*:\s*(.*)$"
)


@dataclass
class Waiting:
    owner: str  # "me" | "assistant" | raw text when unknown
    text: str
    done: bool


@dataclass
class Decision:
    num: int
    day: str
    text: str
    supersedes: Optional[int]
    line: int  # index inside the Decisions section


@dataclass
class Project:
    path: Path
    slug: str
    meta: Dict[str, str]
    body: str
    frontmatter_error: Optional[str]
    line_count: int
    sections: Dict[str, List[str]] = field(default_factory=dict)

    @property
    def title(self) -> str:
        if self.meta.get("title"):
            return self.meta["title"]
        for line in self.body.splitlines():
            if line.startswith("# "):
                return line[2:].strip()
        return self.slug

    @property
    def status(self) -> str:
        return self.meta.get("status", "").lower()

    @property
    def updated(self) -> Optional[date]:
        return parse_date(self.meta.get("updated", ""))

    def review_days(self, default: int) -> int:
        try:
            return int(self.meta.get("review_days", default))
        except ValueError:
            return default

    def waiting(self) -> List[Waiting]:
        items = []
        for line in self.sections.get("waiting", []):
            m = WAIT_RE.match(line)
            if m:
                owner = OWNER_ALIASES.get(m.group(2).lower(), m.group(2))
                items.append(Waiting(owner, m.group(3).strip(), m.group(1).lower() == "x"))
        return items

    def decisions(self) -> List[Decision]:
        items = []
        for idx, line in enumerate(self.sections.get("decisions", [])):
            m = DECISION_RE.match(line)
            if m:
                items.append(
                    Decision(
                        int(m.group(1)),
                        m.group(2),
                        m.group(4).strip(),
                        int(m.group(3)) if m.group(3) else None,
                        idx,
                    )
                )
        return items

    def _first_line(self, key: str) -> str:
        for line in self.sections.get(key, []):
            s = line.strip()
            if s and not s.startswith("<!--"):
                return re.sub(r"^[-*]\s*", "", s)
        return ""

    def next_step(self) -> str:
        return self._first_line("next")

    def now_line(self) -> str:
        return self._first_line("now")


def read_project(path: Path) -> Project:
    text = path.read_text(encoding="utf-8")
    meta, body, err = split_frontmatter(text)
    return Project(
        path=path,
        slug=path.stem,
        meta=meta,
        body=body,
        frontmatter_error=err,
        line_count=len(text.splitlines()),
        sections=split_sections(body),
    )


def find_root(start: Optional[Path] = None) -> Optional[Path]:
    """Walk up from `start` to the folder that holds .organizer.toml."""
    cur = (start or Path.cwd()).resolve()
    for candidate in [cur, *cur.parents]:
        if (candidate / ".organizer.toml").is_file():
            return candidate
    return None


def list_projects(root: Path) -> List[Project]:
    folder = root / "projects"
    if not folder.is_dir():
        return []
    return [read_project(p) for p in sorted(folder.glob("*.md")) if not p.name.startswith("_")]


def slugify(name: str) -> str:
    """File-name slug. Keeps letters and digits of any script, and combining marks
    (Arabic diacritics such as the shadda), so non-Latin titles stay readable."""
    out = []
    for ch in unicodedata.normalize("NFC", name.strip().lower()):
        if ch.isalnum() or unicodedata.category(ch).startswith("M") or ch == "_":
            out.append(ch)
        else:
            out.append("-")
    s = re.sub(r"-+", "-", "".join(out)).strip("-_")
    return s or "project"
