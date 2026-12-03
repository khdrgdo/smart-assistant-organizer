"""Create and edit a workspace: init, new, log, decide, touch, mark, archive."""

from __future__ import annotations

import re
import shutil
from pathlib import Path
from typing import Dict, List, Optional

from .core import (
    SECTION_ALIASES,
    STATUSES,
    canonical_section,
    list_projects,
    load_config,
    read_project,
    slugify,
    today,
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


def _render(text: str, values: Dict[str, str]) -> str:
    for key, val in values.items():
        text = text.replace("{{%s}}" % key, val)
    return text


def init(target: Path, lang: str = "en", agents: Optional[List[str]] = None, ci: bool = False) -> List[str]:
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
        (target / sub / ".gitkeep").write_text("", encoding="utf-8")
    for dest, name in files.items():
        text = _render((src / name).read_text(encoding="utf-8"), values)
        (target / dest).write_text(text, encoding="utf-8")
        created.append(dest)
    (target / ".organizer.toml").write_text(
        "# Instinct Organizer settings. Flat `key = value` lines.\n"
        'language = "%s"\n'
        "stale_days = 14\n"
        "max_project_lines = 150\n"
        "max_status_lines = 80\n"
        "max_agents_lines = 200\n" % lang,
        encoding="utf-8",
    )
    created.append(".organizer.toml")
    for a in agents:
        dest = POINTER_FILES[a]
        out = target / dest
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(POINTER_AR if lang == "ar" else POINTER, encoding="utf-8")
        created.append(dest)
    if ci:
        out = target / ".github" / "workflows" / "organizer.yml"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text((TEMPLATES / "workspace-ci.yml").read_text(encoding="utf-8"), encoding="utf-8")
        created.append(".github/workflows/organizer.yml")
    write_status(target)
    return created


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


def _require_project(root: Path, slug: str) -> Path:
    path = root / "projects" / ("%s.md" % slug)
    if not path.is_file():
        known = ", ".join(p.slug for p in list_projects(root)) or "none yet"
        raise OrganizerError("no project %r (projects: %s)" % (slug, known))
    return path


def new_project(root: Path, name: str, status: str = "active") -> Path:
    if status not in STATUSES:
        raise OrganizerError("status must be one of: %s" % ", ".join(STATUSES))
    cfg = load_config(root)
    slug = slugify(name)
    path = root / "projects" / ("%s.md" % slug)
    if path.exists():
        raise OrganizerError("projects/%s.md already exists" % slug)
    tpl_path = root / "projects" / "_TEMPLATE.md"
    template = (tpl_path if tpl_path.is_file() else TEMPLATES / cfg["language"] / "project.md").read_text(encoding="utf-8")
    text = _render(template, {"title": name.strip(), "date": str(today()), "status": status})
    path.write_text(text, encoding="utf-8")
    write_status(root)
    return path


def touch(root: Path, slug: str) -> None:
    path = _require_project(root, slug)
    text = path.read_text(encoding="utf-8")
    path.write_text(_frontmatter_set(text, "updated", str(today())), encoding="utf-8")
    write_status(root)


def mark(root: Path, slug: str, status: str) -> None:
    if status not in STATUSES:
        raise OrganizerError("status must be one of: %s" % ", ".join(STATUSES))
    path = _require_project(root, slug)
    text = _frontmatter_set(path.read_text(encoding="utf-8"), "status", status)
    text = _frontmatter_set(text, "updated", str(today()))
    path.write_text(text, encoding="utf-8")
    write_status(root)


def log(root: Path, text: str, project: Optional[str] = None) -> Path:
    if not text.strip():
        raise OrganizerError("nothing to log")
    if project:
        _require_project(root, project)
    day = today()
    folder = root / "log"
    folder.mkdir(exist_ok=True)
    path = folder / ("%04d-%02d.md" % (day.year, day.month))
    content = path.read_text(encoding="utf-8") if path.is_file() else "# Log %04d-%02d\n" % (day.year, day.month)
    heading = "## %s" % day
    if heading not in content.split("\n"):
        content = content.rstrip("\n") + "\n\n" + heading + "\n"
    entry = "- %s%s" % ("(%s) " % project if project else "", " ".join(text.split()))
    content = content.rstrip("\n") + "\n" + entry + "\n"
    path.write_text(content, encoding="utf-8")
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
    content = path.read_text(encoding="utf-8")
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
    path.write_text(content, encoding="utf-8")
    write_status(root)
    return num


def archive(root: Path, slug: str) -> Path:
    path = _require_project(root, slug)
    dest = root / "archive" / path.name
    if dest.exists():
        raise OrganizerError("archive/%s already exists" % path.name)
    text = _frontmatter_set(path.read_text(encoding="utf-8"), "status", "done")
    path.write_text(text, encoding="utf-8")
    shutil.move(str(path), str(dest))
    write_status(root)
    return dest
