"""Checks how stars are counted and comments chosen, and that the page and the robot agree.

    python -m unittest discover -s scripts
"""
import io
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
import build
import visitors

NOON = 1_798_459_200_000


def votes(*stars, start=NOON):
    return {f"person{i}": {"stars": n, "at": start + i} for i, n in enumerate(stars)}


class Counting(unittest.TestCase):
    def test_average(self):
        self.assertEqual(visitors.count_stars({"a:b:ocr": votes(5, 5, 4)}), {"a:b:ocr": [4.7, 3]})
        self.assertEqual(visitors.count_stars(None), {})

    def test_wrong_values_are_ignored(self):
        bad = {"x1": {"stars": 6, "at": NOON}, "x2": {"stars": 4.5, "at": NOON}, "x3": {"stars": True, "at": NOON},
               "x4": {"stars": 5}, "x5": 5, "x6": {"stars": "5", "at": NOON}}
        self.assertEqual(visitors.count_stars({"a:b:ocr": {**bad, **votes(2)}, "<script>": votes(5), "a:b:tts": bad, "a:b:pdf": 3}), {"a:b:ocr": [2.0, 1]})

    def test_a_flood_counts_only_a_little(self):
        flood = {**votes(1, 1, 1), **{f"fake{i}": {"stars": 5, "at": NOON + 1000 + i} for i in range(3000)}}
        self.assertEqual(visitors.count_stars({"a:b:ocr": flood})["a:b:ocr"][1], visitors.MAX_PER_DAY)
        two_days = {**flood, **{f"next{i}": {"stars": 2, "at": NOON + visitors.DAY + i} for i in range(4)}}
        self.assertEqual(visitors.count_stars({"a:b:ocr": two_days})["a:b:ocr"][1], visitors.MAX_PER_DAY + 4)


class Comments(unittest.TestCase):
    def shown(self, *given, reports=None):
        data = {}
        for i, (project, person, text, *more) in enumerate(given):
            data.setdefault(project, {})[person] = {"text": text, "lang": "en", "at": NOON + i, **(more[0] if more else {})}
        return visitors.choose_comments(data, reports)

    def test_good_comments(self):
        for text in ("Works well with Node.js 22 and main.py", "Merge bine, l-am folosit pentru facturi.", "很好用，谢谢！", "とても便利です", "Ставил на Windows 11, всё работает",
                     "There was a memory leak, fixed in 2.1.0", "Great 👍🏽 👨‍👩‍👧", "Funcționează...... încet", "The exploit test tool found 3 problems"):
            [row] = self.shown(("a:b", "p1", text))["a:b"]
            self.assertEqual((row["text"], row["on"]), (text, "2026-12-28"))

    def test_left_out(self):
        for text in ("Buy at https://spam.example", "see www.spam", "cheap-pills.shop now", "write me: ana@mail.example", "call 0722 123 456 78", "you are a bitch",
                     "ești o curvă", "сука", "aaaaaaaaaaaaaaaaa", "!!", "x" * 601, "", None, 5, "?????"):
            self.assertEqual(self.shown(("a:b", "p1", text)), {}, text)
        self.assertEqual(self.shown(("a:b", "p1", "Nice program", {"name": "casino.com"})), {})
        self.assertEqual(self.shown(("<b>", "p1", "Nice program"), ("a:b", "../x", "Nice program")), {})

    def test_invisible_characters(self):
        [row] = self.shown(("a:b", "p1", "Good\u202e\u0000 tool\u200b\n\n\n\n\nreally", {"name": "A\nna"}))["a:b"]
        self.assertEqual((row["text"], row["name"]), ("Good tool\n\nreally", "A na"))
        [row] = self.shown(("a:b", "p1", "Te" + "\u0336\u0337\u0338\u0339" * 20 + "xt here"))["a:b"]
        self.assertLess(len(row["text"]), 14)

    def test_newest_first_and_limits(self):
        many = [("a:b", f"p{i}", f"Comment number {i}") for i in range(30)]
        rows = self.shown(*many)["a:b"]
        self.assertEqual(len(rows), visitors.MAX_PER_DAY)
        self.assertEqual((rows[-1]["text"], rows[0]["text"]), ("Comment number 0", "Comment number 19"))
        one_person = [(f"a:b{i}", "p1", f"Comment number {i}") for i in range(30)]
        self.assertEqual(len(self.shown(*one_person)), visitors.COMMENTS_PER_PERSON)
        months = [("a:b", f"p{i}", f"Comment number {i}", {"at": NOON + i * visitors.DAY}) for i in range(80)]
        self.assertEqual(len(self.shown(*months)["a:b"]), visitors.COMMENTS_SHOWN)

    def test_same_advertising_everywhere(self):
        self.assertEqual(self.shown(*[(f"a:b{i}", f"p{i}", "Try my program" + "!" * i) for i in range(4)]), {})
        self.assertEqual(len(self.shown(("a:b", "p1", "Very good"), ("a:c", "p2", "Very good"))), 2)

    def test_reports(self):
        comment = ("a:b", "p1", "Nice program")
        two = {"a:b": {"p1": {"x": True, "y": True, "p1": True, "z": "yes"}}}
        self.assertIn("a:b", self.shown(comment, reports=two))
        self.assertEqual(self.shown(comment, reports={"a:b": {"p1": {"x": True, "y": True, "z": True}}}), {})
        self.assertIn("a:b", self.shown(comment, reports={"a:b": 5, "a:c": {"p1": 3}}))


