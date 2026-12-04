"""Create and edit a workspace: init, new, log, decide, touch, mark, archive."""

from __future__ import annotations

import os
import re
import shutil
from pathlib import Path
from typing import Dict, List, Optional

from .messages import msg
from .core import (
    SECTION_ALIASES,
    STATUSES,
    canonical_section,
    list_projects,
    load_config,
    read_project,
    read_text,
    slugify,
    today,
    write_text_atomic,
)
from .status import write_status

TEMPLATES = Path(__file__).parent / "templates"

POINTER = (
    "# Instructions\n\n"
    "Read `AGENTS.md` in this folder first and follow it. It is the single source of rules for this workspace.\n"
    "Then read `STATUS.md`. Do not load every project file; open only the ones the conversation needs.\n"
)
POINTER_AR = (
    "# التعليمات\n\n"
    "اقرأ ملف `AGENTS.md` في هذا المجلد أولاً والتزم به. هو المصدر الوحيد للقواعد.\n"
    "ثم اقرأ `STATUS.md`. لا تفتح كل ملفات المشاريع، افتح فقط ما تحتاجه المحادثة.\n"
)
POINTER_FILES = {
    "claude": "CLAUDE.md",
    "gemini": "GEMINI.md",
    "copilot": ".github/copilot-instructions.md",
}


class OrganizerError(Exception):
    pass


class InitResult(list):
    """The created paths (a list, as before) with a `.skipped` attribute: pointer
    files that already existed and were left untouched (see `init(force=...)`)."""

    def __init__(self, created=(), skipped=()):
        super().__init__(created)
        self.skipped = list(skipped)


def _render(text: str, values: Dict[str, str]) -> str:
    for key, val in values.items():
        text = text.replace("{{%s}}" % key, val)
    return text


def init(target: Path, lang: str = "en", agents: Optional[List[str]] = None, ci: bool = False, force: bool = False) -> InitResult:
    """Create a workspace. Existing pointer files (CLAUDE.md, ...) are kept and
    reported in `.skipped` unless force=True, never silently overwritten."""
    if lang not in ("en", "ar"):
        raise OrganizerError("language must be en or ar")
    target = target.resolve()
    if (target / ".organizer.toml").exists():
        raise OrganizerError("%s already has .organizer.toml. Nothing was changed." % target)
    agents = agents or []
    for a in agents:
        if a not in POINTER_FILES:
            raise OrganizerError("unknown agent %r (choose from: %s)" % (a, ", ".join(sorted(POINTER_FILES))))
    created: List[str] = []
    skipped: List[str] = []
    target.mkdir(parents=True, exist_ok=True)
    values = {"date": str(today()), "lang": lang}
    src = TEMPLATES / lang
    files = {
        "AGENTS.md": "AGENTS.md",
        "STATUS.md": "STATUS.md",
        "README.md": "WORKSPACE_README.md",
        ".gitignore": "gitignore",
        ".organizer-deny.txt": "organizer-deny.txt",
        "projects/_TEMPLATE.md": "project.md",
    }
    for dest, name in files.items():
        out = target / dest
        if out.exists():
            raise OrganizerError("%s already exists. Nothing was changed." % dest)
    (target / "projects").mkdir(exist_ok=True)
    for sub in ("log", "archive"):
        (target / sub).mkdir(exist_ok=True)
        write_text_atomic(target / sub / ".gitkeep", "")
    for dest, name in files.items():
        text = _render(read_text(src / name), values)
        write_text_atomic(target / dest, text)
        created.append(dest)
    write_text_atomic(
        target / ".organizer.toml",
        "# Smart Assistant Organizer settings. Flat `key = value` lines.\n"
        'language = "%s"\n'
        "stale_days = 14\n"
        "max_project_lines = 150\n"
        "max_status_lines = 80\n"
        "max_agents_lines = 200\n" % lang,
    )
    created.append(".organizer.toml")
    for a in agents:
        dest = POINTER_FILES[a]
        out = target / dest
        if out.exists() and not force:
            skipped.append(dest)
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        write_text_atomic(out, POINTER_AR if lang == "ar" else POINTER)
        created.append(dest)
    if ci:
        out = target / ".github" / "workflows" / "organizer.yml"
        out.parent.mkdir(parents=True, exist_ok=True)
        write_text_atomic(out, read_text(TEMPLATES / "workspace-ci.yml"))
        created.append(".github/workflows/organizer.yml")
    write_status(target)
    return InitResult(created, skipped)


