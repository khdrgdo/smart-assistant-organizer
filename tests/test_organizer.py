import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from smart_assistant_organizer import core, guard, workspace
from smart_assistant_organizer.check import run_checks
from smart_assistant_organizer.cli import main
from smart_assistant_organizer.status import generated_block, status_is_current, write_status

ROOT = Path(__file__).resolve().parent.parent


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "ws"
        os.environ["ORGANIZER_TODAY"] = "2026-03-20"
        workspace.init(self.root)

    def tearDown(self):
        os.environ.pop("ORGANIZER_TODAY", None)
        self.tmp.cleanup()

    def levels(self):
        return [(i.level, i.where, i.message) for i in run_checks(self.root)]


class InitTests(Base):
    def test_init_creates_expected_files(self):
        for name in ("AGENTS.md", "STATUS.md", "README.md", ".organizer.toml", "projects/_TEMPLATE.md"):
            self.assertTrue((self.root / name).is_file(), name)

    def test_init_refuses_to_overwrite(self):
        with self.assertRaises(workspace.OrganizerError):
            workspace.init(self.root)

    def test_fresh_workspace_is_clean(self):
        self.assertEqual(self.levels(), [])

    def test_budget_counts_always_read_files_separately(self):
        workspace.new_project(self.root, "Garden")
        report = workspace.budget(self.root)
        names = [f["file"] for f in report["files"]]
        self.assertIn("AGENTS.md", names)
        self.assertIn("STATUS.md", names)
        self.assertTrue(any(n.startswith("projects/") for n in names))
        always = [f for f in report["files"] if f["when"] == "every session"]
        self.assertEqual(report["start_tokens"], sum(f["tokens"] for f in always))
        self.assertGreater(report["start_tokens"], 0)
        self.assertEqual(main(["budget", "--root", str(self.root)]), 0)

    def test_html_dashboard_survives_two_projects_with_the_same_review_date(self):
        workspace.new_project(self.root, "Alpha")
        workspace.new_project(self.root, "Beta")
        out = Path(self.tmp.name) / "page.html"
        self.assertEqual(main(["status", "--html", str(out), "--root", str(self.root)]), 0)
        page = out.read_text(encoding="utf-8")
        self.assertLess(page.index("Alpha"), page.index("Beta"))

    def test_terminal_status_shows_slug_and_marks_cut_titles(self):
        workspace.new_project(self.root, "A very long project title that does not fit in the column")
        from smart_assistant_organizer.status import terminal_view
        view = terminal_view(self.root)
        self.assertIn("slug: a-very-long-project-title", view)
        self.assertIn("\u2026", view)

    def test_guard_flags_a_phone_number_that_only_contains_an_ascending_run(self):
        f = Path(self.tmp.name) / "note.txt"
        f.write_text("call 0912345678 today\n", encoding="utf-8")  # organizer-guard: ignore
        self.assertTrue(guard.scan(Path(self.tmp.name), [f]))
        f.write_text("fake 1234567890 and 0123456789\n", encoding="utf-8")
        self.assertFalse(guard.scan(Path(self.tmp.name), [f]))

    def test_agent_pointer_files_and_ci(self):
        other = Path(self.tmp.name) / "ws2"
        created = workspace.init(other, "en", ["claude", "gemini", "copilot"], ci=True)
        self.assertIn("CLAUDE.md", created)
        self.assertIn(".github/workflows/organizer.yml", created)
        self.assertIn("AGENTS.md", (other / "CLAUDE.md").read_text(encoding="utf-8"))

    def test_unknown_agent_rejected(self):
        with self.assertRaises(workspace.OrganizerError):
            workspace.init(Path(self.tmp.name) / "x", "en", ["nope"])


class FrontmatterTests(unittest.TestCase):
    def test_trailing_comment_and_hash_in_title(self):
        meta, _, err = core.split_frontmatter("---\ntitle: Fix issue #5\nstatus: active   # idea | active\nupdated: '2026-03-01'\n---\nbody\n")
        self.assertIsNone(err)
        self.assertEqual((meta["title"], meta["status"], meta["updated"]), ("Fix issue #5", "active", "2026-03-01"))

    def test_unclosed_frontmatter(self):
        _, _, err = core.split_frontmatter("---\ntitle: x\n")
        self.assertIn("not closed", err)


