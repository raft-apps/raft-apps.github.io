"""Checks the replies to "add my project" and "report", with a pretend GitHub.

    python -m unittest discover -s scripts
"""
import json
import re
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
import answer
import build
import update

TODAY = date(2026, 12, 28)
GOOD = {"repo": "ana/Notes", "description": "Keeps your notes in one simple place", "homepage": "", "stars": 0,
        "created": "2026-09-01", "pushed": "2026-12-20", "archived": False, "fork": False, "template": False,
        "license": "MIT", "language": "Python", "topics": []}


class Hub:
    """Answers like GitHub, from memory."""

    def __init__(self, *projects, ai=(), helpers=(), young=()):
        self.projects = {p["repo"].lower(): p for p in projects}
        self.ai, self.helpers, self.young = ai, helpers, young

    def project(self, repo): return self.projects.get(repo.lower())
    def signs_of_ai(self, repo): return repo in self.ai
    def owns(self, login, repo): return repo.split("/")[0].lower() == login.lower()
    def works_on(self, login, repo): return self.owns(login, repo) or login in self.helpers
    def account_age(self, login, today): return 5 if login in self.young else 900


def issue(number, title, login="ana", labels=(), **lines):
    return {"number": number, "title": title, "user": {"login": login, "id": sum(map(ord, login))},
            "labels": [{"name": x} for x in labels], "body": "\r\n".join(f"{k}: {v}" for k, v in lines.items())}


def empty():
    return {"added": {}, "hidden": {}, "kept": {}}


def ask(hub, saved, *issues):
    return [(a["number"], key, label, close) for a, key, _, label, close in answer.answer(issues, saved, hub, TODAY)]


class Reading(unittest.TestCase):
    def test_only_requests_from_the_site(self):
        for title in ("Hello", "Add: nothing", "Add: a/b c", "Add: a/..", "Add: $(rm -rf)/x", "Add: a/b;ls", "Add: a/b\nReport: c/d",
                      "Add: -x/y", "add: a/b", "Add: a/b/c", 'Add: a/"){evil}'):
            self.assertIsNone(answer.parse(issue(1, title)), title)
        a = answer.parse(issue(1, "Add: ana/Notes", Mine="yes", Shelf="office", Language="ro"))
        self.assertEqual((a["repo"], a["mine"], a["shelf"], a["language"]), ("ana/Notes", True, "office", "ro"))

    def test_strange_values_are_ignored(self):
        a = answer.parse(issue(1, "Report: a/b", Reason="other", Shelf="nope", Language="../../x"))
        self.assertEqual((a["reason"], a["shelf"], a["language"]), ("", "", "en"))
        self.assertIsNone(answer.parse({"number": 1, "title": None, "user": {"login": "x", "id": 1}, "body": None}))


