"""Turn data/raw.json into the small, clean list the site shows.

Keeps only projects that are open source, active and visibly worked on with AI,
then gives each one a readable title, one category and the devices it runs on.
Python standard library only.

    python scripts/build.py
"""
import json
import os
import re
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from pathlib import Path

import tools

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw.json"
OUT_DIR = ROOT / "site" / "data"
SCANS = ROOT / "data" / "scan"      # written by scan.py
REQUESTS = ROOT / "data" / "requests.json"      # written by answer.py

MIN_AGE_DAYS = 30      # very new repositories are where fake projects show up
MAX_IDLE_DAYS = 120
MAX_DESCRIPTION = 170

# Licences grouped by what they ask of someone who reuses the code.
LICENSES = {
    "free": {"MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC", "Unlicense",
             "0BSD", "Zlib", "BSL-1.0", "MIT-0", "WTFPL", "CC0-1.0"},
    "share-files": {"MPL-2.0", "LGPL-2.1", "LGPL-3.0", "EPL-2.0"},
    "share-all": {"GPL-2.0", "GPL-3.0"},
    "share-online": {"AGPL-3.0", "EUPL-1.2"},
}
LICENSE_GROUP = {spdx: group for group, ids in LICENSES.items() for spdx in ids}

AI_TOPICS = {"vibe-coded", "vibecoded", "built-with-claude", "made-with-ai"}

BLOCKED = re.compile(
    r"\b(nsfw|porn\w*|hentai|onlyfans|nudif\w*|undress|aimbot|wallhack|cheats?|cracked|"
    r"crack(er|ing)|keygen|activator|stealer|keylogger|ddos|botnet|malware|phishing|"
    r"ransomware|exploits?|carding|casino|betting|gambling|airdrop|memecoins?|"
    r"(trading|sniper|arbitrage|mev)[ -]?bots?|polymarket|jailbreak\w*|leak(ed|s)?|"
    r"iptv|piracy|pirated?|free[ -]api[ -]keys?|account[ -]generator|deepfakes?|deepface\w*|face-?[ ]?swap\w*|swap(ping)? faces|"
    r"fake (location|check-?ins?|attendance)|伪造\w*|premium[ -]unlock\w*|unlock(er|s)?[ -]premium|spoofer|reverse[ -]proxy[ -]api)\b", re.I)

# Useful pages, but not programs anyone can run.
NOT_A_PROGRAM = re.compile(
    r"^awesome\b|\bawesome[ -]lists?\b|\bcurated (list|collection)\b|\bcheat ?sheets?\b|\bhandbook\b|"
    r"\btutorials?\b|\broadmap\b|\binterview questions\b|\blist of\b|\bbookmarks for\b", re.I)

# Building blocks go to their own shelves, whatever their subject is: a recipe
# "skill for agents" would only confuse someone looking for a recipe app.
FOR_AI = re.compile(
    r"\bmcp\b|\b(agent|claude|codex|cursor)[ -](code[ -])?(skills?|plugins?)\b|\bskills? (for|that|to)\b|"
    r"\ba (meta-)?skill\b|\bskill$", re.I)
FOR_DEVELOPERS = re.compile(
    r"\bsdk\b|\bbindings\b|\bboilerplate\b|\bstarter (kit|template)\b|\bgame engine\b|\bcli\b|"
    r"\bcommand[ -]line\b|\bcomponent library\b|\bcomponents? for\b|\bheadless\b|"
    r"\bfor (react|vue|next\.?js|node|flutter|developers|godot|unity)\b|\bnpm package\b|"
    r"\b(c\+\+|c\+\+17|rust|python|go|golang|typescript|javascript|swift|kotlin|zig)[ -](library|engine|framework|crate|package)\b", re.I)
NOISE_TOPICS = {"machine-learning", "deep-learning", "reinforcement-learning", "open-source",
                "opensource", "claude-code", "vibe-coding", "vibe-coded", "vibecoded", "code"}