class ProjectTests(Base):
    def test_new_project_updates_status_and_is_valid(self):
        workspace.new_project(self.root, "Garden Plan")
        self.assertTrue((self.root / "projects" / "garden-plan.md").is_file())
        self.assertIn("garden-plan", (self.root / "STATUS.md").read_text(encoding="utf-8"))
        warns = [m for lvl, _, m in self.levels() if lvl == "error"]
        self.assertEqual(warns, [])

    def test_duplicate_project_rejected(self):
        workspace.new_project(self.root, "A")
        with self.assertRaises(workspace.OrganizerError):
            workspace.new_project(self.root, "A")

    def test_arabic_slug_keeps_diacritics(self):
        self.assertEqual(core.slugify("تعلّم الإسبانية"), "تعلّم-الإسبانية")
        self.assertEqual(core.slugify("  Hello,  World! "), "hello-world")
        self.assertEqual(core.slugify("!!!"), "project")

    def test_empty_sections_warn(self):
        workspace.new_project(self.root, "A")
        msgs = [m for lvl, _, m in self.levels() if lvl == "warn"]
        self.assertTrue(any("Now" in m for m in msgs))
        self.assertTrue(any("Next step" in m for m in msgs))

    def test_stale_project_warns_then_touch_clears(self):
        workspace.new_project(self.root, "A")
        path = self.root / "projects" / "a.md"
        path.write_text(path.read_text(encoding="utf-8").replace("updated: 2026-03-20", "updated: 2026-01-01"), encoding="utf-8")
        write_status(self.root)
        self.assertTrue(any("not updated for" in m for _, _, m in self.levels()))
        workspace.touch(self.root, "a")
        self.assertFalse(any("not updated for" in m for _, _, m in self.levels()))

    def test_future_date_and_bad_status_are_errors(self):
        workspace.new_project(self.root, "A")
        path = self.root / "projects" / "a.md"
        text = path.read_text(encoding="utf-8").replace("updated: 2026-03-20", "updated: 2027-01-01").replace("status: active", "status: busy")
        path.write_text(text, encoding="utf-8")
        errs = [m for lvl, _, m in self.levels() if lvl == "error"]
        self.assertTrue(any("future" in m for m in errs))
        self.assertTrue(any("not one of" in m for m in errs))

    def test_missing_frontmatter_is_error(self):
        (self.root / "projects" / "bad.md").write_text("# no frontmatter\n", encoding="utf-8")
        self.assertTrue(any("frontmatter" in m for lvl, _, m in self.levels() if lvl == "error"))

    def test_archive_moves_file(self):
        workspace.new_project(self.root, "A")
        workspace.archive(self.root, "a")
        self.assertTrue((self.root / "archive" / "a.md").is_file())
        self.assertFalse((self.root / "projects" / "a.md").exists())
        self.assertTrue(status_is_current(self.root))


class StatusDriftTests(Base):
    def test_hand_edited_project_makes_status_stale(self):
        workspace.new_project(self.root, "A")
        path = self.root / "projects" / "a.md"
        path.write_text(path.read_text(encoding="utf-8").replace("## Next step\n", "## Next step\nCall the council\n"), encoding="utf-8")
        errs = [m for lvl, _, m in self.levels() if lvl == "error"]
        self.assertTrue(any("out of date" in m for m in errs))
        write_status(self.root)
        self.assertTrue(status_is_current(self.root))
        self.assertIn("Call the council", generated_block(self.root))

    def test_generated_block_is_date_independent(self):
        workspace.new_project(self.root, "A")
        first = generated_block(self.root)
        os.environ["ORGANIZER_TODAY"] = "2027-01-01"
        self.assertEqual(first, generated_block(self.root))

    def test_waiting_counts(self):
        workspace.new_project(self.root, "A")
        path = self.root / "projects" / "a.md"
        text = path.read_text(encoding="utf-8").replace("## Waiting\n", "## Waiting\n- [ ] me: one\n- [ ] assistant: two\n- [x] assistant: done\n- [ ] me: three\n")
        path.write_text(text, encoding="utf-8")
        p = core.read_project(path)
        self.assertEqual([(w.owner, w.done) for w in p.waiting()], [("me", False), ("assistant", False), ("assistant", True), ("me", False)])

    def test_pipe_in_next_step_is_escaped(self):
        workspace.new_project(self.root, "A")
        path = self.root / "projects" / "a.md"
        path.write_text(path.read_text(encoding="utf-8").replace("## Next step\n", "## Next step\nPick a | b\n"), encoding="utf-8")
        self.assertIn("a \\| b", generated_block(self.root))