class Agreement(unittest.TestCase):
    def test_names(self):
        self.assertEqual(visitors.tool_key("Ana/My.App_2", "ocr"), "ana:my,app_2:ocr")
        self.assertTrue(visitors.TOOL.fullmatch("ana:my,app_2:ocr"))
        page = (build.ROOT / "site" / "app.js").read_text(encoding="utf-8")
        self.assertIn('p.repo.toLowerCase().replace("/", ":").replaceAll(".", ",")', page)
        self.assertIn('projectKey(item.p) + ":" + item.t.id', page)
        link = re.search(r"const LINK = /(.*)/i;", page)[1].replace("\\/", "/")
        self.assertEqual(link, visitors.LINK.pattern)

    def test_every_tool_fits_the_rules(self):
        rules = json.loads((Path(__file__).parent / "firebase-rules.json").read_text(encoding="utf-8"))
        write = rules["rules"]["votes"]["$tool"]["$voter"][".write"]
        allowed = re.compile(re.search(r"matches\(/(.*?)/\)", write)[1])
        self.assertIn("auth.uid === $voter", write)
        path = build.OUT_DIR / "tools.json"
        real = json.loads(path.read_text(encoding="utf-8"))["projects"] if path.exists() else {}
        for repo, found in {**real, "Ana/My.App_2": [{"id": "ocr"}]}.items():
            for tool in found:
                key = visitors.tool_key(repo, tool["id"])
                self.assertRegex(key, allowed)
                self.assertLess(len(key), 180)
        comment = rules["rules"]["comments"]["$project"]["$voter"][".write"]
        self.assertEqual(re.search(r"matches\(/\^(.*?)\$/\)", comment)[1], visitors.PROJECT.pattern)
        self.assertIn("auth.uid === $voter", comment)

    def test_settings(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(build, "ROOT", Path(folder)):
            self.assertEqual(build.load_settings(), {"database": "", "key": ""})
            for database, works in (("https://raft-1-default-rtdb.europe-west1.firebasedatabase.app/", True), ("https://raft.firebaseio.com", True),
                                    ("https://evil.example/x.firebaseio.com", False), ("http://raft.firebaseio.com", False)):
                (Path(folder) / "settings.json").write_text(json.dumps({"firebase": {"database": database, "key": "A" * 39}}))
                self.assertEqual(bool(build.load_settings()["database"]), works, database)


class Nightly(unittest.TestCase):
    def run_main(self, answer):
        settings = {"database": "https://raft.firebaseio.com", "key": "x"}
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(visitors, "OUT", Path(folder) / "visitors.json"), \
                mock.patch.object(build, "load_settings", lambda: settings), mock.patch("builtins.print"), \
                mock.patch("urllib.request.urlopen", side_effect=answer):
            visitors.OUT.write_text(json.dumps(self.OLD))
            visitors.main()
            return visitors.load()

    OLD = {"stars": {"a:b:ocr": [4.0, 9]}, "comments": {"a:b": [{"id": "p1", "text": "Good", "on": "2026-12-01"}]}}

    def test_new_replaces_old(self):
        def answer(url, timeout):
            data = {"votes": {"a:b:ocr": votes(5)}, "comments": {"a:c": {"p2": {"text": "Very good", "lang": "ro", "at": NOON}}}, "reports": None}
            return io.BytesIO(json.dumps(data[re.search(r"/(\w+)\.json$", url)[1]]).encode())
        got = self.run_main(answer)
        self.assertEqual(got["stars"], {"a:b:ocr": [5.0, 1]})
        self.assertEqual(got["comments"], {"a:c": [{"id": "p2", "text": "Very good", "on": "2026-12-28", "lang": "ro"}]})

    def test_the_old_stay_if_the_database_is_down(self):
        for problem in (OSError("no answer"), lambda *a, **k: io.BytesIO(b"<html>")):
            self.assertEqual(self.run_main(problem), self.OLD)


if __name__ == "__main__":
    unittest.main()