# Keywords per category. A match in the topics weighs most, then the name,
# then the description. Order decides ties: specific before general.
CATEGORIES = [
    ("games", r"games?|gaming|godot|unity|roguelike|emulators?|minecraft|steam|chess|puzzle|"
              r"arcade|rpg|retro-gaming|modding|playable"),
    ("health", r"health\w*|fitness|workouts?|nutrition|calories?|sleep|meditation|medical|"
               r"recipes?|cooking|meal\w*|food|diet|running|cycling|travel|trips?|weather|"
               r"habits?|pregnan\w*|garden\w*|pets?|maps?|navigation|family"),
    ("money", r"finance|financ\w+|budget\w*|expenses?|invoic\w+|accounting|stocks?|invest\w*|"
              r"portfolio-tracker|banking|money|tax(es)?|crm|erp|ecommerce|e-commerce|shop|"
              r"point-of-sale|subscriptions?|trading|crypto|bitcoin|wallet"),
    ("learning", r"educat\w*|learn|learning|language-learning|flashcards?|anki|courses?|students?|"
                 r"teach\w*|school|quiz\w*|ebooks?|epub|books?|reader|reading|rss|news|manga|"
                 r"comics?|bible|quran|math|science|podcasts?|kindle"),
    ("media", r"photos?|photography|images?|image-\w+|pictures?|videos?|video-\w+|music|audio\w*|"
              r"song|lyrics|subtitles?|movies?|film|gallery|wallpapers?|camera|screen-?record\w*|"
              r"screenshots?|design|drawing|svg|3d|3d-print\w*|cad|animation|gif|ffmpeg|spotify|"
              r"youtube|streaming|jellyfin|plex|media-\w+|media|blender|fonts?|icons?"),
    ("office", r"productivity|notes?|note-taking|notebook|todos?|to-do|tasks?|calendar|pdf|"
               r"documents?|office|excel|spreadsheets?|word|docx|slides?|presentations?|email|"
               r"mail|markdown|kanban|time-tracking|pomodoro|bookmarks?|clipboard|ocr|"
               r"translat\w+|transcri\w+|dictation|speech-to-text|meetings?|resume|cv|whiteboard|"
               r"planner|reminders?|forms?|writing"),
    ("home", r"home-assistant|homeassistant|hacs|smart-?home|homelab|self-?hosted|selfhosting|"
             r"selfhost|home-automation|iot|nas|homeserver|docker-compose|esp32|esphome|zigbee|"
             r"matter|raspberry-pi|proxmox|unraid|home-?server|sensors?"),
    ("system", r"launchers?|file-?managers?|cleaner|battery|widgets?|taskbar|menu-?bar|menubar|"
               r"system-monitor|utility|utilities|windows-11|customization|tweaks?|backups?|"
               r"password\w*|privacy|vpn|proxy|firewall|adblock\w*|ad-blocker|network\w*|"
               r"bluetooth|usb|disk|storage|uninstall\w*|keyboard|shortcuts?|hotkeys?|mouse|"
               r"notifications?|root|adb|shizuku|magisk|monitoring|remote-desktop|file-sharing|"
               r"files?|file-transfer|encryption|authenticator|2fa|notch"),
    ("ai", r"claude\w*|claude-\w+|agents?|ai-agents?|agentic\w*|llms?|local-llm|mcp|mcp-\w+|"
           r"chatgpt|openai|gemini|codex|copilot|ollama|rag|prompts?|skills?|agent-skills|"
           r"chatbots?|ai-assistant|generative-ai|vibe-?coding|cursor|anthropic|gpt|"
           r"ai-coding|openclaw|opencode|deepseek"),
    ("dev", r"developer-tools?|devtools|cli|terminal|databases?|sql|postgres\w*|sqlite|api|sdk|"
            r"library|framework|git|github|docker|kubernetes|devops|testing|debug\w*|compilers?|"
            r"code|coding|programming|react|typescript|rust|golang|python|vscode|ide|editor|"
            r"components?|boilerplate|starter|template|website-builder|cms|deploy\w*|linter|tui"),
]
CATEGORIES = [(name, re.compile(rf"(?<![a-z0-9])(?:{rx})(?![a-z0-9])", re.I))
              for name, rx in CATEGORIES]
# "Built with an AI agent" is true of nearly everything here, so on its own it
# must not pull a photo app into the AI category.
GENERAL = {"ai": 0.6, "dev": 0.5, "home": 0.8}