class DecisionTests(Base):
    def setUp(self):
        super().setUp()
        workspace.new_project(self.root, "A")

    def test_decide_numbers_and_supersede(self):
        self.assertEqual(workspace.decide(self.root, "a", "Use X"), 1)
        self.assertEqual(workspace.decide(self.root, "a", "Use Y", supersedes=1), 2)
        p = core.read_project(self.root / "projects" / "a.md")
        self.assertEqual([(d.num, d.supersedes) for d in p.decisions()], [(1, None), (2, 1)])
        self.assertIn("[superseded by D2]", (self.root / "projects" / "a.md").read_text(encoding="utf-8"))
        self.assertEqual([m for lvl, _, m in self.levels() if lvl == "error"], [])

    def test_supersede_unknown_decision_fails(self):
        with self.assertRaises(workspace.OrganizerError):
            workspace.decide(self.root, "a", "Use Y", supersedes=5)

    def test_check_catches_duplicate_and_dangling(self):
        path = self.root / "projects" / "a.md"
        text = path.read_text(encoding="utf-8").replace(
            "## Decisions\n", "## Decisions\n- D1 2026-03-01: a\n- D1 2026-03-02: b\n- D3 2026-03-03 (supersedes D9): c\n"
        )
        path.write_text(text, encoding="utf-8")
        write_status(self.root)
        errs = " ".join(m for lvl, _, m in self.levels() if lvl == "error")
        self.assertIn("appears twice", errs)
        self.assertIn("does not exist", errs)

    def test_decision_added_when_section_missing(self):
        path = self.root / "projects" / "a.md"
        text = path.read_text(encoding="utf-8").split("## Decisions")[0]
        path.write_text(text, encoding="utf-8")
        workspace.decide(self.root, "a", "Z")
        self.assertIn("- D1", path.read_text(encoding="utf-8"))


class LogTests(Base):
    def test_log_appends_by_day_and_touches_project(self):
        workspace.new_project(self.root, "A")
        path = self.root / "projects" / "a.md"
        path.write_text(path.read_text(encoding="utf-8").replace("updated: 2026-03-20", "updated: 2026-03-01"), encoding="utf-8")
        workspace.log(self.root, "first", "a")
        workspace.log(self.root, "second  line", None)
        text = (self.root / "log" / "2026-03.md").read_text(encoding="utf-8")
        self.assertEqual(text.count("## 2026-03-20"), 1)
        self.assertIn("- (a) first", text)
        self.assertIn("- second line", text)
        self.assertIn("updated: 2026-03-20", path.read_text(encoding="utf-8"))

    def test_log_unknown_project_fails(self):
        with self.assertRaises(workspace.OrganizerError):
            workspace.log(self.root, "x", "ghost")


