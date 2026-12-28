"""Collect candidate projects from GitHub into data/raw.json.

Two steps, so GitHub is asked for as little as possible:
  1. light searches by topic (100 projects per request);
  2. details (recent commit signatures, installers) only for projects that
     already pass the basic rules, and only if they changed since last time.

Results are saved as they arrive in data/cache.json: an interrupted run
continues where it stopped.

Uses the GitHub CLI (`gh api`), so no token is stored here. On a developer
machine that is the signed-in account; in GitHub Actions it is the free
built-in token (set GH_TOKEN). Python standard library only.

    python scripts/fetch.py
"""
import json
import re
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlencode

import build

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "raw.json"
CACHE = ROOT / "data" / "cache.json"

MIN_STARS = 25
CREATED_SINCE = "2025-01-01"  # AI coding assistants became common around then
SEARCHES_PER_MINUTE = 26      # GitHub allows 30
DETAILS_PER_REQUEST = 25
DETAIL_WORKERS = 2            # GitHub slows down clients that ask in bulk

# (search topic, pages of 100). Broad on purpose: build.py decides what is
# kept and which category it belongs to.
TOPICS = [
    ("android", 3), ("windows", 3), ("self-hosted", 3), ("macos", 2), ("ios", 1),
    ("vibe-coding", 3), ("vibe-coded", 2), ("vibecoded", 1), ("claude-code", 2),
    ("productivity", 2), ("game", 2), ("home-assistant", 2), ("desktop-app", 1),
    ("tauri", 1), ("electron", 1), ("notes", 1), ("note-taking", 1), ("pdf", 1),
    ("calendar", 1), ("email", 1), ("ocr", 1), ("translation", 1),
    ("image-processing", 1), ("photo", 1), ("video", 1), ("video-editor", 1),
    ("video-downloader", 1), ("screen-recorder", 1), ("music", 1), ("music-player", 1),
    ("audio", 1), ("speech-to-text", 1), ("subtitles", 1), ("3d-printing", 1),
    ("games", 1), ("godot", 1), ("emulator", 1),
    ("finance", 1), ("personal-finance", 1), ("expense-tracker", 1), ("invoice", 1),
    ("homelab", 1), ("smart-home", 1), ("media-server", 1),
    ("education", 1), ("language-learning", 1), ("flashcards", 1), ("ebook", 1), ("rss", 1),
    ("health", 1), ("fitness", 1), ("recipes", 1), ("travel", 1), ("weather", 1),
    ("browser-extension", 1), ("chrome-extension", 1), ("password-manager", 1),
    ("privacy", 1), ("backup", 1), ("file-manager", 1),
    ("developer-tools", 1), ("cli", 1), ("mcp-server", 1), ("ai-agents", 1), ("local-llm", 1),
    # projects likely to contain reusable tools (see tools.py)
    ("object-detection", 1), ("computer-vision", 1), ("yolo", 1), ("text-recognition", 1),
    ("document-processing", 1), ("receipt", 1), ("speech-recognition", 1), ("whisper", 1),
    ("text-to-speech", 1), ("translator", 1), ("background-removal", 1), ("barcode-scanner", 1),
    ("handwriting", 1), ("semantic-search", 1), ("web-scraping", 1), ("upscaler", 1),
]

DETAIL_FIELDS = """
fragment D on Repository {
  claude: object(expression:"HEAD:CLAUDE.md"){ id }
  agents: object(expression:"HEAD:AGENTS.md"){ id }
  latestRelease{ releaseAssets(first:30){ nodes{ name } } }
  defaultBranchRef{ target{ ... on Commit { history(first:15){ nodes{ message } } } } }
}
"""

# A commit counts only when the tool signed it itself, so that a person whose
# first name is Claude is not mistaken for the assistant.
AI_SIGNATURES = [(name, re.compile(rx, re.I)) for name, rx in [
    ("Claude", r"co-authored-by:\s*claude\b[^\n]*(anthropic\.com|code|opus|sonnet|haiku|fable)"
               r"|generated with \[?claude code"),
    ("Cursor", r"co-authored-by:\s*cursor\b|cursoragent@cursor\.com"),
    ("Copilot", r"co-authored-by:[^\n]*\bcopilot\b"),
    ("Codex", r"co-authored-by:[^\n]*(\bcodex\b|openai\.com)"),
    ("Gemini", r"co-authored-by:[^\n]*(\bgemini\b|google-labs-jules)"),
    ("Devin", r"co-authored-by:[^\n]*\bdevin-ai"),
    ("OpenCode", r"co-authored-by:[^\n]*\bopencode\b"),
    ("Aider", r"co-authored-by:\s*aider\b"),
]]


