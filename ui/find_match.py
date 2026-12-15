"""Finds teammates by asking Cognee, our memory.

1. Cognee picks the people and the reasons, and suggests who connects them (memory_store.py).
2. This file checks every pick against the cards, so a made-up person, project or
   link never reaches the page. If Cognee's chain is missing or has a wrong link,
   Python finds the shortest real chain from the project history instead.
3. Python works out the score, so the same facts always give the same number.

There is no backup answer without Cognee. If memory is down, the page says so.
"""

from . import memory_store
from .profiles import find_path, find_user, load_cards, missing_role, projects_of, teammates_of

# How the score adds up to 100.
HAS_SKILL = 40
USED_IT_IN_A_PROJECT = 25
SHARES_A_TEAMMATE = 25
LONGER_CHAIN = 10
EACH_SHARED_INTEREST = 5  # counts at most 2


async def find_match(user, request):
    cards = load_cards()
    me = find_user(cards, user)
    picks = await memory_store.recall_picks(user, request)

    matches, seen = [], set()
    for pick in picks:
        person = find_user(cards, pick.name)
        if person is None or pick.name in seen or not can_suggest(cards, me, person):
            continue
        seen.add(pick.name)
        path = checked_path(cards, user, pick) or find_path(cards, user, pick.name)
        matches.append({
            "name": pick.name,
            "score": score(cards, me, person, path, request),
            "reasons": pick.reasons[:3],
            "message": draft_message(me, person, path),
            "path": path,
        })
    matches.sort(key=lambda match: -match["score"])
    return matches


def can_suggest(cards, me, person):
    return (
        person["name"] != me["name"]
        and person["status_today"] == "looking for a team"
        and person["name"] not in teammates_of(cards, me["name"])
    )


def checked_path(cards, user, pick):
    """Cognee's chain of people, but only if every link is real."""
    path, at = [], user
    for link in pick.path:
        shared = teammates_of(cards, link.from_person).get(link.to_person, [])
        if link.from_person != at or link.project not in shared:
            return []
        path.append({"from": link.from_person, "to": link.to_person, "project": link.project})
        at = link.to_person
    return path if at == pick.name else []


def wanted_skills(cards, me, request):
    skills = {skill for person in cards["users"] for skill in person["skills"]}
    wanted = {skill for skill in skills if skill.lower() in request.lower()}
    return wanted or ({missing_role(me)} if missing_role(me) else set())


def score(cards, me, person, path, request):
    wanted = wanted_skills(cards, me, request)
    used = {p["built_by"][person["name"]] for p in projects_of(cards, person["name"])}
    shared = set(me["interests"]) & set(person["interests"])

    total = EACH_SHARED_INTEREST * min(len(shared), 2)
    if wanted & set(person["skills"]):
        total += HAS_SKILL
    if wanted & used:
        total += USED_IT_IN_A_PROJECT
    if path:
        total += SHARES_A_TEAMMATE if len(path) == 2 else LONGER_CHAIN
    return total


def draft_message(me, person, path):
    parts = [f"Hi {person['name']}! I'm {me['name']}."]
    if len(path) == 2:
        parts.append(
            f"We've both worked with {path[0]['to']}: me on {path[0]['project']}, "
            f"you on {path[1]['project']}."
        )
    elif path:
        parts.append(f"We're connected through {path[-1]['from']}, who you built {path[-1]['project']} with.")
    if missing_role(me):
        parts.append(f"My team, {me['team_today']}, needs a {missing_role(me)} teammate.")
    else:
        parts.append("I'm looking for someone to build with today.")
    parts.append("Want to talk?")
    return " ".join(parts)