class GuardTests(unittest.TestCase):
    def scan_text(self, text, deny=None):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "note.md").write_text(text, encoding="utf-8")
            if deny:
                (root / ".organizer-deny.txt").write_text(deny, encoding="utf-8")
            return [f.kind for f in guard.scan(root)]

    def test_flags_real_looking_email_and_phone(self):
        kinds = self.scan_text("write to jane.doe@gmail.com or call +44 7700 900123\n")  # organizer-guard: ignore
        self.assertIn("email address", kinds)
        self.assertIn("phone number", kinds)

    def test_allows_fictional_data(self):
        self.assertEqual(self.scan_text("hi sam@example.com, +1 555 0100 0199, v+1.2.3\n"), [])

    def test_flags_secret_shapes(self):
        token = "gh" + "p_" + "A" * 30
        self.assertTrue(any("secret" in k for k in self.scan_text("t = %s\n" % token)))
        self.assertTrue(any("password" in k for k in self.scan_text("password: hunter2hunter2\n")))  # organizer-guard: ignore

    def test_placeholders_are_not_flagged(self):
        self.assertEqual(self.scan_text("password: <your-password>\ntoken = xxxxxxxxxx\n"), [])

    def test_ignore_marker(self):
        self.assertEqual(self.scan_text("mail me@gmail.com  organizer-guard: ignore\n"), [])

    def test_deny_terms(self):
        self.assertIn("denied term (see .organizer-deny.txt)", self.scan_text("Meeting with Acme Corp\n", deny="acme corp\n"))

    def test_matched_text_never_printed(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "n.md").write_text("jane.doe@gmail.com\n", encoding="utf-8")  # organizer-guard: ignore
            for f in guard.scan(root):
                self.assertNotIn("jane", repr(f))


class CliTests(Base):
    def run_cli(self, *args):
        cwd = os.getcwd()
        os.chdir(self.root)
        try:
            return main(list(args))
        finally:
            os.chdir(cwd)

    def test_cli_flow(self):
        self.assertEqual(self.run_cli("new", "Demo"), 0)
        self.assertEqual(self.run_cli("decide", "demo", "Go"), 0)
        self.assertEqual(self.run_cli("log", "talked", "-p", "demo"), 0)
        self.assertEqual(self.run_cli("status", "--write"), 0)
        self.assertEqual(self.run_cli("check"), 0)  # warnings only
        self.assertEqual(self.run_cli("check", "--strict"), 1)
        self.assertEqual(self.run_cli("guard"), 0)

    def test_cli_error_exit_code(self):
        self.assertEqual(self.run_cli("touch", "ghost"), 2)

    def test_outside_workspace(self):
        with tempfile.TemporaryDirectory() as d:
            cwd = os.getcwd()
            os.chdir(d)
            try:
                self.assertEqual(main(["status"]), 2)
            finally:
                os.chdir(cwd)

    def test_html_page_has_rtl_for_arabic(self):
        ar = Path(self.tmp.name) / "ar"
        workspace.init(ar, "ar")
        workspace.new_project(ar, "مشروع")
        out = ar / "s.html"
        self.assertEqual(main(["--root", str(ar), "status", "--html", str(out)]), 0)
        self.assertIn("dir='rtl'", out.read_text(encoding="utf-8"))

    def test_html_dashboard_stats_and_timeline(self):
        workspace.new_project(self.root, "Alpha")
        workspace.new_project(self.root, "Beta", status="done")
        alpha = self.root / "projects" / "alpha.md"
        alpha.write_text(
            alpha.read_text(encoding="utf-8").replace("updated: 2026-03-20", "updated: 2026-03-01"),
            encoding="utf-8",
        )
        try:
            out = Path(self.tmp.name) / "dash.html"
            self.assertEqual(main(["--root", str(self.root), "status", "--html", str(out)]), 0)
            page = out.read_text(encoding="utf-8")
            self.assertIn("<div class='stats'>", page)
            self.assertIn("<b>2</b><span>Total</span>", page)
            self.assertIn("<b>1</b><span>Stale</span>", page)  # Alpha: 19 days > 14
            self.assertIn("<b>1</b><span>Done</span>", page)
            self.assertIn("Review timeline", page)
            self.assertIn("<li class='over'><time>2026-03-15</time><span>Alpha</span>", page)
            self.assertNotIn("Beta</span></li>", page.split("timeline")[-1])  # done projects have no review
        finally:
            os.environ.pop("ORGANIZER_TODAY", None)