def ai_tools(messages):
    """Return {tool: number of commits it signed}."""
    found = {}
    for message in messages:
        for name, rx in AI_SIGNATURES:
            if rx.search(message):
                found[name] = found.get(name, 0) + 1
    return found


class Pace:
    """Spreads requests out, and holds everyone back when GitHub says so."""

    def __init__(self, per_minute):
        self.gap, self.next, self.lock = 60 / per_minute, 0.0, threading.Lock()

    def wait(self):
        with self.lock:
            now = time.monotonic()
            start = max(now, self.next)
            self.next = start + self.gap
        time.sleep(start - now)

    def hold(self, seconds):
        with self.lock:
            self.next = max(self.next, time.monotonic() + seconds)


def gh(args, pace, attempts=4):
    error = ""
    for _ in range(attempts):
        pace.wait()
        try:
            run = subprocess.run(["gh", "api", *args], capture_output=True, text=True,
                                 encoding="utf-8", timeout=45)
        except subprocess.TimeoutExpired:
            error = "timeout"
            continue
        try:
            body = json.loads(run.stdout)
        except json.JSONDecodeError:
            body = {}
        # GraphQL reports a deleted repository as an error next to good data.
        if run.returncode == 0 or body.get("data"):
            return body
        error = (run.stderr or run.stdout).strip()[:160]
        if "rate limit" in error.lower():
            pace.hold(60)
    raise RuntimeError(error)


def search(job, pace):
    topic, page, since = job
    q = (f"topic:{topic} stars:>={MIN_STARS} pushed:>={since} "
         f"created:>={CREATED_SINCE} archived:false")
    body = gh(["search/repositories?" + urlencode(
        {"q": q, "sort": "stars", "per_page": 100, "page": page})], pace)
    return [{
        "repo": r["full_name"],
        "description": r["description"] or "",
        "homepage": r["homepage"] or "",
        "stars": r["stargazers_count"],
        "created": r["created_at"][:10],
        "pushed": r["pushed_at"][:10],
        "archived": r["archived"],
        "fork": r["fork"],
        "template": r.get("is_template", False),
        "license": (r["license"] or {}).get("spdx_id") or "",
        "language": r["language"] or "",
        "topics": r["topics"],
    } for r in body.get("items", [])]


BASIC_FIELDS = """
fragment B on Repository {
  nameWithOwner description homepageUrl stargazerCount createdAt pushedAt
  isArchived isFork isTemplate isPrivate licenseInfo{ spdxId } primaryLanguage{ name }
  repositoryTopics(first:20){ nodes{ topic{ name } } }
}
"""


def ask_about(repos, fields, fragment, pace):
    parts = []
    for i, repo in enumerate(repos):
        owner, name = repo.split("/", 1)
        parts.append(f"r{i}: repository(owner:{json.dumps(owner)}, name:{json.dumps(name)}){{ ...{fragment} }}")
    body = gh(["graphql", "-f", "query=" + fields + "query{" + "\n".join(parts) + "}"], pace)
    data = body.get("data") or {}
    return [(repo, data[f"r{i}"]) for i, repo in enumerate(repos) if data.get(f"r{i}")]


def basics(repos, pace):
    """{name in lower case: the same facts as from search()}, for projects known by name.
    Projects that were deleted or made private are missing."""
    result = {}
    for repo, r in ask_about(repos, BASIC_FIELDS, "B", pace):
        if r["isPrivate"]:
            continue
        result[repo.lower()] = {
            "repo": r["nameWithOwner"],               # the new name, if it was renamed
            "description": r["description"] or "",
            "homepage": r["homepageUrl"] or "",
            "stars": r["stargazerCount"],
            "created": r["createdAt"][:10],
            "pushed": (r["pushedAt"] or r["createdAt"])[:10],
            "archived": r["isArchived"],
            "fork": r["isFork"],
            "template": r["isTemplate"],
            "license": (r["licenseInfo"] or {}).get("spdxId") or "",
            "language": (r["primaryLanguage"] or {}).get("name") or "",
            "topics": [t["topic"]["name"] for t in r["repositoryTopics"]["nodes"]],
        }
    return result


