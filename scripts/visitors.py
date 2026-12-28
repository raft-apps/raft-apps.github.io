"""Collects what visitors leave on the site: stars for tools, comments on programs.

Visitors need no account. The page sends stars and comments to a free Firebase
database (address in settings.json); firebase-rules.json, pasted there once,
lets a browser write only its own. This script reads them a few times a day,
counts the stars and leaves out comments that break the rules below. So nothing
appears on the site unchecked, the pages stay fast, and if the database is down
they keep what was there before.

To remove a comment by hand, delete it in the Firebase console.

    python scripts/visitors.py
"""
import json
import re
import time
import unicodedata
import urllib.request
from collections import Counter, defaultdict

import build
import fetch

OUT = build.ROOT / "data" / "visitors.json"
DAY = 86_400_000                 # the database writes the time in milliseconds
MAX_PER_DAY = 20                 # stars or comments counted for one place from one day: slows down cheating
COMMENTS_SHOWN = 50              # the newest ones, for each program
COMMENTS_PER_PERSON = 10         # in one day
SAME_TEXT = 3                    # the same words on this many programs are advertising
REPORTS_NEEDED = 3               # different people
TEXT_SIZE, NAME_SIZE = (3, 600), 30

PROJECT = re.compile(r"[a-z0-9-]+:[a-z0-9_,-]+")
TOOL = re.compile(PROJECT.pattern + ":[a-z0-9-]+")
VOTER = re.compile(r"[A-Za-z0-9_-]{1,128}")

# The page checks links with the same pattern, to tell people before sending.
LINK = re.compile(r"://|\bwww\.|\S@\S+\.\S|\b[\w-]+\.(com|net|org|ru|xyz|top|info|shop|site|online|link|click|biz|live|store|ly|me|cc|tk)\b", re.I)
PHONE = re.compile(r"(\d[ ().-]{0,2}){9,}")
INSULT = re.compile(
    r"\b(fuck\w*|motherf\w+|cunts?|bitch(es)?|nigg(er|a)s?|faggots?|retards?|whores?|kill yourself|kys|"
    r"pizd[aă]\w*|muist\w*|futu-?[țt]i|pula mea|curv[aăe]|"
    r"put[ao]s?|gilipollas|maric[oó]n(es)?|hij[oa]s? de puta|caralho|viados?|filh[oa]s? da puta|"
    r"putes?|salopes?|encul[eé]\w*|connards?|hurensohn|fotzen?|wichser|arschloch|"
    r"puttan[ae]|vaffanculo|stronz[oiae]|kurw\w*|chuj\w*|(s|wy)pierdal\w*|orospu\w*|siktir\w*|"
    r"ху[йяюе]\w*|пизд\w*|бля(дь|ть|ди)?|сук[аи]|пид[оа]р\w*|"
    r"viagra|cialis|casino|porno?|escorts?|onlyfans)\b|傻逼|操你|妈的|死ね|くたばれ", re.I)


def project_key(repo):
    """The name of a program in the database, which does not allow dots or slashes."""
    return repo.lower().replace("/", ":").replace(".", ",")


def tool_key(repo, tool):
    return project_key(repo) + ":" + tool


def entries(data, name):
    """[(place, person, entry)] from {place: {person: entry}}, skipping anything odd."""
    return [(place, person, entry) for place, given in (data if isinstance(data, dict) else {}).items()
            if name.fullmatch(place) and isinstance(given, dict)
            for person, entry in given.items() if VOTER.fullmatch(person)]


def count_stars(votes):
    """{tool: [average, how many]} from {tool: {voter: {"stars", "at"}}}."""
    days = defaultdict(lambda: defaultdict(list))
    for tool, _, vote in entries(votes, TOOL):
        stars, at = (vote.get("stars"), vote.get("at")) if isinstance(vote, dict) else (None, None)
        if type(stars) is int and 1 <= stars <= 5 and type(at) is int:
            days[tool][at // DAY].append((at, stars))
    result = {}
    for tool, by_day in days.items():
        counted = [stars for day in by_day.values() for _, stars in sorted(day)[:MAX_PER_DAY]]
        result[tool] = [round(sum(counted) / len(counted), 1), len(counted)]
    return result


def tidy(text):
    """Plain words only: no invisible or direction-changing characters, no towers of accents."""
    kept, marks = [], 0
    for c in unicodedata.normalize("NFC", text if isinstance(text, str) else ""):
        kind = unicodedata.category(c)
        marks = marks + 1 if kind == "Mn" else 0
        if marks <= 2 and (c == "\n" or c == "\u200d" or kind[0] != "C"):
            kept.append(c)
    return re.sub(r"\n{3,}", "\n\n", re.sub(r"[^\S\n]+", " ", "".join(kept))).strip()


def is_welcome(text, name):
    letters = [c for c in text if c.isalpha()]
    return (TEXT_SIZE[0] <= len(text) <= TEXT_SIZE[1] and len(name) <= NAME_SIZE and len(letters) >= 2
            and not re.search(r"([^\s.])\1{7}", text)
            and not any(rule.search(x) for rule in (LINK, PHONE, INSULT) for x in (text, name)))


def choose_comments(comments, reports):
    """{program: [{id, text, name, lang, on}]}, newest first, without those that break the rules."""
    reporters = Counter()
    for project, author, people in entries(reports, PROJECT):
        if isinstance(people, dict):
            reporters[project, author] = sum(1 for person, said in people.items() if said is True and person != author)

    found = []
    for project, person, entry in entries(comments, PROJECT):
        if isinstance(entry, dict) and type(entry.get("at")) is int and reporters[project, person] < REPORTS_NEEDED:
            text, name = tidy(entry.get("text")), tidy(entry.get("name", "")).replace("\n", " ")
            if is_welcome(text, name):
                found.append((entry["at"], project, person, text, name, str(entry.get("lang"))))
    found.sort()

    places = defaultdict(set)
    for _, project, _, text, _, _ in found:
        places[re.sub(r"\W+", "", text.lower())].add(project)
    shown, by_person, by_project = defaultdict(list), Counter(), Counter()
    for at, project, person, text, name, lang in found:
        by_person[person, at // DAY] += 1
        by_project[project, at // DAY] += 1
        if by_person[person, at // DAY] > COMMENTS_PER_PERSON or by_project[project, at // DAY] > MAX_PER_DAY \
                or len(places[re.sub(r"\W+", "", text.lower())]) >= SAME_TEXT:
            continue
        row = {"id": person, "text": text, "on": time.strftime("%Y-%m-%d", time.gmtime(at / 1000))}
        if name:
            row["name"] = name
        if re.fullmatch("[a-z]{2}", lang):
            row["lang"] = lang
        shown[project].insert(0, row)
    return {project: rows[:COMMENTS_SHOWN] for project, rows in shown.items()}


def load():
    saved = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    return {"stars": saved.get("stars", {}), "comments": saved.get("comments", {})}


def main():
    database, saved = build.load_settings()["database"], load()
    if database:
        def read(name):
            with urllib.request.urlopen(f"{database}/{name}.json", timeout=60) as answer:
                return json.load(answer)
        try:
            saved = {"stars": count_stars(read("votes")), "comments": choose_comments(read("comments"), read("reports"))}
        except (OSError, ValueError) as exc:
            print(f"::warning::Stars and comments could not be read, the old ones are kept: {exc}")
    fetch.save(OUT, saved)
    print(f"{len(saved['stars'])} tools have stars, {sum(map(len, saved['comments'].values()))} comments are shown")


if __name__ == "__main__":
    main()
