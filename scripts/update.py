"""Everything the daily update does, in order: collect, look inside, build.

The site is replaced only if the result looks healthy. If GitHub answers badly
one day, this stops with an error and yesterday's site stays online.

    python scripts/update.py               full update
    python scripts/update.py --only-build  after a change to the pages or rules
"""
import csv
import json
import sys

import build
import fetch
import scan
import visitors

SCANS_PER_RUN = 700     # inside GitHub, 1000 requests an hour are free
HEALTHY = 0.7           # of yesterday's number of projects


def published():
    """(projects, projects with tools) in the last finished site."""
    sizes = []
    for name in ("projects", "tools"):
        path = build.OUT_DIR / f"{name}.json"
        sizes.append(len(json.loads(path.read_text(encoding="utf-8"))["projects"]) if path.exists() else 0)
    return sizes


def write_list():
    """A small list kept in the repository: its history shows what came and went."""
    projects = json.loads((build.OUT_DIR / "projects.json").read_text(encoding="utf-8"))["projects"]
    with open(build.ROOT / "data" / "list.csv", "w", newline="", encoding="utf-8") as file:
        out = csv.writer(file, lineterminator="\n")
        out.writerow(["project", "category", "licence"])
        out.writerows(sorted([p["repo"], p["category"], p["license"]] for p in projects))


def main():
    before = published()
    if "--only-build" not in sys.argv or not build.RAW.exists():
        fetch.main()
        scan.main(SCANS_PER_RUN)
    visitors.main()
    build.main()
    after = published()
    print(f"projects {before[0]} -> {after[0]}, with tools {before[1]} -> {after[1]}")
    if any(now < HEALTHY * old for old, now in zip(before, after)):
        sys.exit("Too many projects are missing, so this result is not published.")
    write_list()


if __name__ == "__main__":
    main()
