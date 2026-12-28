"""Answers the requests people send from the site: "add my project" and "report".

Both arrive as GitHub issues with a fixed title ("Add: owner/name" or
"Report: owner/name"), opened from the site with everything filled in. This
script looks at every open one, decides by fixed rules, saves the decision in
data/requests.json and only then replies, in the sender's language.

Everything inside an issue is written by strangers: it is only compared with
fixed patterns, never run and never repeated in a reply.

The owner of the site can decide alone, by putting a label on a report:
"hide" takes the project off the shelf, "keep" leaves it there for good.

    python scripts/answer.py        (needs GITHUB_REPOSITORY and GH_TOKEN)
"""
import json
import os
import re
import subprocess
import sys
from datetime import date, datetime, timedelta, timezone

import build
import fetch

REPORTS_NEEDED = 3            # different people
REPORTER_AGE_DAYS = 90        # accounts made yesterday do not count
MAX_PER_MONTH = 10            # projects accepted from one person
REPO = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}/(?!\.{1,2}$)[A-Za-z0-9._-]{1,100}")
REASONS = {"danger", "content", "broken", "mine"}
SHELVES = {name for name, _ in build.CATEGORIES}

# build.fails_basic_rules -> the text on the site that explains what to do
EXPLAINED = {
    "archived, fork or template": "noOriginal", "no clear open-source licence": "noLicence",
    "inactive": "noFresh", "no usable description": "noDescription",
}


def parse(issue):
    """What the issue asks for, or None if it did not come from the site."""
    title = re.fullmatch(r"(Add|Report): (\S+)", (issue.get("title") or "").strip())
    if not title or not REPO.fullmatch(title[2]):
        return None
    lines = dict(re.findall(r"^(Mine|Shelf|Reason|Language): ([a-z]{2,10})\s*$", issue.get("body") or "", re.M))
    return {
        "number": issue["number"], "kind": title[1].lower(), "repo": title[2],
        "login": issue["user"]["login"], "person": issue["user"]["id"],
        "labels": {x["name"] for x in issue.get("labels", [])},
        "mine": lines.get("Mine") == "yes",
        "shelf": lines["Shelf"] if lines.get("Shelf") in SHELVES else "",
        "reason": lines["Reason"] if lines.get("Reason") in REASONS else "",
        "language": lines.get("Language", "en"),
    }


def say(language, key, **values):
    """A text from site/i18n, so that every sentence is translated in one place."""
    for name in (language, "en"):
        path = build.ROOT / "site" / "i18n" / f"{name}.js"
        if re.fullmatch(r"[a-z]{2}", name) and path.exists():
            found = re.search(rf'^  {key}: (".*"),$', path.read_text(encoding="utf-8"), re.M)
            if found:
                return re.sub(r"\{(\w+)\}", lambda m: str(values.get(m[1], "")), json.loads(found[1]))
    raise KeyError(key)


class GitHub:
    """The few questions asked to GitHub; replaced by a stand-in in the tests."""

    def __init__(self, site):
        self.site, self.pace = site, fetch.Pace(60)

    def api(self, *args):
        return fetch.gh(list(args), self.pace)

    def answers(self, path):
        """True if the address exists (GitHub answers without an error)."""
        return subprocess.run(["gh", "api", "--silent", path], capture_output=True).returncode == 0

    def open_issues(self):
        found = []
        for page in range(1, 6):
            rows = self.api(f"repos/{self.site}/issues?state=open&per_page=100&page={page}")
            found += [r for r in rows if "pull_request" not in r]
            if len(rows) < 100:
                break
        return found

    def project(self, repo):
        return fetch.basics([repo], self.pace).get(repo.lower())

    def signs_of_ai(self, repo):
        found = fetch.details([repo], self.pace).get(repo) or {}
        return bool(found.get("ai_commits") or found.get("ai_files"))

    def owns(self, login, repo):
        owner = repo.split("/")[0]
        return owner.lower() == login.lower() or self.answers(f"orgs/{owner}/public_members/{login}")

    def works_on(self, login, repo):
        return self.owns(login, repo) or bool(self.api(f"repos/{repo}/commits?author={login}&per_page=1"))

    def account_age(self, login, today):
        try:
            return (today - date.fromisoformat(self.api(f"users/{login}")["created_at"][:10])).days
        except RuntimeError:
            return 0                            # an account that no longer exists does not count

    def reply(self, number, text, label, close):
        issue = f"repos/{self.site}/issues/{number}"
        self.api("-X", "POST", f"{issue}/comments", "-f", f"body={text}")
        self.api("-X", "POST", f"{issue}/labels", "-f", f"labels[]={label}")
        if close:
            self.api("-X", "PATCH", issue, "-f", "state=closed", "-f", f"state_reason={close}")