INSTALLERS = [
    ("android", re.compile(r"\.apk$", re.I)),
    ("windows", re.compile(r"\.(exe|msi|msix)$|win(dows)?[-_.]?(x?64|x86|arm64|portable)?.*\.zip$", re.I)),
    ("mac", re.compile(r"\.(dmg|pkg)$", re.I)),
    ("linux", re.compile(r"\.(appimage|deb|rpm|flatpak)$", re.I)),
]
PLATFORM_TOPICS = {
    "android": {"android", "android-app", "jetpack-compose", "wear-os", "android-tv", "wearos"},
    "ios": {"ios", "ios-app", "iphone", "ipad", "ipados"},
    "windows": {"windows", "windows-11", "windows-10", "windows-app", "win32", "wpf", "winui3"},
    "mac": {"macos", "macos-app", "mac", "osx", "menubar", "menubar-app"},
    "linux": {"linux", "linux-app", "gnome", "kde", "wayland", "hyprland"},
    "web": {"chrome-extension", "browser-extension", "firefox-addon", "firefox-extension",
            "pwa", "webapp", "web-app", "website", "userscript"},
}
PLATFORM_ORDER = ["android", "ios", "windows", "mac", "linux", "web"]

ACRONYMS = {w.lower(): w for w in (
    "AI PDF MCP CLI TV UI API iOS macOS GPT LLM OCR RSS SQL USB VPN HTML CSS JS CAD 3D 2D "
    "GUI SDK RPG NAS HA PC DB CRM ERP QR TTS STT GIF SVG CSV JSON YAML SSH DNS IDE VS "
    "PWA NFC GPS CV EPUB YouTube GitHub ChatGPT WhatsApp TUI AR VR ADB KDE").split()}
EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u200D\u20E3"
                   "\U000E0020-\U000E007F\u2190-\u21FF\u2300-\u23FF]")


def title_of(repo):
    name = repo.split("/", 1)[1]
    words = [w for w in re.split(r"[-_.\s]+", name) if w]
    if not words:
        return name
    styled = any(c.isupper() for c in name)   # the author chose the capitals: keep them
    return " ".join(ACRONYMS.get(w.lower(), w if styled else w[:1].upper() + w[1:])
                    for w in words)


def clean_description(text):
    text = EMOJI.sub(" ", text)
    text = re.sub(r":[a-z0-9_+-]+:", " ", text)            # :rocket:
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)   # [text](link)
    text = re.sub(r"https?://\S+", " ", text)
    text = re.sub(r"[`*]+", "", text)
    text = re.sub(r"\s+([,.;:!?])", r"\1", re.sub(r"\s+", " ", text)).strip(" -–—|·•:,")
    text = re.sub(r"^[^\w(\"'“$#.]+", "", text)
    if not written_in(text):   # English with a translation glued to it: keep the English
        text = re.sub(r"[\u2e80-\u9fff\uac00-\ud7af\uff00-\uffef][^A-Za-z]*", " ", text).strip(" -–—|·•:,/")
    if len(text) > MAX_DESCRIPTION:
        cut = text[:MAX_DESCRIPTION]
        stop = max(cut.rfind(". "), cut.rfind("! "))
        text = cut[:stop + 1] if stop > 60 else cut.rsplit(" ", 1)[0].rstrip(" ,;:-–—") + "…"
    return text[:1].upper() + text[1:]


def written_in(text):
    """Language code when the text is not in a Latin script, else ''."""
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return ""
    def share(lo, hi):
        return sum(lo <= c <= hi for c in letters) / len(letters)
    if share("\u3040", "\u30ff") > 0.1:
        return "ja"
    if share("\u4e00", "\u9fff") > 0.15:
        return "zh"
    if share("\uac00", "\ud7af") > 0.15:
        return "ko"
    if share("\u0400", "\u04ff") > 0.3:
        return "ru"
    return "other" if share("\u0000", "\u024f") < 0.7 else ""