class Adding(unittest.TestCase):
    def test_author(self):
        saved = empty()
        self.assertEqual(ask(Hub(GOOD), saved, issue(1, "Add: ana/notes", Mine="yes", Shelf="office")), [(1, "botAdded", "done", "completed")])
        entry = saved["added"]["ana/notes"]
        self.assertEqual((entry["repo"], entry["author"], entry["category"]), ("ana/Notes", True, "office"))

    def test_someone_else(self):
        saved = empty()
        for mine in ("yes", "no"):       # saying "it is mine" is checked
            self.assertEqual(ask(Hub(GOOD), saved, issue(1, "Add: ana/Notes", "dan", Mine=mine))[0][1], "botNoAi")
        self.assertEqual(saved, empty())
        self.assertEqual(ask(Hub(GOOD, ai=["ana/Notes"]), saved, issue(2, "Add: ana/Notes", "dan", Mine="no", Shelf="games"))[0][1], "botAdded")
        self.assertNotIn("category", saved["added"]["ana/notes"])
        self.assertNotIn("author", saved["added"]["ana/notes"])
        self.assertEqual(ask(Hub(GOOD, helpers=["dan"]), empty(), issue(3, "Add: ana/Notes", "dan", Mine="yes"))[0][1], "botAdded")

    def test_old_project_needs_its_author(self):
        old = Hub({**GOOD, "created": "2013-05-24"}, ai=["ana/Notes"])
        self.assertEqual(ask(old, empty(), issue(1, "Add: ana/Notes", "dan", Mine="no"))[0][1], "botNoAi")
        self.assertEqual(ask(old, empty(), issue(1, "Add: ana/Notes", Mine="yes"))[0][1], "botAdded")

    def test_rules(self):
        for change, key in (({"license": ""}, "noLicence"), ({"description": ""}, "noDescription"), ({"fork": True}, "noOriginal"),
                            ({"pushed": "2026-01-01"}, "noFresh"), ({"description": "Aimbot and wallhack cheat for shooters"}, "botNotAllowed")):
            saved = empty()
            got = ask(Hub({**GOOD, **change}), saved, issue(1, "Add: ana/Notes", Mine="yes"))
            self.assertEqual(got, [(1, key, "done", "not_planned")], change)
            self.assertEqual(saved["added"], {})
        self.assertEqual(ask(Hub(), empty(), issue(1, "Add: ana/Notes"))[0][1], "addNotFound")

    def test_too_new_waits(self):
        saved, hub = empty(), Hub({**GOOD, "created": "2026-12-20"})
        [(_, key, values, _, close)] = answer.answer([issue(1, "Add: ana/Notes", Mine="yes")], saved, hub, TODAY)
        self.assertEqual((key, values["date"], close), ("noAge", "2027-01-19", "completed"))
        self.assertIn("ana/notes", saved["added"])
        full = {**hub.projects["ana/notes"], "ai_commits": {}, "ai_files": [], "assets": []}
        [marked] = build.with_requests([full], saved)
        self.assertTrue(build.why_rejected(marked, TODAY))
        self.assertFalse(build.why_rejected(marked, date(2027, 1, 20)))      # appears by itself

    def test_hidden_stays_hidden(self):
        for why, login, key in (("reports", "ana", "botNotAllowed"), ("author", "dan", "botNotAllowed"), ("author", "ana", "botAdded")):
            saved = empty()
            answer.hide("ana/Notes", why, saved, TODAY)
            self.assertEqual(ask(Hub(GOOD, ai=["ana/Notes"]), saved, issue(1, "Add: ana/Notes", login, Mine="yes"))[0][1], key)

    def test_monthly_limit(self):
        many = [{**GOOD, "repo": f"ana/p{i}"} for i in range(12)]
        saved = empty()
        got = ask(Hub(*many), saved, *[issue(i, f"Add: ana/p{i}", Mine="yes") for i in range(12)])
        self.assertEqual([k for _, k, _, _ in got].count("botAdded"), answer.MAX_PER_MONTH)

    def test_one_failure_does_not_stop_the_rest(self):
        class Shaky(Hub):
            def project(self, repo):
                if repo == "ana/bad":
                    raise RuntimeError("no answer")
                return super().project(repo)
        got = ask(Shaky(GOOD), empty(), issue(1, "Add: ana/bad"), issue(2, "Add: ana/Notes", Mine="yes"))
        self.assertEqual(got, [(2, "botAdded", "done", "completed")])


