"""`organizer guard`: look for personal data and secrets before anything goes public.

Findings print the file, the line and the kind of match, never the matched text,
so a CI log cannot leak what the scan found. Files that are not scanned (too big,
not UTF-8) are listed as skipped instead of passing silently.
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
# International (+..., 00...) and local (0...) phone forms. The local form keeps
# the next digit glued to the leading 0, so "0 0 1280 320" (a viewBox) is not a phone.
PHONE_RE = re.compile(r"(?<![\w.])(?:\+\d{1,3}[\s().-]?|00\d{1,3}[\s().-]?|0)\d[\d\s().-]{6,}\d")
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
# Obvious placeholder markers, safe as substrings.
PLACEHOLDER_SUBSTRINGS = ("xxxx", "***", "...", "<", "example", "changeme", "placeholder", "redacted")
# Whole-word placeholders: the value must BE a placeholder phrase, not merely
# contain one of these words ("nonetheless-x9" or "yourcat99" are real secrets).
PLACEHOLDER_WORDS = {
    "your", "yours", "none", "null", "nil", "na", "here", "insert", "todo", "tbd",
    "change", "me", "my", "put", "fill", "in", "replace", "with", "this", "the",
    "a", "an", "api", "key", "token", "password", "passwd", "secret", "value", "goes",
}


def _placeholder(value: str) -> bool:
    low = value.lower()
    if any(h in low for h in PLACEHOLDER_SUBSTRINGS):
        return True
    words = [w for w in re.split(r"[^a-z0-9]+", low) if w]
    return bool(words) and all(w in PLACEHOLDER_WORDS for w in words)


@dataclass
class Finding:
    path: str
    line: int
    kind: str


@dataclass
class Skipped:
    path: str
    reason: str


class ScanReport(list):
    """The findings (a list, as before) plus a `.skipped` attribute: files guard
    did not scan, each with the reason. Skipped files are reported, never silent."""

    def __init__(self, findings=(), skipped=()):
        super().__init__(findings)
        self.skipped = list(skipped)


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
    ladder = "01234567890123456789"
    if "55501" in digits or len(set(digits)) == 1 or digits in ladder or digits in ladder[::-1]:
        return True  # fictional ranges: 555-01xx, one repeated digit, or a plain 0123456789 ladder
    return False


def read_lines(path: Path):
    """Return (lines, None), or (None, reason) for a file guard does not scan:
    larger than MAX_BYTES, not valid UTF-8 (e.g. an image), or unreadable."""
    try:
        if path.stat().st_size > MAX_BYTES:
            return None, "larger than %d bytes" % MAX_BYTES
        return path.read_text(encoding="utf-8").splitlines(), None
    except UnicodeDecodeError:
        return None, "not valid UTF-8"
    except OSError as e:
        return None, "could not be read (%s)" % (e.strerror or e)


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


def scan(root: Path, targets: Optional[List[Path]] = None) -> ScanReport:
    """Scan `targets` (default: all of `root`). Deny terms come from .organizer-deny.txt,
    allowed literals from .organizer-allow.txt, both in `root`.

    Returns a ScanReport: the findings list, with `.skipped` naming every file
    that was not scanned and why, so a run never looks clean while skipping files."""
    deny = load_terms(root / ".organizer-deny.txt")
    allow = set(load_terms(root / ".organizer-allow.txt"))
    findings: List[Finding] = []
    skipped: List[Skipped] = []
    for path in iter_files(targets or [root]):
        if path.name in (".organizer-deny.txt", ".organizer-allow.txt"):
            continue
        lines, why = read_lines(path)
        try:
            rel = str(path.relative_to(root))
        except ValueError:
            rel = str(path)
        if lines is None:
            skipped.append(Skipped(rel, why))
            continue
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
                if not _placeholder(m.group(2)):
                    findings.append(Finding(rel, i, "hard-coded %s" % m.group(1).lower()))
            for term in deny:
                if term in low:
                    findings.append(Finding(rel, i, "denied term (see .organizer-deny.txt)"))
    return ScanReport(findings, skipped)
