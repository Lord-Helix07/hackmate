"""
Fills in the people/ cards from each person's PUBLIC GitHub account.
Only use this for people who agreed to be included.

    python fetch_github.py            # fill in every card in people/
    python fetch_github.py r08        # just one person

What it fills (only if the field is still empty, so hand-written answers win):
  profile    <- their GitHub bio
  skills     <- the languages their own repos use most
  interests  <- the topics on their repos
  past_projects <- up to 5 of their own public repos (not forks):
                   name, description as idea, link, language + topics as tools
It does NOT fill: result, prompt_answered, hackathon, goals, experience,
rating or build. GitHub doesn't know those. LinkedIn is not touched.

Every card it changes gets a "github_source" note saying which fields came
from GitHub and when. Optional: put GITHUB_TOKEN=... in .env so GitHub lets
you make more requests (without it you get 60 an hour, enough for ~25 people).
"""
import json
import os
import sys
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

PEOPLE = Path(__file__).parent / "people"
MAX_REPOS = 5


def gh(path):
    req = urllib.request.Request("https://api.github.com" + path)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", "hackmate-fetch")
    if os.getenv("GITHUB_TOKEN"):
        req.add_header("Authorization", "Bearer " + os.getenv("GITHUB_TOKEN"))
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read())


def username(card):
    url = (card.get("links") or {}).get("github", "")
    url = url.split("?")[0].rstrip("/")
    return url.split("/")[-1] if "github.com/" in url else None


def fill(card):
    user = username(card)
    if not user:
        return "no GitHub link, skipped"
    profile = gh(f"/users/{user}")
    repos = gh(f"/users/{user}/repos?per_page=100&type=owner&sort=pushed")
    own = [r for r in repos if not r.get("fork")]

    langs = Counter(r["language"] for r in own if r.get("language"))
    topics = Counter(t for r in own for t in r.get("topics", []))
    # "top" repos: most stars first, then most recently pushed
    top = sorted(own, key=lambda r: (r.get("stargazers_count", 0), r.get("pushed_at") or ""), reverse=True)[:MAX_REPOS]

    changed = []
    if not card.get("profile") and profile.get("bio"):
        card["profile"] = profile["bio"].strip()
        changed.append("profile")
    if not card.get("skills") and langs:
        card["skills"] = [l for l, _ in langs.most_common(8)]
        changed.append("skills")
    if not card.get("interests") and topics:
        card["interests"] = [t for t, _ in topics.most_common(5)]
        changed.append("interests")

    projects = [p for p in card.get("past_projects", []) if p.get("name", "").strip()]
    have = {p["name"].lower() for p in projects}
    added = 0
    for r in top:
        if r["name"].lower() in have:
            continue
        tools = ([r["language"]] if r.get("language") else []) + r.get("topics", [])[:5]
        projects.append({
            "name": r["name"],
            "idea": r.get("description") or "",
            "github_url": r["html_url"],
            "tools": tools,
            "result": "",
            "prompt_answered": "",
            "hackathon_name": "",
            "hackathon_location": "",
            "hackathon_theme": "",
            "teammates": [],
            "source": "github",
        })
        added += 1
    if added:
        changed.append(f"past_projects (+{added})")
    card["past_projects"] = projects or card.get("past_projects", [])

    if changed:
        card["github_source"] = {
            "username": user,
            "fields": changed,
            "fetched_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        }
    return ", ".join(changed) if changed else "nothing new (already filled in)"


def main():
    only = sys.argv[1] if len(sys.argv) > 1 else None
    for f in sorted(PEOPLE.glob("*.json")):
        card = json.loads(f.read_text())
        if only and card["id"] != only:
            continue
        try:
            result = fill(card)
            f.write_text(json.dumps(card, indent=2, ensure_ascii=False) + "\n")
        except Exception as e:  # e.g. rate limit or a renamed account
            result = f"ERROR: {e}"
        print(f"{card['id']} {card['name']:<24} {result}")
    print("\nNow check the files in people/, then run: python hackmate_memory.py reset && python hackmate_memory.py load")


if __name__ == "__main__":
    main()
