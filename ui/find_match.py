"""Finds teammates. THIS IS THE FILE TO CONNECT TO COGNEE.

======================================================================
 PLACEHOLDER: the scores below are made up, and the picks come from a
 few simple rules. Replace the inside of find_match() with Cognee.
======================================================================

The web page only needs find_match(user, request) to keep this shape.

It is given:
    user      the person's name, like "Sam"
    request   what they typed, like "a frontend teammate" (may be "")

It returns a list, best match first. The page shows the first three:
    {
        "name":    "Priya",                 must be a name in cards.json
        "score":   92,                      0 to 100, or None
        "reasons": ["Did frontend on ..."], short sentences
        "message": "Hi Priya! ...",         a draft the user can copy
        "path": [                           who connects them, in order
            {"from": "Sam",  "to": "Maya",  "project": "Lantern"},
            {"from": "Maya", "to": "Priya", "project": "ClearClass"},
        ],                                  use [] if nobody connects them
        "placeholder": True,                leave this out for real matches
    }

Good to know:
- "placeholder": True shows a "placeholder" note on the page. Once real matches
  leave it out, the note disappears by itself.
- People with no past projects always show as "New here", whatever their score.
- Cognee's functions are async. You can write "async def find_match" and use
  "await" inside it. The page works either way.
"""

from .profiles import (
    find_path, find_user, load_cards, missing_role, projects_of, teammates_of,
)

PLACEHOLDER_SCORES = [92, 84, 76]  # made up: first, second and third place


def find_match(user, request):
    """PLACEHOLDER version. Replace with Cognee."""
    cards = load_cards()
    me = find_user(cards, user)
    wanted = wanted_skills(cards, request)

    # People to suggest: free today, and not someone they already worked with.
    already_know = teammates_of(cards, user)
    people = [
        person for person in cards["users"]
        if person["name"] != user
        and person["name"] not in already_know
        and is_open(person, me)
    ]

    # Best first: has a requested skill, then the closest connection.
    def order(person):
        has_skill = any(skill in wanted for skill in person["skills"])
        steps = len(find_path(cards, user, person["name"])) or 99
        return (not has_skill, steps, -len(shared_interests(me, person)), person["name"])

    people.sort(key=order)

    matches = []
    for person, score in zip(people, PLACEHOLDER_SCORES):
        path = find_path(cards, user, person["name"])
        matches.append({
            "name": person["name"],
            "score": score if projects_of(cards, person["name"]) else None,
            "reasons": reasons_for(cards, me, person, path, wanted),
            "message": draft_message(me, person, path),
            "path": path,
            "placeholder": True,
        })
    return matches


# ---------- PLACEHOLDER helpers: safe to delete with the code above ----------

def wanted_skills(cards, request):
    all_skills = {skill for person in cards["users"] for skill in person["skills"]}
    return {skill for skill in all_skills if skill in request.lower()}


def is_open(person, me):
    if person["status_today"] == "looking for a team":
        return True
    return missing_role(person) in me["skills"]  # their team needs what I do


def shared_interests(me, person):
    return [i for i in me["interests"] if i in person["interests"]]


def reasons_for(cards, me, person, path, wanted):
    name = person["name"]
    reasons = []

    projects = projects_of(cards, name)
    if projects:
        # Show the project where they did what was asked for, if there is one.
        best = next((p for p in projects if p["built_by"][name] in wanted), projects[0])
        did = f"Did {best['built_by'][name]}" if best["built_by"][name] else "Worked"
        reasons.append(f"{did} on {best['name']} at {best['submitted_to']}")
    else:
        reasons.append(f"Lists {' and '.join(person['skills'])}, and this is their first hackathon")

    if path:
        # What the person who connects them said, if it's about this match.
        shared = next(p for p in projects if p["name"] in path[-1]["project"])
        if name in shared["feedback"] and not shared["feedback"].startswith(name):
            reasons.append(shared["feedback"].rstrip("."))

    both_like = shared_interests(me, person)
    if both_like:
        reasons.append(f"You both care about {' and '.join(both_like)}")

    if missing_role(person):
        reasons.append(f"Their team, {person['team_today']}, needs {missing_role(person)}")
    else:
        reasons.append("Looking for a team today")
    return reasons


def draft_message(me, person, path):
    parts = [f"Hi {person['name']}! I'm {me['name']}."]

    if len(path) == 2:
        friend = path[0]["to"]
        parts.append(
            f"We've both worked with {friend}: me on {path[0]['project']}, "
            f"you on {path[1]['project']}."
        )
    elif path:
        parts.append(f"We're connected through {path[-1]['from']}, who you built {path[-1]['project']} with.")

    if missing_role(person):
        parts.append(f"I do {missing_role(person)}, and I heard {person['team_today']} needs someone.")
    elif missing_role(me):
        parts.append(f"My team, {me['team_today']}, needs a {missing_role(me)} teammate.")
    elif me["status_today"] == "looking for a team":
        parts.append("I'm looking for a team today too.")
    else:
        parts.append("I'd like to build something with you.")

    parts.append("Want to talk?")
    return " ".join(parts)