def details(repos, pace):
    result = {}
    for repo, node in ask_about(repos, DETAIL_FIELDS, "D", pace):
        target = (node.get("defaultBranchRef") or {}).get("target") or {}
        assets = ((node.get("latestRelease") or {}).get("releaseAssets") or {}).get("nodes", [])
        result[repo] = {
            "ai_commits": ai_tools(c["message"] for c in (target.get("history") or {}).get("nodes", [])),
            "ai_files": [f for f, key in (("CLAUDE.md", "claude"), ("AGENTS.md", "agents"))
                         if node.get(key)],
            "assets": [a["name"] for a in assets],
        }
    return result


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix(".part")
    part.write_text(json.dumps(data, ensure_ascii=False, indent=0), encoding="utf-8")
    part.replace(path)


def main():
    started = time.time()
    now = datetime.now(timezone.utc)
    today = now.date()
    since = today - timedelta(days=build.MAX_IDLE_DAYS)

    def note(text):
        print(f"[{time.time() - started:4.0f}s] {text}", flush=True)

    found, failed = {}, []
    jobs = [(topic, page, since) for topic, pages in TOPICS for page in range(1, pages + 1)]
    pace = Pace(SEARCHES_PER_MINUTE)

    def one_search(job):
        try:
            return search(job, pace)
        except Exception as exc:  # one bad topic must not lose the others
            failed.append(job[0])
            note(f"! search {job[0]}: {exc}")
            return []

    with ThreadPoolExecutor(4) as pool:
        for n, rows in enumerate(pool.map(one_search, jobs), 1):
            found.update((row["repo"], row) for row in rows)
            if n % 20 == 0:
                note(f"{n}/{len(jobs)} searches, {len(found)} projects")
    if len(failed) > len(jobs) // 4 or not found:
        sys.exit(f"{len(failed)} of {len(jobs)} searches failed; data/raw.json left as it was.")

    # A project does not leave the shelf just because it slipped down in the
    # search results; those added by people may never have been in them.
    names = {repo.lower() for repo in found}
    known = [x["repo"] for x in build.load_requests()["added"].values()]
    if OUT.exists():
        before = build.with_requests(json.loads(OUT.read_text(encoding="utf-8"))["projects"], build.load_requests())
        known += [p["repo"] for p in before if not build.why_rejected(p, today)]
    known = list({repo.lower(): repo for repo in known if repo.lower() not in names}.values())
    pace = Pace(60)
    with ThreadPoolExecutor(4) as pool:
        for rows in pool.map(lambda some: basics(some, pace), [known[i:i + 25] for i in range(0, len(known), 25)]):
            found.update((row["repo"], row) for row in rows.values() if row["repo"].lower() not in names)
    note(f"{len(known)} more known by name")

    cache = json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {}
    wanted = [p for p in found.values() if not build.fails_basic_rules(p, today)]
    missing = [p["repo"] for p in wanted
               if cache.get(p["repo"], {}).get("pushed") != p["pushed"]]
    note(f"{len(wanted)} pass the basic rules, {len(missing)} need details")

    pace, lock = Pace(60), threading.Lock()
    batches = [missing[i:i + DETAILS_PER_REQUEST]
               for i in range(0, len(missing), DETAILS_PER_REQUEST)]

    def one_batch(batch):
        try:
            rows = details(batch, pace)
        except Exception as exc:
            note(f"! details: {exc}")
            return
        with lock:
            for repo, row in rows.items():
                cache[repo] = {**row, "pushed": found[repo]["pushed"]}
            save(CACHE, cache)

    with ThreadPoolExecutor(DETAIL_WORKERS) as pool:
        for n, _ in enumerate(pool.map(one_batch, batches), 1):
            if n % 20 == 0:
                note(f"{n}/{len(batches)} detail requests")

    rows = []
    for p in wanted:
        extra = cache.get(p["repo"])   # slightly old details are better than none
        if extra:
            rows.append({**p, **{k: extra[k] for k in ("ai_commits", "ai_files", "assets")}})
    if len(rows) < len(wanted) * 0.75:
        sys.exit(f"Details for only {len(rows)} of {len(wanted)}; run again to continue.")
    save(OUT, {"fetched": str(today), "projects": sorted(rows, key=lambda p: p["repo"].lower())})
    save(CACHE, {k: v for k, v in cache.items() if k in found})
    note(f"done: {len(rows)} projects saved")


if __name__ == "__main__":
    main()