class PartialSlugTests(CliTests):
    def test_prefix_and_substring_match(self):
        self.run_cli("new", "Website redesign")
        self.run_cli("new", "Tax filing")
        self.assertEqual(self.run_cli("touch", "web"), 0)
        self.assertEqual(self.run_cli("mark", "filing", "waiting"), 0)
        self.assertEqual(self.run_cli("decide", "tax", "File by May"), 0)
        self.assertEqual(self.run_cli("log", "called", "-p", "web"), 0)
        self.assertIn("File by May", (self.root / "projects" / "tax-filing.md").read_text(encoding="utf-8"))

    def test_ambiguous_match_is_an_error(self):
        self.run_cli("new", "Tax 2025")
        self.run_cli("new", "Tax 2026")
        self.assertEqual(self.run_cli("touch", "tax"), 2)
        self.assertEqual(self.run_cli("touch", "tax-2026"), 0)

    def test_exact_slug_wins_over_longer_names(self):
        self.run_cli("new", "Tax")
        self.run_cli("new", "Tax audit")
        self.assertEqual(self.run_cli("touch", "tax"), 0)

    def test_unknown_still_errors(self):
        self.run_cli("new", "Demo")
        self.assertEqual(self.run_cli("touch", "zzz"), 2)


class ArabicMessageTests(Base):
    def test_arabic_messages(self):
        from smart_assistant_organizer.messages import MESSAGES, msg
        self.assertEqual(set(MESSAGES["en"]), set(MESSAGES["ar"]))
        self.assertIn("مشروع", msg("ar", "no_project", "x", "y"))
        self.assertEqual(msg("xx", "check_ok"), msg("en", "check_ok"))

    def test_arabic_workspace_reports_in_arabic(self):
        import io
        from contextlib import redirect_stdout
        workspace.init(self.root / "ar", "ar", [], False)
        cwd = os.getcwd()
        os.chdir(self.root / "ar")
        try:
            buf = io.StringIO()
            with redirect_stdout(buf):
                main(["new", "مشروع تجريبي"])
        finally:
            os.chdir(cwd)
        self.assertIn("تم إنشاء", buf.getvalue())


