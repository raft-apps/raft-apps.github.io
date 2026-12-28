"""Look inside the projects kept by build.py: file names, dependency lists, the
README and the few files that hold language-dependent tools.

Each project is saved in its own file under data/scan, so an interrupted run
continues where it stopped and later runs only look at projects that changed.
Nothing here is published; tools.py turns it into the short list the site uses.

    python scripts/scan.py [how many at most]
"""
import json
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date

import build
import fetch
import tools

WORKERS = 10                  # mostly waiting for the network; Pace keeps the total within limits
RESCAN_AFTER_DAYS = 14        # active projects change daily, their tools do not
FILES_PER_REQUEST = 60
README_SIZE, MANIFEST_SIZE, CODE_SIZE = 40_000, 15_000, 8_000


def load(repo):
    path = build.scan_file(repo)
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def is_due(project, today):
    old = load(project["repo"])
    if not old:
        return True
    age = (today - date.fromisoformat(old["scanned"])).days
    return age >= RESCAN_AFTER_DAYS and old["pushed"] != project["pushed"]


def list_files(repo, pace):
    body = fetch.gh([f"repos/{repo}/git/trees/HEAD?recursive=1", "--jq",
                     '{paths: [.tree[] | select(.type=="blob") | .path]}'], pace)
    return body.get("paths", [])


def choose(paths):
    """Which files are worth reading."""
    depth = lambda p: (p.count("/"), len(p))
    readme = sorted((p for p in paths if tools.rx(r"^(\.github/|docs/)?readme(\.md|\.rst|\.txt)?$").search(p)), key=depth)[:1]
    english = [p for p in paths if tools.rx(r"^(docs/)?readme[._-]en(glish|-us)?\.md$").search(p)][:1]
    manifests = sorted((p for p in paths if tools.MANIFEST.search(p) and not tools.rx(
        r"(^|/)(node_modules|vendor|third_?party|examples?|samples?|tests?|fixtures|templates?)/").search(p)), key=depth)[:9]
    own = tools.own_code(paths)
    code = [p for tool in ("ocr", "stt", "tts") for p in tools.places(tool, own, 2)]
    return {"readme": readme + english, "manifests": manifests, "code": list(dict.fromkeys(code))}


def read_files(wanted, pace):
    """{(repo, path): text} for a list of (repo, path)."""
    by_repo = {}
    for repo, path in wanted:
        by_repo.setdefault(repo, []).append(path)
    parts, where = [], {}
    for i, (repo, paths) in enumerate(by_repo.items()):
        owner, name = repo.split("/", 1)
        inside = []
        for k, path in enumerate(paths):
            where[(f"r{i}", f"f{k}")] = (repo, path)
            inside.append(f"f{k}: object(expression:{json.dumps('HEAD:' + path)}){{ ...T }}")
        parts.append(f"r{i}: repository(owner:{json.dumps(owner)}, name:{json.dumps(name)}){{ {' '.join(inside)} }}")
    query = "fragment T on Blob { text byteSize }\nquery{" + "\n".join(parts) + "}"
    data = fetch.gh(["graphql", "-f", "query=" + query], pace).get("data") or {}
    return {key: ((data.get(r) or {}).get(f) or {}).get("text") or "" for (r, f), key in where.items()}


def main(limit=None):
    started = time.time()
    raw = json.loads(build.RAW.read_text(encoding="utf-8"))
    today = date.fromisoformat(raw["fetched"])
    build.SCANS.mkdir(parents=True, exist_ok=True)
    projects = build.with_requests(raw["projects"], build.load_requests())
    keep = [p for p in projects if not build.why_rejected(p, today)]
    due = sorted((p for p in keep if is_due(p, today)), key=lambda p: -p["stars"])[:limit]
    print(f"{len(keep)} projects, {len(due)} to look at", flush=True)

    tree_pace, text_pace, lock = fetch.Pace(420), fetch.Pace(60), threading.Lock()
    reading = threading.Semaphore(3)     # GitHub counts the time its servers spend on these
    done = failed = 0

    def one_group(group):
        nonlocal done, failed
        plans = {}
        for p in group:
            try:
                paths = list_files(p["repo"], tree_pace)
                plans[p["repo"]] = (p, paths, choose(paths))
            except Exception as exc:
                with lock:
                    failed += 1
                print(f"! {p['repo']}: {exc}", flush=True)
        wanted = [(repo, path) for repo, (_, _, plan) in plans.items() for paths in plan.values() for path in paths]
        texts = {}
        for i in range(0, len(wanted), FILES_PER_REQUEST):
            try:
                with reading:
                    texts.update(read_files(wanted[i:i + FILES_PER_REQUEST], text_pace))
            except Exception as exc:
                print(f"! texts: {exc}", flush=True)
                return                       # tried again on the next run
        for repo, (p, paths, plan) in plans.items():
            get = lambda kind, size: {x: texts.get((repo, x), "")[:size] for x in plan[kind]}
            fetch.save(build.scan_file(repo), {
                "scanned": str(today), "pushed": p["pushed"],
                "readme": "\n".join(get("readme", README_SIZE).values()),
                "manifests": get("manifests", MANIFEST_SIZE), "code": get("code", CODE_SIZE),
                "paths": tools.own_code(paths)[:5000]})
        with lock:
            done += len(plans)
            if done // 200 != (done - len(plans)) // 200:
                print(f"[{time.time() - started:4.0f}s] {done}/{len(due)}", flush=True)

    groups = [due[i:i + 8] for i in range(0, len(due), 8)]
    with ThreadPoolExecutor(WORKERS) as pool:
        list(pool.map(one_group, groups))
    kept = {build.scan_file(p["repo"]).name for p in keep}
    for path in build.SCANS.glob("*.json"):      # projects that left the shelf long ago
        if path.name not in kept and time.time() - path.stat().st_mtime > 60 * 86400:
            path.unlink()
    print(f"done: {done} looked at, {failed} failed, {time.time() - started:.0f}s")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else None)