def category_of(p):
    if FOR_AI.search(text := p["repo"].split("/", 1)[1].replace("-", " ") + " - " + p["description"]):
        return "ai"
    if FOR_DEVELOPERS.search(text):
        return "dev"
    topics = [t.lower() for t in p["topics"]]
    name = re.sub(r"[-_.]", " ", p["repo"].split("/", 1)[1])
    scores = {}
    for category, rx in CATEGORIES:
        # "music" counts fully, "music-server" counts half
        score = min(9, sum(3 if rx.fullmatch(t) else 1.5 for t in topics
                           if rx.search(t) and (category == "ai" or t not in NOISE_TOPICS)))
        score += 3 * bool(rx.search(name))
        score += 2 * min(3, len({m.group(0).lower() for m in rx.finditer(p["description"])}))
        scores[category] = score * GENERAL.get(category, 1)
    best = max(scores, key=scores.get)
    if scores[best] > 0:
        return best
    # Nothing recognised: an installable app is a tool, the rest is mostly code.
    return "system" if platforms_of(p)[1] else "dev"


def platforms_of(p):
    """(devices it runs on, devices with a ready-made installer)."""
    ready = {name for name, rx in INSTALLERS if any(rx.search(a) for a in p["assets"])}
    topics = {t.lower() for t in p["topics"]}
    named = {name for name, words in PLATFORM_TOPICS.items() if topics & words}
    return ([x for x in PLATFORM_ORDER if x in ready | named],
            [x for x in PLATFORM_ORDER if x in ready])


def safe_link(url):
    url = url.strip()
    return url if re.fullmatch(r"https://[^\s\"'<>\\]+", url) else ""


def fails_basic_rules(p, today):
    """Reason to leave a project out, judged only from the search result."""
    if p["archived"] or p["fork"] or p["template"]:
        return "archived, fork or template"
    if p["license"] not in LICENSE_GROUP:
        return "no clear open-source licence"
    if p["created"] > str(today - timedelta(days=MIN_AGE_DAYS)):
        return "too new"
    if p["pushed"] < str(today - timedelta(days=MAX_IDLE_DAYS)):
        return "inactive"
    if BLOCKED.search(" ".join([p["repo"], p["description"], *p["topics"]]).replace("_", " ")):
        return "blocked subject"
    if NOT_A_PROGRAM.search(title_of(p["repo"])) or NOT_A_PROGRAM.search(p["description"]):
        return "a list, not a program"
    if len(clean_description(p["description"])) < 20:
        return "no usable description"
    return ""


def why_rejected(p, today):
    if p.get("hidden"):
        return "hidden on request"
    reason = fails_basic_rules(p, today)
    if not reason and not (p.get("by_author") or p["ai_commits"] or p["ai_files"] or AI_TOPICS & set(p["topics"])):
        reason = "no sign of AI work"
    return reason


def load_requests():
    """What people asked for from the site: {"added", "hidden", "kept"}, by lower-case name."""
    saved = json.loads(REQUESTS.read_text(encoding="utf-8")) if REQUESTS.exists() else {}
    return {kind: saved.get(kind, {}) for kind in ("added", "hidden", "kept")}


def load_settings():
    """Where stars and comments are kept: {"database", "key"}, both empty until it exists.
    The key only names the database, it is meant to be public."""
    path = ROOT / "settings.json"
    saved = json.loads(path.read_text(encoding="utf-8")).get("firebase", {}) if path.exists() else {}
    database, key = saved.get("database", "").rstrip("/"), saved.get("key", "")
    if not re.fullmatch(r"https://[a-z0-9.-]+\.(firebaseio\.com|firebasedatabase\.app)", database) or not re.fullmatch(r"[\w-]{20,60}", key):
        return {"database": "", "key": ""}
    return {"database": database, "key": key}


def with_requests(projects, saved):
    """The same projects, marked with what was asked about them."""
    marked = []
    for p in projects:
        key, extra = p["repo"].lower(), {}
        if key in saved["hidden"]:
            extra["hidden"] = True
        if key in saved["added"]:
            asked = saved["added"][key]
            # The author's word that AI helped is enough; a visitor's is not.
            extra.update(added=asked["on"], by_author=asked.get("author", False), shelf=asked.get("category", ""))
        marked.append({**p, **extra})
    return marked