class McpTests(Base):
    def rpc(self, *msgs):
        import io, json
        from smart_assistant_organizer.mcp import serve
        out = io.StringIO()
        serve(self.root, io.StringIO("\n".join(json.dumps(m) for m in msgs) + "\n"), out)
        return [json.loads(l) for l in out.getvalue().splitlines()]

    def test_handshake_and_tools(self):
        r = self.rpc(
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-11-25", "capabilities": {}}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        )
        self.assertEqual(len(r), 2)  # the notification gets no reply
        self.assertEqual(r[0]["result"]["protocolVersion"], "2025-11-25")
        names = {t["name"] for t in r[1]["result"]["tools"]}
        self.assertIn("organizer_log", names)
        self.assertIn("organizer_status", names)

    def test_call_flow_and_errors(self):
        call = lambda i, n, a: {"jsonrpc": "2.0", "id": i, "method": "tools/call", "params": {"name": n, "arguments": a}}
        r = self.rpc(
            call(1, "organizer_new_project", {"name": "Website redesign"}),
            call(2, "organizer_decide", {"project": "web", "text": "Use plain HTML"}),
            call(3, "organizer_touch", {"project": "ghost"}),
            call(4, "organizer_status", {}),
            call(5, "nope", {}),
            {"jsonrpc": "2.0", "id": 6, "method": "bogus"},
        )
        self.assertFalse(r[0]["result"]["isError"])
        self.assertFalse(r[1]["result"]["isError"])
        self.assertTrue(r[2]["result"]["isError"])
        self.assertIn("Website redesign", r[3]["result"]["content"][0]["text"])
        self.assertEqual(r[4]["error"]["code"], -32602)
        self.assertEqual(r[5]["error"]["code"], -32601)
        self.assertIn("Use plain HTML", (self.root / "projects" / "website-redesign.md").read_text(encoding="utf-8"))

    def test_bad_json_does_not_kill_server(self):
        import io, json
        from smart_assistant_organizer.mcp import serve
        out = io.StringIO()
        serve(self.root, io.StringIO('not json\n{"jsonrpc":"2.0","id":1,"method":"ping"}\n'), out)
        lines = [json.loads(l) for l in out.getvalue().splitlines()]
        self.assertEqual(lines[0]["error"]["code"], -32700)
        self.assertEqual(lines[1]["result"], {})


class InitStarLineTests(Base):
    def test_init_prints_star_line_in_both_languages(self):
        import io
        from contextlib import redirect_stdout
        for lang, needle in (("en", "star on GitHub"), ("ar", "نجمة")):
            buf = io.StringIO()
            with redirect_stdout(buf):
                main(["init", str(self.root / lang), "--lang", lang])
            self.assertIn(needle, buf.getvalue())

    def test_init_and_budget_are_arabic_when_lang_is_ar(self):
        import io
        from contextlib import redirect_stdout
        ws = self.root / "arws"
        buf = io.StringIO()
        with redirect_stdout(buf):
            main(["init", str(ws), "--lang", "ar"])
        self.assertIn("تم إنشاء مساحة العمل", buf.getvalue())
        buf = io.StringIO()
        with redirect_stdout(buf):
            main(["--root", str(ws), "budget"])
        self.assertIn("توكن", buf.getvalue())
        self.assertNotIn("Every session", buf.getvalue())

    def test_new_project_has_tried_and_rejected_section(self):
        for lang, heading in (("en", "## Tried and rejected"), ("ar", "## جُرّب واستُبعد")):
            ws = self.root / ("rej-" + lang)
            main(["init", str(ws), "--lang", lang])
            main(["--root", str(ws), "new", "Demo"])
            text = (ws / "projects" / "demo.md").read_text(encoding="utf-8")
            self.assertIn(heading, text)
            self.assertEqual(main(["--root", str(ws), "doctor"]), 0)

    def test_hook_claude_prints_valid_session_start_config(self):
        import io, json
        from contextlib import redirect_stdout
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(main(["hook", "claude"]), 0)
        cfg = json.loads(buf.getvalue())
        entry = cfg["hooks"]["SessionStart"][0]
        self.assertIn("compact", entry["matcher"])
        self.assertEqual(entry["hooks"][0]["type"], "command")
        self.assertEqual(entry["hooks"][0]["command"], "organizer status")


class DoctorTests(CliTests):
    def test_healthy_workspace(self):
        self.run_cli("new", "Demo")
        self.assertEqual(self.run_cli("doctor"), 0)

    def test_guard_finding_makes_it_unhealthy(self):
        self.run_cli("new", "Demo")
        (self.root / "projects" / "demo.md").write_text(
            (self.root / "projects" / "demo.md").read_text(encoding="utf-8") + "\nmail jane.doe@gmail.com\n",  # organizer-guard: ignore
            encoding="utf-8")
        self.assertEqual(self.run_cli("doctor"), 1)

    def test_strict_fails_on_warnings(self):
        self.run_cli("new", "Demo")
        self.assertEqual(self.run_cli("doctor", "--strict"), 1)  # a fresh project has warnings, see `check --strict`

    def test_report_names_the_pieces(self):
        from smart_assistant_organizer.doctor import diagnose, render
        self.run_cli("new", "Demo")
        healthy, d = diagnose(self.root)
        text = render(d, healthy)
        for word in ("Context budget", "Check:", "Guard:", "doctor: healthy"):
            self.assertIn(word, text)


class ExampleTests(unittest.TestCase):
    """The shipped examples must stay valid and free of personal data."""

    def test_examples_check_and_guard(self):
        os.environ["ORGANIZER_TODAY"] = "2026-03-20"
        try:
            for name in ("workspace-en", "workspace-ar"):
                root = ROOT / "examples" / name
                issues = [i for i in run_checks(root) if i.level == "error" or "empty" in i.message]
                self.assertEqual(issues, [], name)
                self.assertEqual(guard.scan(root), [], name)
        finally:
            os.environ.pop("ORGANIZER_TODAY", None)


class InitPointerTests(unittest.TestCase):
    """init --agents must not silently overwrite existing pointer files."""

    def make_target(self, d):
        target = Path(d) / "ws"
        target.mkdir()
        (target / "CLAUDE.md").write_text("my own rules\n", encoding="utf-8")
        return target

    def test_existing_pointer_is_kept_and_reported(self):
        with tempfile.TemporaryDirectory() as d:
            target = self.make_target(d)
            result = workspace.init(target, "en", ["claude"])
            self.assertEqual((target / "CLAUDE.md").read_text(encoding="utf-8"), "my own rules\n")
            self.assertEqual(result.skipped, ["CLAUDE.md"])
            self.assertNotIn("CLAUDE.md", list(result))

    def test_force_overwrites_the_pointer(self):
        with tempfile.TemporaryDirectory() as d:
            target = self.make_target(d)
            result = workspace.init(target, "en", ["claude"], force=True)
            self.assertEqual(result.skipped, [])
            self.assertIn("CLAUDE.md", list(result))
            self.assertIn("AGENTS.md", (target / "CLAUDE.md").read_text(encoding="utf-8"))


class BomTests(Base):
    def test_utf8_bom_is_tolerated_everywhere(self):
        workspace.new_project(self.root, "A")
        path = self.root / "projects" / "a.md"
        path.write_text("\ufeff" + path.read_text(encoding="utf-8"), encoding="utf-8")
        cfg = self.root / ".organizer.toml"
        cfg.write_text("\ufeff" + cfg.read_text(encoding="utf-8"), encoding="utf-8")
        tpl = self.root / "projects" / "_TEMPLATE.md"
        tpl.write_text("\ufeff" + tpl.read_text(encoding="utf-8"), encoding="utf-8")
        self.assertEqual([m for lvl, _, m in self.levels() if lvl == "error"], [])
        self.assertEqual(core.load_config(self.root)["language"], "en")
        new = workspace.new_project(self.root, "B")
        self.assertTrue(new.read_text(encoding="utf-8").startswith("---"))


class GuardSkipTests(unittest.TestCase):
    def test_skipped_files_are_reported(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "big.txt").write_bytes(b"a" * (guard.MAX_BYTES + 1))
            (root / "img.bin").write_bytes(b"\xff\xd8\xff\xe0not-text")
            (root / "ok.md").write_text("hello\n", encoding="utf-8")
            report = guard.scan(root)
            self.assertEqual(list(report), [])
            skipped = {s.path: s.reason for s in report.skipped}
            self.assertIn("larger than", skipped["big.txt"])
            self.assertIn("UTF-8", skipped["img.bin"])
            self.assertNotIn("ok.md", skipped)

    def test_words_inside_a_value_do_not_hide_a_secret(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "n.md").write_text('password = "nonetheless-x9q7"\ntoken = "yourcat99"\n', encoding="utf-8")  # organizer-guard: ignore
            kinds = [f.kind for f in guard.scan(root)]
        self.assertIn("hard-coded password", kinds)
        self.assertIn("hard-coded token", kinds)

    def test_true_placeholders_still_pass(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "n.md").write_text('api_key = "your-api-key-here"\ntoken = "null-value-here"\n', encoding="utf-8")
            self.assertEqual(list(guard.scan(root)), [])


class GuardPhoneTests(unittest.TestCase):
    def scan_kinds(self, text):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "note.md").write_text(text, encoding="utf-8")
            return [f.kind for f in guard.scan(root)]

    def test_local_zero_phone_is_flagged(self):
        self.assertIn("phone number", self.scan_kinds("call 0915987321 now\n"))  # organizer-guard: ignore

    def test_changelog_example_number_is_flagged(self):
        # 0.1.1 promised that this exact number is detected; an ascending run inside a real number must not hide it.
        self.assertIn("phone number", self.scan_kinds("call 0912345678 now\n"))  # organizer-guard: ignore

    def test_00_prefix_phone_is_flagged(self):
        self.assertIn("phone number", self.scan_kinds("call 00249599887766 now\n"))  # organizer-guard: ignore

    def test_fictional_and_non_phones_pass(self):
        self.assertNotIn("phone number", self.scan_kinds("seq 0123456789 and 1234567890\n"))
        self.assertNotIn("phone number", self.scan_kinds("date 2026-03-20, pi 0.1234567, v0.1.28\n"))


