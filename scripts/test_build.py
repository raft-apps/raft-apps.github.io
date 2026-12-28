"""Checks for the rules that decide what appears on the site.

    python -m unittest discover -s scripts
"""
import re
import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build
import fetch
import tools

TODAY = date(2026, 12, 28)
I18N = build.ROOT / "site" / "i18n"


def project(**changes):
    base = {"repo": "ana/photo-notes", "description": "Keep notes next to your photos on the phone",
            "homepage": "", "stars": 90, "created": "2026-03-01", "pushed": "2026-12-20",
            "archived": False, "fork": False, "template": False, "license": "MIT",
            "language": "Kotlin", "topics": ["android"], "ai_commits": {"Claude": 3},
            "ai_files": [], "assets": []}
    return {**base, **changes}


class Rules(unittest.TestCase):
    def reason(self, **changes):
        return build.why_rejected(project(**changes), TODAY)

    def test_good_project_is_kept(self):
        self.assertEqual(self.reason(), "")

    def test_left_out(self):
        for changes, why in [
            ({"license": ""}, "licence"), ({"license": "NOASSERTION"}, "licence"),
            ({"archived": True}, "archived"), ({"created": "2026-12-20"}, "too new"),
            ({"pushed": "2026-06-01"}, "inactive"), ({"ai_commits": {}}, "no sign of AI"),
            ({"description": "App"}, "description"),
            ({"description": "Polymarket trading bot that prints money daily"}, "blocked"),
            ({"topics": ["android", "nsfw"]}, "blocked"),
            ({"description": "Easy video face swapping on your PC"}, "blocked"),
            ({"description": "伪造学习通的签到活动，支持人脸识别 for students"}, "blocked"),
            ({"repo": "a/awesome-notes", "description": "Great note apps in one place"}, "a list"),
        ]:
            with self.subTest(changes):
                self.assertIn(why, self.reason(**changes))

    def test_ai_signs(self):
        self.assertEqual(self.reason(ai_commits={}, ai_files=["CLAUDE.md"]), "")
        self.assertEqual(self.reason(ai_commits={}, topics=["vibe-coded"]), "")

    def test_copies_are_listed_once(self):
        raw = {"projects": [project(), project(repo="copycat/photo-notes", stars=30)]}
        kept, rejected = build.build(raw, TODAY)
        self.assertEqual([p["repo"] for p in kept], ["ana/photo-notes"])
        self.assertEqual(rejected["copy of another project"], 1)


class Signatures(unittest.TestCase):
    def test_tools(self):
        self.assertEqual(fetch.ai_tools([
            "Fix\n\nCo-Authored-By: Claude Opus 4.5 <noreply@anthropic.com>",
            "Add\n\nCo-authored-by: Cursor <cursoragent@cursor.com>",
            "Feature\n\nGenerated with [Claude Code](https://claude.com/claude-code)",
        ]), {"Claude": 2, "Cursor": 1})

    def test_people_are_not_tools(self):
        self.assertEqual(fetch.ai_tools([
            "Fix\n\nCo-authored-by: Claude Dupont <claude.dupont@example.org>",
            "Make the cursor blink", "Mention copilot in the docs"]), {})


class Text(unittest.TestCase):
    def test_titles(self):
        for repo, title in [("a/pdf-tools", "PDF Tools"), ("a/PhoneBox", "PhoneBox"),
                            ("a/my_ai_app", "My AI App"), ("a/ha-ios-widget", "HA iOS Widget")]:
            self.assertEqual(build.title_of(repo), title)

    def test_description(self):
        self.assertEqual(build.clean_description("🚀 **fast** notes :tada: see https://x.io"),
                         "Fast notes see")
        self.assertLessEqual(len(build.clean_description("word " * 100)), build.MAX_DESCRIPTION + 1)

    def test_glued_translation_is_dropped(self):
        self.assertEqual(build.clean_description("AI Werewolf game. You take one seat. AI 狼人杀。"),
                         "AI Werewolf game. You take one seat. AI")

    def test_script(self):
        self.assertEqual(build.written_in("A simple notes app"), "")
        self.assertEqual(build.written_in("一个简单的笔记应用"), "zh")
        self.assertEqual(build.written_in("シンプルなメモアプリ"), "ja")

    def test_links(self):
        self.assertEqual(build.safe_link("https://ok.example/a"), "https://ok.example/a")
        for bad in ("javascript:alert(1)", "http://plain.example", "https://x\" onclick=1"):
            self.assertEqual(build.safe_link(bad), "")