def shape(p):
    platforms, ready = platforms_of(p)
    description = clean_description(p["description"])
    item = {
        "repo": p["repo"],
        "title": title_of(p["repo"]),
        "description": description,
        "category": p.get("shelf") or category_of(p),
        "platforms": platforms,
        "installers": ready,
        "license": p["license"],
        "reuse": LICENSE_GROUP[p["license"]],
        "stars": p["stars"],
        "created": p["created"],
        "updated": p["pushed"],
        "codeLanguage": p["language"],
        "homepage": safe_link(p["homepage"]),
        "tags": [t for t in p["topics"] if len(t) < 25][:8],
        "aiCommits": p["ai_commits"],
        "aiSetup": bool(p["ai_files"]),
        "added": p.get("added", ""),
    }
    language = written_in(description)
    if language:
        item["writtenIn"] = language
    return {k: v for k, v in item.items() if v not in ("", [], {}, False)}


def build(raw, today):
    kept, rejected, seen = [], Counter(), set()
    for p in sorted(raw["projects"], key=lambda p: -p["stars"]):
        reason = why_rejected(p, today)
        twin = clean_description(p["description"]).lower()
        if not reason and twin in seen:
            reason = "copy of another project"
        if reason:
            rejected[reason] += 1
            continue
        seen.add(twin)
        kept.append(shape(p))
    return kept, rejected


def scan_file(repo):
    return SCANS / (repo.replace("/", "__") + ".json")


def tools_of(raw_project):
    """The reusable tools inside one project, once scan.py has looked at it."""
    path = scan_file(raw_project["repo"])
    if not path.exists():
        return []
    scan = json.loads(path.read_text(encoding="utf-8"))
    prose = re.sub(r"```.*?```|<[^>]+>|https?://\S+", " ", scan["readme"], flags=re.S)
    language = written_in(clean_description(raw_project["description"])) or written_in(prose[:4000])
    return tools.find_tools(raw_project, scan, language)


def write(name, variable, data):
    """Save as .json for programs, and as a script so that the site also opens
    by double-clicking index.html."""
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    (OUT_DIR / f"{name}.json").write_text(text, encoding="utf-8")
    safe = text.replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    (OUT_DIR / f"{name}.js").write_text(f"window.{variable}={safe};\n", encoding="utf-8")


def main():
    if not RAW.exists():
        sys.exit("data/raw.json is missing. Run: python scripts/fetch.py")
    raw = json.loads(RAW.read_text(encoding="utf-8"))
    raw["projects"] = with_requests(raw["projects"], load_requests())
    projects, rejected = build(raw, date.fromisoformat(raw["fetched"]))

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    write("projects", "SITE_DATA", {
        "updated": raw["fetched"], "count": len(projects),
        # Where "add" and "report" are sent. GitHub fills this in by itself.
        "home": os.environ.get("GITHUB_REPOSITORY", ""),
        "firebase": load_settings(),
        "rules": {"minAgeDays": MIN_AGE_DAYS, "maxIdleDays": MAX_IDLE_DAYS, "licences": sorted(LICENSE_GROUP)},
        "projects": projects})

    source = {p["repo"]: p for p in raw["projects"]}
    with ProcessPoolExecutor(max(1, (os.cpu_count() or 1) - 2)) as pool:   # leaves the computer usable
        results = pool.map(tools_of, [source[p["repo"]] for p in projects], chunksize=20)
        inside = {p["repo"]: found for p, found in zip(projects, results) if found}
    import visitors                      # here, because visitors.py itself uses this file
    said = visitors.load()
    for repo, found in inside.items():
        for tool in found:
            given = said["stars"].get(visitors.tool_key(repo, tool["id"]))
            if given:
                tool["stars"] = given
    themes = {}
    for name, tool in tools.TOOLS.items():
        themes.setdefault(tool["theme"], []).append(name)
    write("tools", "SITE_TOOLS", {"updated": raw["fetched"], "themes": themes, "usedFor": tools.USED_FOR, "projects": inside})
    names = {visitors.project_key(p["repo"]): p["repo"] for p in projects}
    write("comments", "SITE_COMMENTS", {names[key]: rows for key, rows in said["comments"].items() if key in names})

    print(f"kept {len(projects)} of {len(raw['projects'])}")
    print("left out:", dict(rejected.most_common()))
    print("categories:", dict(Counter(p["category"] for p in projects).most_common()))
    print("platforms:", dict(Counter(x for p in projects for x in p.get("platforms", []))))
    print("tools:", dict(Counter(t["id"] for found in inside.values() for t in found).most_common()))
    print("ready to install:", sum("installers" in p for p in projects))


if __name__ == "__main__":
    main()