class CorruptFileTests(Base):
    def test_one_corrupt_project_does_not_crash_check(self):
        workspace.new_project(self.root, "A")
        path = self.root / "projects" / "a.md"
        path.write_text(path.read_text(encoding="utf-8").replace("## Next step\n", "## Next step\nDo the thing\n"), encoding="utf-8")
        (self.root / "projects" / "bad.md").write_bytes(b"\xff\xfe invalid \x80")
        errors = [(w, m) for lvl, w, m in self.levels() if lvl == "error"]
        self.assertTrue(any(w == "projects/bad.md" and "UTF-8" in m for w, m in errors), errors)
        self.assertTrue(any("out of date" in m for _, m in errors), errors)
        self.assertEqual(main(["--root", str(self.root), "check"]), 1)


class DecisionFormatTests(Base):
    def test_decision_line_with_bad_date_warns(self):
        workspace.new_project(self.root, "A")
        path = self.root / "projects" / "a.md"
        path.write_text(path.read_text(encoding="utf-8").replace(
            "## Decisions\n", "## Decisions\n- D1 2026-1-2: bad date\n- D2 2026-01-02: fine\n"), encoding="utf-8")
        warns = [m for lvl, _, m in self.levels() if lvl == "warn"]
        self.assertTrue(any("decision line 1" in m and "ignored" in m for m in warns), warns)
        self.assertEqual([d.num for d in core.read_project(path).decisions()], [2])