class Sorting(unittest.TestCase):
    def test_category(self):
        for changes, category in [
            ({"repo": "a/pdf-merge", "description": "Merge PDF documents", "topics": ["pdf"]}, "office"),
            ({"repo": "a/tune", "description": "A music player", "topics": ["music-player", "music"]}, "media"),
            ({"repo": "a/ha-lights", "description": "Lights", "topics": ["home-assistant", "hacs"]}, "home"),
            ({"repo": "a/budget", "description": "Track expenses built with Claude", "topics": ["claude-code"]}, "money"),
            ({"repo": "a/recipe-skill", "description": "Agent skill that plans recipes", "topics": ["recipes"]}, "ai"),
            ({"repo": "a/calendarcn", "description": "A calendar for React", "topics": ["calendar"]}, "dev"),
            ({"repo": "a/keyring", "description": "Local-first vault", "topics": ["cli", "password-manager", "password-store"]}, "system"),
            ({"repo": "a/agent-skills", "description": "Skills for AI agents", "topics": ["claude-code", "ai-agents"]}, "ai"),
        ]:
            with self.subTest(changes["repo"]):
                self.assertEqual(build.category_of(project(**changes)), category)

    def test_installers(self):
        shown, ready = build.platforms_of(project(assets=["App-1.2.apk", "App-Setup.exe", "sha256.txt"]))
        self.assertEqual((shown, ready), (["android", "windows"], ["android", "windows"]))
        self.assertEqual(build.platforms_of(project(assets=["source.tar.gz"])), (["android"], []))


def package(*names):
    return {"package.json": '{"dependencies": {%s}}' % ", ".join(f'"{n}": "1"' for n in names)}


