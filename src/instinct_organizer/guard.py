"""`organizer guard`: look for personal data and secrets before anything goes public.

Findings print the file, the line and the kind of match, never the matched text,
so a CI log cannot leak what the scan found.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Optional

SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build", ".mypy_cache", ".pytest_cache"}
IGNORE_MARKER = "organizer-guard: ignore"
MAX_BYTES = 2_000_000

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")
PHONE_RE = re.compile(r"(?<![\w.])\+\d{1,3}[\s().-]?\d[\d\s().-]{6,}\d")
SAFE_EMAIL_DOMAINS = ("example.com", "example.org", "example.net", "users.noreply.github.com")
SAFE_EMAIL_SUFFIXES = (".test", ".invalid", ".example", ".localhost")

SECRET_PATTERNS = [
    ("github-token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}")),
    ("github-token", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}")),
    ("api-key", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}")),
    ("aws-key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("google-key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}")),
    ("slack-token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}")),
    ("private-key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
]
ASSIGN_RE = re.compile(
    r"(?i)\b(password|passwd|secret|token|api[_-]?key|private[_-]?key)\b\s*[:=]\s*['\"]?([^\s'\"<>]{8,})"
)
PLACEHOLDER_HINTS = ("xxxx", "your", "example", "changeme", "placeholder", "redacted", "<", "***", "...", "none", "null")


@dataclass
class Finding:
    path: str
    line: int
    kind: str


def _safe_email(addr: str, allow: set) -> bool:
    low = addr.lower()
    if low in allow:
        return True
    domain = low.rsplit("@", 1)[1]
    return domain in SAFE_EMAIL_DOMAINS or domain.endswith(SAFE_EMAIL_SUFFIXES)


def _safe_phone(raw: str) -> bool:
    digits = re.sub(r"\D", "", raw)
    if len(digits) < 8:
        return True  # too short to be a phone number, e.g. a version string
    if "55501" in digits or len(set(digits)) == 1 or "1234567" in digits:
        return True  # fictional ranges
    return False


def read_lines(path: Path) -> Optional[List[str]]:
    try:
        if path.stat().st_size > MAX_BYTES:
            return None
        return path.read_text(encoding="utf-8").splitlines()
    except (UnicodeDecodeError, OSError):
        return None


def load_terms(path: Path) -> List[str]:
    if not path.is_file():
        return []
    out = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        s = raw.strip()
        if s and not s.startswith("#"):
            out.append(s.lower())
    return out


def iter_files(paths: Iterable[Path]):
    for base in paths:
        if base.is_file():
            yield base
            continue
        for p in sorted(base.rglob("*")):
            if p.is_file() and not any(part in SKIP_DIRS for part in p.relative_to(base).parts):
                yield p


def scan(root: Path, targets: Optional[List[Path]] = None) -> List[Finding]:
    """Scan `targets` (default: all of `root`). Deny terms come from .organizer-deny.txt,
    allowed literals from .organizer-allow.txt, both in `root`."""
    deny = load_terms(root / ".organizer-deny.txt")
    allow = set(load_terms(root / ".organizer-allow.txt"))
    findings: List[Finding] = []
    for path in iter_files(targets or [root]):
        if path.name in (".organizer-deny.txt", ".organizer-allow.txt"):
            continue
        lines = read_lines(path)
        if lines is None:
            continue
        try:
            rel = str(path.relative_to(root))
        except ValueError:
            rel = str(path)
        for i, line in enumerate(lines, 1):
            if IGNORE_MARKER in line:
                continue
            low = line.lower()
            for m in EMAIL_RE.finditer(line):
                if not _safe_email(m.group(0), allow):
                    findings.append(Finding(rel, i, "email address"))
            for m in PHONE_RE.finditer(line):
                if not _safe_phone(m.group(0)) and m.group(0).lower() not in allow:
                    findings.append(Finding(rel, i, "phone number"))
            for kind, rx in SECRET_PATTERNS:
                if rx.search(line):
                    findings.append(Finding(rel, i, "secret (%s)" % kind))
            for m in ASSIGN_RE.finditer(line):
                val = m.group(2).lower()
                if not any(h in val for h in PLACEHOLDER_HINTS):
                    findings.append(Finding(rel, i, "hard-coded %s" % m.group(1).lower()))
            for term in deny:
                if term in low:
                    findings.append(Finding(rel, i, "denied term (see .organizer-deny.txt)"))
    return findings