class Reporting(unittest.TestCase):
    def test_three_people(self):
        saved, hub = empty(), Hub(GOOD, young=["new1", "new2"])
        one = issue(1, "Report: ana/Notes", "dan", Reason="danger")
        self.assertEqual(ask(hub, saved, one), [(1, "botReport", "noted", "")])
        one["labels"] = [{"name": "noted"}]
        self.assertEqual(ask(hub, saved, one), [])                                  # not answered twice
        again = [issue(n, "Report: ana/notes", "dan", ["noted"], Reason="broken") for n in (2, 3, 4)]
        fresh = [issue(n, "Report: ana/Notes", f"new{n - 4}", ["noted"], Reason="danger") for n in (5, 6)]
        self.assertEqual(ask(hub, saved, one, *again, *fresh), [])                  # same person, new accounts
        self.assertEqual(saved["hidden"], {})
        got = ask(hub, saved, one, issue(7, "Report: ana/Notes", "eva", Reason="danger"), issue(8, "Report: Ana/Notes", "ion", Reason="content"))
        self.assertEqual({k for _, k, _, _ in got}, {"botRemoved"})
        self.assertEqual(saved["hidden"]["ana/notes"]["why"], "reports")

    def test_author_only(self):
        saved = empty()
        self.assertEqual(ask(Hub(GOOD), saved, issue(1, "Report: ana/Notes", "dan", Reason="mine")), [(1, "botNotYours", "done", "not_planned")])
        self.assertEqual(saved["hidden"], {})
        saved["added"]["ana/notes"] = {"repo": "ana/Notes", "on": "2026-12-01", "person": 1}
        self.assertEqual(ask(Hub(GOOD), saved, issue(2, "Report: ana/Notes", "Ana", Reason="mine")), [(2, "botRemoved", "done", "completed")])
        self.assertEqual((saved["hidden"]["ana/notes"]["why"], saved["added"]), ("author", {}))

    def test_site_owner_decides(self):
        saved = empty()
        self.assertEqual(ask(Hub(GOOD), saved, issue(1, "Report: ana/Notes", "dan", ["noted", "keep"], Reason="danger"))[0][1], "botKept")
        people = [issue(n, "Report: ana/Notes", name, Reason="danger") for n, name in enumerate(("dan", "eva", "ion"), 2)]
        self.assertEqual({k for _, k, _, _ in ask(Hub(GOOD), saved, *people)}, {"botKept"})
        self.assertEqual(saved["hidden"], {})
        saved = empty()
        self.assertEqual(ask(Hub(GOOD), saved, issue(1, "Report: ana/Notes", "dan", ["hide"], Reason="broken"))[0][1], "botRemoved")
        self.assertIn("ana/notes", saved["hidden"])

    def test_deleted_project(self):
        self.assertEqual(ask(Hub(), empty(), issue(1, "Report: ana/Notes", "dan", Reason="broken"))[0][1], "botRemoved")


class Replies(unittest.TestCase):
    def test_every_reply_exists_in_every_language(self):
        keys = {*answer.EXPLAINED.values(), "noAge", "addNotFound",
                *re.findall(r'"(bot\w+)"', Path(answer.__file__).read_text(encoding="utf-8"))}
        self.assertEqual(len([k for k in keys if k.startswith("bot")]), 8)
        for path in (build.ROOT / "site" / "i18n").glob("*.js"):
            for key in keys:
                text = answer.say(path.stem, key, n=30, date="2027-01-19", title="Notes")
                self.assertNotRegex(text, r"[{}]")
        self.assertEqual(answer.say("xx", "botKept"), answer.say("en", "botKept"))

    def test_address(self):
        self.assertEqual(answer.site_address("Ana/raft"), "https://ana.github.io/raft/")
        self.assertEqual(answer.site_address("Ana/ana.github.io"), "https://ana.github.io/")

    def test_page_and_robot_use_the_same_words(self):
        page = (build.ROOT / "site" / "app.js").read_text(encoding="utf-8")
        for word in ('issueLink("Add: "', 'issueLink("Report: "', "Mine: mine", "Shelf: shelf.value", "Reason: reason", "Language: lang"):
            self.assertIn(word, page)
        reasons = re.search(r"const reasons = \{(.*?)\}", page)[1]
        self.assertEqual(set(re.findall(r"(\w+):", reasons)), answer.REASONS)
        shelves = re.search(r"const CATEGORIES = \[(.*?)\]", page, re.S)[1]
        self.assertEqual(set(re.findall(r'"(\w+)"', shelves)), answer.SHELVES)


class Safety(unittest.TestCase):
    """A bad day at GitHub must not empty the site."""

    def run_update(self, before, after):
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(build, "OUT_DIR", Path(folder)), \
                mock.patch.object(update, "write_list") as listed, mock.patch.object(sys, "argv", ["update.py"]), \
                mock.patch.object(update.fetch, "main"), mock.patch.object(update.visitors, "main"), mock.patch.object(update.scan, "main"), mock.patch("builtins.print"):
            def write(n):
                for name in ("projects", "tools"):
                    (Path(folder) / f"{name}.json").write_text(json.dumps({"projects": [0] * n}))
            if before is not None:
                write(before)
            with mock.patch.object(build, "main", lambda: write(after)):
                update.main()
            return listed.called

    def test_healthy(self):
        self.assertTrue(self.run_update(None, 100))
        self.assertTrue(self.run_update(100, 95))

    def test_too_many_missing(self):
        with self.assertRaises(SystemExit):
            self.run_update(100, 40)


if __name__ == "__main__":
    unittest.main()