class Tools(unittest.TestCase):
    """What the site says a project contains."""

    def find(self, language="", readme="", manifests=None, paths=(), code=None, **changes):
        scan = {"readme": readme, "manifests": manifests or {}, "paths": list(paths), "code": code or {}}
        return {t["id"]: t for t in tools.find_tools(project(**changes), scan, language)}

    def test_reading_text_from_receipts(self):
        found = self.find(description="Scan receipts with OCR and track your expenses", manifests=package("tesseract.js"),
                          paths=["src/ocr/reader.ts", "src/ocr/reader.test.ts", "tests/ocr_test.py", "src/app.ts"])["ocr"]
        self.assertEqual((found["uses"], found["for"][0], found["langs"], found["choose"], found["files"], found["main"]),
                         (["Tesseract"], "invoices", "all", True, ["src/ocr/reader.ts"], True))

    def test_only_real_evidence(self):
        for why, scan in {
            "said not to be needed": {"readme": "No OCR needed. Works without OCR."},
            "named once, no code": {"readme": "We may add OCR later."},
            "YOLO mode of coding agents": {"readme": "Turn on YOLO mode. YOLO mode skips questions.", "paths": ["lib/yolo-mode.ts"]},
            "tests of the site": {"readme": "", "manifests": package("playwright"), "paths": ["playwright.config.ts"]},
            "screenshots of the program": {"readme": "## Screenshots\nMore screenshots", "paths": ["web/screenshots.tsx"]},
            "translated README": {"readme": "Translations: 中文. Help with translations.", "paths": ["src/translate.ts"]},
            "map of a game": {"readme": "New maps! All maps work.", "paths": ["src/maps.rs"]},
        }.items():
            with self.subTest(why):
                self.assertEqual(self.find(**scan), {})

    def test_files_and_words_together(self):
        found = self.find(readme="Object detection for cameras. Object detection finds people.", paths=["src/yolo_detector.py"])["objects"]
        self.assertEqual((found["files"], sorted(found["for"])), (["src/yolo_detector.py"], ["cameras", "people"]))

    def test_yolo_label(self):
        self.assertIn("objects", self.find(topics=["ros", "yolo"]))
        self.assertNotIn("objects", self.find(topics=["yolo", "claude-code"]))

    def test_odd_file_names(self):
        self.assertEqual(tools.own_code(["src/a\nb.py", "src/c.py"]), ["src/c.py"])
        paths = ["src/zz.py", "src/İ/x.py", "lib/OCR/Reader.cs", "src/ocr.py"]
        self.assertEqual(tools.places("ocr", paths), ["src/ocr.py"])

    def test_languages(self):
        kit = 'implementation("com.google.mlkit:text-recognition%s:16.0.1")'
        for why, tool, scan, wanted in [
            ("Tesseract set to Chinese", "ocr", {"language": "zh", "manifests": package("tesseract.js"), "code": {"a": "lang='chi_sim+eng'"}}, ["en", "zh"]),
            ("Tesseract with many", "ocr", {"manifests": package("tesseract.js"), "code": {"a": "['chi_sim','deu','fra']"}}, "all"),
            ("ML Kit for Chinese", "ocr", {"language": "zh", "manifests": {"build.gradle": kit % "-chinese"}}, ["en", "zh"]),
            ("ML Kit for Latin letters", "ocr", {"language": "zh", "manifests": {"build.gradle": kit % ""}}, sorted(tools.LATIN)),
            ("Chinese app, unknown reader", "ocr", {"language": "zh", "description": "离线文字识别 OCR 工具 for everyone"}, ["en", "zh"]),
            ("Chinese app, new PaddleOCR", "ocr", {"language": "zh", "manifests": {"requirements.txt": "rapidocr"}, "code": {"a": "PP-OCRv6"}},
             sorted(tools.LATIN + ["ja", "zh"])),
            ("Chinese app, Whisper", "stt", {"language": "zh", "manifests": {"requirements.txt": "faster-whisper"}}, "all"),
            ("Korean app", "ocr", {"language": "ko", "description": "OCR for scanned documents in Korea"}, ["en", "ko"]),
            ("Nobody says", "ocr", {"description": "OCR for scanned documents at home"}, None),
            ("Vosk knows no Romanian", "stt", {"manifests": {"requirements.txt": "vosk"}}, sorted(x for x in tools.ALL if x != "ro")),
        ]:
            with self.subTest(why):
                self.assertEqual(self.find(**scan)[tool].get("langs"), wanted)

    def test_language_does_not_matter_for_pictures(self):
        found = self.find(language="zh", description="基于 YOLO 的目标检测", manifests={"requirements.txt": "ultralytics"})["objects"]
        self.assertNotIn("langs", found)
        self.assertEqual(found["uses"], ["YOLO"])


class Translations(unittest.TestCase):
    """Every language must have the same texts and the same {gaps} as English."""

    def read(self, path):
        text = path.read_text(encoding="utf-8")
        text = re.sub(r"\n  words: .*?\n};", "\n};", text, flags=re.S)       # each language has its own
        keys = re.findall(r"^\s*\"?([a-z][\w-]*)\"?: ", text, re.M)
        return text, set(keys)

    def test_same_texts(self):
        english, wanted = self.read(I18N / "en.js")
        app = (build.ROOT / "site" / "app.js").read_text(encoding="utf-8")
        offered = set(re.findall(r"\b([a-z]{2}): \"", app.split("LANGUAGES = {")[1].split("}")[0]))
        self.assertEqual(offered, {p.stem for p in I18N.glob("*.js")})
        for path in I18N.glob("*.js"):
            text, keys = self.read(path)
            with self.subTest(path.stem):
                missing = wanted - keys - ({"browser"} if path.stem == "ro" else set())
                self.assertEqual(missing, set())
                self.assertEqual(sorted(re.findall(r"\{\w+\}", text)), sorted(re.findall(r"\{\w+\}", english)))
                self.assertEqual(text.count("share-online"), 2)       # the long and the short explanation
                for name in [*tools.TOOLS, *tools.PURPOSES, *(t["theme"] for t in tools.TOOLS.values())]:
                    self.assertRegex(text, rf"\b{name}\b\"?: \"")
                for c, _ in build.CATEGORIES:
                    self.assertRegex(text, rf"\b{c}: \"")


if __name__ == "__main__":
    unittest.main()