def add(ask, saved, hub, today):
    """(key of the text to reply with, its values, accepted?)"""
    row = hub.project(ask["repo"])
    if not row:
        return "addNotFound", {}, False
    key = row["repo"].lower()                    # the current name, if it was renamed
    owns = hub.owns(ask["login"], row["repo"])
    hidden = saved["hidden"].get(key)
    if hidden and not (hidden["why"] == "author" and owns):
        return "botNotAllowed", {}, False

    reason = build.fails_basic_rules(row, today)
    values = {"n": build.MAX_IDLE_DAYS}
    if reason in EXPLAINED:
        return EXPLAINED[reason], values, False
    if reason and reason != "too new":
        return "botNotAllowed", {}, False

    author = ask["mine"] and (owns or hub.works_on(ask["login"], row["repo"]))
    # The same as for projects found automatically: an old project where AI
    # changed a few lines was not made with AI, unless its author says so.
    if not author and (row["created"] < fetch.CREATED_SINCE or not (
            build.AI_TOPICS & set(row["topics"]) or hub.signs_of_ai(row["repo"]))):
        return "botNoAi", {}, False
    month = str(today - timedelta(days=30))
    if sum(x["person"] == ask["person"] and x["on"] > month for x in saved["added"].values()) >= MAX_PER_MONTH:
        return "botTooMany", {}, False

    saved["hidden"].pop(key, None)
    entry = {"repo": row["repo"], "on": str(today), "person": ask["person"]}
    if author:
        entry["author"] = True
    if author and ask["shelf"]:
        entry["category"] = ask["shelf"]
    saved["added"][key] = entry
    if reason == "too new":
        return "noAge", {"n": build.MIN_AGE_DAYS,
                         "date": str(date.fromisoformat(row["created"]) + timedelta(days=build.MIN_AGE_DAYS))}, True
    return "botAdded", {"title": build.title_of(row["repo"])}, True


def hide(repo, why, saved, today):
    saved["hidden"][repo.lower()] = {"repo": repo, "why": why, "on": str(today)}
    saved["added"].pop(repo.lower(), None)


def report(asks, saved, hub, today):
    """All open reports about one project -> [(ask, text key, label, how to close)]."""
    repo, key = asks[0]["repo"], asks[0]["repo"].lower()
    if any("hide" in a["labels"] for a in asks):
        hide(repo, "site owner", saved, today)
        return [(a, "botRemoved", "done", "completed") for a in asks]
    if any("keep" in a["labels"] for a in asks) or key in saved["kept"]:
        saved["kept"][key] = str(today)
        return [(a, "botKept", "done", "not_planned") for a in asks]

    replies, others = [], []
    for a in asks:
        if a["reason"] != "mine":
            others.append(a)
        elif hub.owns(a["login"], repo):
            hide(repo, "author", saved, today)
            replies.append((a, "botRemoved", "done", "completed"))
        else:
            replies.append((a, "botNotYours", "done", "not_planned"))
    if not others:
        return replies
    if key not in saved["hidden"] and hub.project(repo):
        people = {a["person"] for a in others if hub.account_age(a["login"], today) >= REPORTER_AGE_DAYS}
        if len(people) < REPORTS_NEEDED:
            return replies + [(a, "botReport", "noted", "") for a in others if "noted" not in a["labels"]]
        hide(repo, "reports", saved, today)
    return replies + [(a, "botRemoved", "done", "completed") for a in others]


def answer(issues, saved, hub, today):
    """Changes `saved` and returns the replies: [(ask, text key, values, label, close)]."""
    asks = [a for a in map(parse, issues) if a]
    replies = []
    for a in sorted((a for a in asks if a["kind"] == "add"), key=lambda a: a["number"]):
        try:
            text, values, accepted = add(a, saved, hub, today)
        except RuntimeError as exc:             # GitHub did not answer; the request stays open
            print(f"! #{a['number']}: {exc}")
            continue
        replies.append((a, text, values, "done", "completed" if accepted else "not_planned"))
    reports = {}
    for a in asks:
        if a["kind"] == "report":
            reports.setdefault(a["repo"].lower(), []).append(a)
    for group in reports.values():
        try:
            replies += [(a, text, {}, label, close) for a, text, label, close in report(group, saved, hub, today)]
        except RuntimeError as exc:
            print(f"! #{group[0]['number']}: {exc}")
    return replies


def push(message):
    """Save data/requests.json in the repository; tries again if someone else saved meanwhile."""
    git = lambda *args: subprocess.run(["git", *args], cwd=build.ROOT, capture_output=True, text=True)
    git("add", "data/requests.json")
    if git("diff", "--cached", "--quiet").returncode == 0:
        return
    if git("commit", "-m", message).returncode:
        sys.exit("The decisions could not be saved; nothing was answered.")
    for _ in range(4):
        if git("push").returncode == 0:
            return
        if git("pull", "--rebase").returncode:
            git("rebase", "--abort")
            break
    if os.environ.get("GITHUB_ACTIONS"):                 # a temporary copy: leave it as it was
        git("reset", "--hard", "@{upstream}")
    sys.exit("The decisions could not be sent to GitHub; nothing was answered.")


def site_address(repository):
    owner, name = repository.split("/")
    home = f"https://{owner.lower()}.github.io/"
    return home if name.lower() == f"{owner.lower()}.github.io" else home + name + "/"


def main():
    repository = os.environ.get("GITHUB_REPOSITORY", "")
    if not REPO.fullmatch(repository):
        sys.exit("GITHUB_REPOSITORY is not set: this runs on GitHub, after the site is published.")
    hub, saved = GitHub(repository), build.load_requests()
    today = datetime.now(timezone.utc).date()
    replies = answer(hub.open_issues(), saved, hub, today)
    fetch.save(build.REQUESTS, saved)
    push("Requests from the site")                       # first saved, then answered
    for ask, key, values, label, close in replies:
        page = "report" if ask["kind"] == "report" else "add"
        link = f"{site_address(repository)}#/{page}?repo={ask['repo']}"
        hub.reply(ask["number"], say(ask["language"], key, **values) + f"\n\n{link}", label, close)
        print(f"#{ask['number']} {ask['kind']} {ask['repo']}: {key}")
    print(f"{len(replies)} answered")


if __name__ == "__main__":
    main()