def _frontmatter_set(text: str, key: str, value: str) -> str:
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        raise OrganizerError("file has no frontmatter")
    end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if end is None:
        raise OrganizerError("frontmatter is not closed")
    for i in range(1, end):
        if re.match(r"^%s\s*:" % re.escape(key), lines[i]):
            lines[i] = "%s: %s" % (key, value)
            return "\n".join(lines)
    lines.insert(end, "%s: %s" % (key, value))
    return "\n".join(lines)


def _append_in_section(text: str, key: str, new_line: str, heading_default: str) -> str:
    lines = text.split("\n")
    start = None
    in_fence = False
    for i, line in enumerate(lines):
        if line.strip().startswith("```"):
            in_fence = not in_fence
        m = None if in_fence else re.match(r"^##\s+(.+?)\s*$", line)
        if m and canonical_section(m.group(1)) == key:
            start = i
            break
    if start is None:
        while lines and lines[-1] == "":
            lines.pop()
        lines += ["", "## " + heading_default, new_line, ""]
        return "\n".join(lines)
    end = len(lines)
    for j in range(start + 1, len(lines)):
        if re.match(r"^##\s+", lines[j]):
            end = j
            break
    insert_at = end
    while insert_at - 1 > start and lines[insert_at - 1].strip() == "":
        insert_at -= 1
    lines.insert(insert_at, new_line)
    return "\n".join(lines)


def resolve_slug(root: Path, text: str) -> str:
    """Exact slug first, then a unique prefix, then a unique substring. Ambiguity is an error."""
    lang = load_config(root).get("language", "en")
    slugs = [p.slug for p in list_projects(root)]
    want = text.strip().lower()
    if want.endswith(".md"):
        want = want[:-3]
    if want in slugs:
        return want
    for matches in ([s for s in slugs if want and s.startswith(want)],
                    [s for s in slugs if want and want in s]):
        if len(matches) == 1:
            return matches[0]
        if len(matches) > 1:
            raise OrganizerError(msg(lang, "ambiguous", text, ", ".join(sorted(matches))))
    known = ", ".join(slugs) or msg(lang, "none_yet")
    raise OrganizerError(msg(lang, "no_project", text, known))


def _require_project(root: Path, slug: str) -> Path:
    return root / "projects" / ("%s.md" % resolve_slug(root, slug))


def new_project(root: Path, name: str, status: str = "active") -> Path:
    if status not in STATUSES:
        raise OrganizerError("status must be one of: %s" % ", ".join(STATUSES))
    cfg = load_config(root)
    lang = cfg.get("language", "en")
    if lang not in ("en", "ar"):
        raise OrganizerError(".organizer.toml: unsupported language %r (choose en or ar)" % lang)
    slug = slugify(name)
    path = root / "projects" / ("%s.md" % slug)
    if path.exists():
        raise OrganizerError("projects/%s.md already exists" % slug)
    tpl_path = root / "projects" / "_TEMPLATE.md"
    template = read_text(tpl_path if tpl_path.is_file() else TEMPLATES / lang / "project.md")
    text = _render(template, {"title": name.strip(), "date": str(today()), "status": status})
    write_text_atomic(path, text)
    write_status(root)
    return path


def touch(root: Path, slug: str) -> None:
    path = _require_project(root, slug)
    write_text_atomic(path, _frontmatter_set(read_text(path), "updated", str(today())))
    write_status(root)


