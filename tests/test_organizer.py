import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from instinct_organizer import core, guard, workspace
from instinct_organizer.check import run_checks
from instinct_organizer.cli import main
from instinct_organizer.status import generated_block, status_is_current, write_status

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


class PackagingTests(unittest.TestCase):
    def test_module_entry_point_runs(self):
        env = dict(os.environ, PYTHONPATH=str(ROOT / "src"))
        out = subprocess.run([sys.executable, "-m", "instinct_organizer", "--version"], capture_output=True, text=True, env=env)
        self.assertEqual(out.returncode, 0)
        self.assertIn("organizer", out.stdout)


if __name__ == "__main__":
    unittest.main()