class ConfigParsingTests(Base):
    def test_new_with_unsupported_language_fails_cleanly(self):
        (self.root / "projects" / "_TEMPLATE.md").unlink()
        cfg = self.root / ".organizer.toml"
        cfg.write_text(cfg.read_text(encoding="utf-8").replace('language = "en"', 'language = "fr"'), encoding="utf-8")
        with self.assertRaises(workspace.OrganizerError) as ctx:
            workspace.new_project(self.root, "A")
        self.assertIn("language", str(ctx.exception))

    def test_trailing_comment_in_config_is_stripped(self):
        (self.root / ".organizer.toml").write_text('language = "en"\nstale_days = 30  # a month\n', encoding="utf-8")
        loaded = core.load_config(self.root)
        self.assertEqual(loaded["stale_days"], "30")
        self.assertEqual(core.cfg_int(loaded, "stale_days"), 30)


class HtmlCommentTests(Base):
    def test_multiline_comment_does_not_leak_into_status(self):
        workspace.new_project(self.root, "A")
        path = self.root / "projects" / "a.md"
        path.write_text(path.read_text(encoding="utf-8").replace(
            "## Next step\n", "## Next step\n<!--\nold plan, do not show\n-->\nCall the council\n"), encoding="utf-8")
        block = generated_block(self.root)
        self.assertIn("Call the council", block)
        self.assertNotIn("old plan", block)
        self.assertEqual(core.read_project(path).next_step(), "Call the council")


class RootFlagTests(Base):
    def test_root_flag_works_before_and_after_the_subcommand(self):
        before = main(["--root", str(self.root), "check"])
        after = main(["check", "--root", str(self.root)])
        self.assertEqual(before, after)
        self.assertIn(after, (0, 1))


class AtomicWriteTests(unittest.TestCase):
    def test_failed_write_leaves_the_original_untouched(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "f.md"
            core.write_text_atomic(path, "original\n")
            real_replace = os.replace
            os.replace = lambda *_: (_ for _ in ()).throw(OSError("simulated crash"))
            try:
                with self.assertRaises(OSError):
                    core.write_text_atomic(path, "broken\n")
            finally:
                os.replace = real_replace
            self.assertEqual(path.read_text(encoding="utf-8"), "original\n")
            self.assertEqual(list(Path(d).glob("*.tmp")), [])


class WindowsNameTests(Base):
    def test_reserved_names_get_a_safe_slug(self):
        self.assertEqual(core.slugify("CON"), "con-project")
        self.assertEqual(core.slugify("aux"), "aux-project")
        self.assertEqual(core.slugify("Com1"), "com1-project")
        self.assertEqual(core.slugify("console"), "console")
        workspace.new_project(self.root, "NUL")
        self.assertTrue((self.root / "projects" / "nul-project.md").is_file())


class PackagingTests(unittest.TestCase):
    def test_module_entry_point_runs(self):
        env = dict(os.environ, PYTHONPATH=str(ROOT / "src"))
        out = subprocess.run([sys.executable, "-m", "smart_assistant_organizer", "--version"], capture_output=True, text=True, env=env)
        self.assertEqual(out.returncode, 0)
        self.assertIn("organizer", out.stdout)


if __name__ == "__main__":
    unittest.main()