def mark(root: Path, slug: str, status: str) -> None:
    if status not in STATUSES:
        raise OrganizerError("status must be one of: %s" % ", ".join(STATUSES))
    path = _require_project(root, slug)
    text = _frontmatter_set(read_text(path), "status", status)
    text = _frontmatter_set(text, "updated", str(today()))
    write_text_atomic(path, text)
    write_status(root)


def log(root: Path, text: str, project: Optional[str] = None) -> Path:
    if not text.strip():
        raise OrganizerError("nothing to log")
    if project:
        project = resolve_slug(root, project)
    day = today()
    folder = root / "log"
    folder.mkdir(exist_ok=True)
    path = folder / ("%04d-%02d.md" % (day.year, day.month))
    content = read_text(path) if path.is_file() else "# Log %04d-%02d\n" % (day.year, day.month)
    heading = "## %s" % day
    if heading not in content.split("\n"):
        content = content.rstrip("\n") + "\n\n" + heading + "\n"
    entry = "- %s%s" % ("(%s) " % project if project else "", " ".join(text.split()))
    content = content.rstrip("\n") + "\n" + entry + "\n"
    write_text_atomic(path, content)
    if project:
        touch(root, project)
    return path


def decide(root: Path, slug: str, text: str, supersedes: Optional[int] = None) -> int:
    path = _require_project(root, slug)
    project = read_project(path)
    existing = {d.num: d for d in project.decisions()}
    if supersedes is not None and supersedes not in existing:
        raise OrganizerError("D%d does not exist in %s" % (supersedes, slug))
    num = max(existing) + 1 if existing else 1
    content = read_text(path)
    if supersedes is not None:
        old = existing[supersedes]
        pattern = re.compile(r"^(\s*-\s*D%d\s+\d{4}-\d{2}-\d{2}.*?)(\s*\[superseded by D\d+\])?$" % supersedes, re.M)
        content = pattern.sub(lambda m: "%s [superseded by D%d]" % (m.group(1), num), content, count=1)
        assert old
    tag = " (supersedes D%d)" % supersedes if supersedes is not None else ""
    line = "- D%d %s%s: %s" % (num, today(), tag, " ".join(text.split()))
    cfg = load_config(root)
    default_heading = "القرارات" if cfg["language"] == "ar" else "Decisions"
    content = _append_in_section(content, "decisions", line, default_heading)
    content = _frontmatter_set(content, "updated", str(today()))
    write_text_atomic(path, content)
    write_status(root)
    return num


def archive(root: Path, slug: str) -> Path:
    path = _require_project(root, slug)
    dest = root / "archive" / path.name
    if dest.exists():
        raise OrganizerError("archive/%s already exists" % path.name)
    text = _frontmatter_set(read_text(path), "status", "done")
    write_text_atomic(path, text)
    shutil.move(str(path), str(dest))
    write_status(root)
    return dest


def budget(root: Path) -> dict:
    """Estimate how much text an assistant reads: always-read files vs. per-project files.

    Tokens are estimated as characters / 4, which is close enough to compare sizes.
    """
    def entry(path: Path, when: str) -> dict:
        text = path.read_text(encoding="utf-8")
        return {
            "file": str(path.relative_to(root)).replace(os.sep, "/"),
            "lines": len(text.splitlines()),
            "tokens": (len(text) + 3) // 4,
            "when": when,
        }

    files = []
    for name in ("AGENTS.md", "STATUS.md"):
        if (root / name).is_file():
            files.append(entry(root / name, "every session"))
    projects = sorted(p for p in (root / "projects").glob("*.md") if not p.name.startswith("_")) if (root / "projects").is_dir() else []
    proj_rows = [entry(p, "when working on it") for p in projects]
    files.extend(proj_rows)
    start = sum(f["tokens"] for f in files if f["when"] == "every session")
    avg = sum(f["tokens"] for f in proj_rows) // len(proj_rows) if proj_rows else 0
    return {
        "files": files,
        "start_tokens": start,
        "avg_project_tokens": avg,
        "total_tokens": sum(f["tokens"] for f in files),
    }
