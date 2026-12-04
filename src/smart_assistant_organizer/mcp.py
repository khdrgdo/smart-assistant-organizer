"""A small MCP server over stdio, so MCP-capable assistants can use the workspace as tools.

Standard library only. It speaks newline-delimited JSON-RPC 2.0 and the
`initialize` handshake of MCP revisions up to 2025-11-25. It acts only on the
workspace it was started in (`organizer mcp` or `organizer --root PATH mcp`).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Callable, Dict, Optional

from . import __version__, workspace
from .check import run_checks
from .guard import scan
from .status import terminal_view

SUPPORTED = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")


def _obj(props: Dict[str, Any], required=()) -> Dict[str, Any]:
    return {"type": "object", "properties": props, "required": list(required)}


_S = {"type": "string"}

TOOLS: Dict[str, Dict[str, Any]] = {
    "organizer_status": {
        "description": "Overview of all projects: status, next review, open items. Read this first in a session.",
        "inputSchema": _obj({}),
    },
    "organizer_check": {
        "description": "Lint the workspace: stale projects, STATUS.md drift, broken decision lines.",
        "inputSchema": _obj({}),
    },
    "organizer_budget": {
        "description": "Estimated tokens an assistant reads per session and per project.",
        "inputSchema": _obj({}),
    },
    "organizer_doctor": {
        "description": "One health report: check + guard + context budget. Run it before ending a session.",
        "inputSchema": _obj({}),
    },
    "organizer_guard": {
        "description": "Scan the workspace for personal data and secrets. Matched text is never returned.",
        "inputSchema": _obj({}),
    },
    "organizer_log": {
        "description": "Add a dated line to the conversation log, optionally tied to a project (partial names work).",
        "inputSchema": _obj({"text": _S, "project": _S}, ["text"]),
    },
    "organizer_decide": {
        "description": "Record a numbered decision in a project (partial names work).",
        "inputSchema": _obj({"project": _S, "text": _S, "supersedes": {"type": "integer"}}, ["project", "text"]),
    },
    "organizer_touch": {
        "description": "Confirm a project is still accurate (sets its updated date to today).",
        "inputSchema": _obj({"project": _S}, ["project"]),
    },
    "organizer_new_project": {
        "description": "Create a new project file.",
        "inputSchema": _obj({"name": _S}, ["name"]),
    },
}


def _call(root: Path, name: str, a: Dict[str, Any]) -> str:
    if name == "organizer_status":
        return terminal_view(root)
    if name == "organizer_check":
        issues = run_checks(root)
        if not issues:
            return "check: all good"
        return "\n".join("%s %s: %s" % (i.level.upper(), i.where, i.message) for i in issues)
    if name == "organizer_budget":
        return json.dumps(workspace.budget(root), indent=2, ensure_ascii=False)
    if name == "organizer_doctor":
        from .doctor import diagnose, render
        healthy, details = diagnose(root)
        return render(details, healthy)
    if name == "organizer_guard":
        report = scan(root, None)
        lines = ["%s:%d: %s" % (f.path, f.line, f.kind) for f in report]
        lines += ["SKIPPED %s (%s)" % (s.path, s.reason) for s in report.skipped]
        return "\n".join(lines) or "guard: clean"
    if name == "organizer_log":
        path = workspace.log(root, str(a.get("text", "")), a.get("project") or None)
        return "Logged in %s" % path.relative_to(root)
    if name == "organizer_decide":
        slug = workspace.resolve_slug(root, str(a.get("project", "")))
        n = workspace.decide(root, slug, str(a.get("text", "")), a.get("supersedes"))
        return "Recorded D%d in projects/%s.md" % (n, slug)
    if name == "organizer_touch":
        slug = workspace.resolve_slug(root, str(a.get("project", "")))
        workspace.touch(root, slug)
        return "%s marked as confirmed today" % slug
    if name == "organizer_new_project":
        path = workspace.new_project(root, str(a.get("name", "")))
        return "Created %s" % path.relative_to(root)
    raise KeyError(name)


def handle(root: Path, msg: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Return the response for one JSON-RPC message, or None for notifications."""
    mid = msg.get("id")
    method = msg.get("method")
    params = msg.get("params") or {}
    if mid is None:  # notification (initialized, cancelled, ...): no response
        return None

    def ok(result):
        return {"jsonrpc": "2.0", "id": mid, "result": result}

    def err(code, text):
        return {"jsonrpc": "2.0", "id": mid, "error": {"code": code, "message": text}}

    if method == "initialize":
        asked = params.get("protocolVersion")
        return ok({
            "protocolVersion": asked if asked in SUPPORTED else SUPPORTED[0],
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {"name": "smart-assistant-organizer", "version": __version__},
        })
    if method == "ping":
        return ok({})
    if method == "tools/list":
        return ok({"tools": [dict(name=n, **t) for n, t in TOOLS.items()]})
    if method == "tools/call":
        name = params.get("name")
        if name not in TOOLS:
            return err(-32602, "unknown tool: %s" % name)
        try:
            text = _call(root, name, params.get("arguments") or {})
            return ok({"content": [{"type": "text", "text": text}], "isError": False})
        except workspace.OrganizerError as e:
            return ok({"content": [{"type": "text", "text": "organizer: %s" % e}], "isError": True})
        except Exception as e:  # keep the server alive on any tool failure
            return ok({"content": [{"type": "text", "text": "%s: %s" % (type(e).__name__, e)}], "isError": True})
    return err(-32601, "method not found: %s" % method)


def serve(root: Path, stdin=None, stdout=None) -> int:
    stdin = stdin or sys.stdin
    stdout = stdout or sys.stdout
    for line in stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except ValueError:
            resp: Optional[Dict[str, Any]] = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "parse error"}}
        else:
            resp = handle(root, msg) if isinstance(msg, dict) else None
        if resp is not None:
            stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            stdout.flush()
    return 0
