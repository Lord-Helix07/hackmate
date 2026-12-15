"""Everything we work out about a person from ui_data/cards.json.

Nothing here is typed in by hand: change cards.json and every page changes too.
"""

import json
import pathlib
import re
import threading
from collections import deque

CARDS_FILE = pathlib.Path(__file__).parent.parent / "ui_data" / "cards.json"

# Held while reading or saving, so nobody reads the file halfway through a save.
FILE_LOCK = threading.RLock()


class CardsError(Exception):
    """cards.json can't be used. The message is safe to show on the page."""


# ---------- Reading the data ----------

def load_cards():
    try:
        with FILE_LOCK:
            cards = json.loads(CARDS_FILE.read_text(encoding="utf-8"))
        # All of these must be there.
        cards["users"], cards["projects"], cards["hackathons"], cards["today"]["name"]
        return cards
    except FileNotFoundError:
        raise CardsError("The file ui_data/cards.json is missing.")
    except (ValueError, KeyError, TypeError):
        raise CardsError("The file ui_data/cards.json isn't in the expected format.")


def find_user(cards, name):
    """The person with this name, or None."""
    return next((user for user in cards["users"] if user["name"] == name), None)


# ---------- One badge ----------

def missing_role(user):
    """"on a team, missing a frontend teammate" -> "frontend". Otherwise None."""
    found = re.search(r"missing an? (.+) teammate", user.get("status_today") or "")
    return found.group(1) if found else None


def ribbon_for(user):
    """Turn today's status into a short ribbon: its text and its kind (color)."""
    status = user.get("status_today") or ""
    team = user.get("team_today")

    if status == "looking for a team":
        return {"text": "Looking for a team", "kind": "looking"}
    if missing_role(user):
        return {"text": f"Team needs {missing_role(user)}", "kind": "looking"}
    if status == "not attending":
        return {"text": "Not here today", "kind": "away"}
    if status.startswith("left"):
        return {"text": "Left for the day", "kind": "away"}
    if team:
        return {"text": f"On team {team}", "kind": "team"}
    return {"text": status or "No status yet", "kind": "team"}


def make_badge(user):
    return {
        "name": user["name"],
        "skills": user.get("skills", []),
        "experience": user.get("experience", ""),
        "ribbon": ribbon_for(user),
    }


# ---------- Past projects and what they prove ----------

def projects_of(cards, name):
    """Every project this person helped build."""
    return [p for p in cards["projects"] if name in p.get("built_by", {})]


def past_projects(cards, name):
    """The same projects, with just the details the page shows."""
    return [
        {
            "name": project["name"],
            "idea": project.get("idea", ""),
            "hackathon": project.get("submitted_to", ""),
            "result": project.get("result", ""),
            "feedback": project.get("feedback", ""),
            "role": project["built_by"][name],
            "teammates": [b for b in project["built_by"] if b != name],
        }
        for project in projects_of(cards, name)
    ]


def prizes_of(cards, name):
    """Projects that won something. Being a finalist is not a prize."""
    return [
        {"project": p["name"], "prize": p["result"]}
        for p in projects_of(cards, name)
        if p.get("result", "").lower().startswith("won")
    ]


def highlight_of(cards, name):
    """Their best result, like "Finalist at City Hacks 5". Empty if they have none yet."""
    results = [
        (p.get("result", ""), p.get("submitted_to", "")) for p in projects_of(cards, name)
        if p.get("result") and p["result"].lower() != "did not place"
    ]
    if not results:
        return ""
    result, hackathon = sorted(results, key=lambda r: not r[0].lower().startswith("won"))[0]
    return f"{result} at {hackathon}" if hackathon else result


def hackathons_of(cards, user):
    """Hackathons on their badge, plus any from projects teammates added later."""
    from_projects = [p["submitted_to"] for p in projects_of(cards, user["name"])]
    return list(dict.fromkeys(user.get("attended", []) + from_projects))


def split_skills(cards, user):
    """Proven = they had that role in a past project. Listed = no project yet."""
    proven = []
    for project in projects_of(cards, user["name"]):
        role = project["built_by"][user["name"]]
        if role and role not in proven:
            proven.append(role)
    listed = [skill for skill in user.get("skills", []) if skill not in proven]
    return {"proven": proven, "listed": listed}


# ---------- Who has worked with whom ----------

def teammates_of(cards, name):
    """Past teammates and shared projects, like {"Maya": ["Lantern"]}."""
    teammates = {}
    for project in projects_of(cards, name):
        for other in project["built_by"]:
            if other != name:
                teammates.setdefault(other, []).append(project["name"])
    return teammates


def make_string(from_name, to_name, projects):
    """One lanyard string between two people, labeled with what they built."""
    return {"from": from_name, "to": to_name, "project": " and ".join(projects)}


def network_of(cards, name):
    """Past teammates, then those teammates' other teammates, and the strings."""
    first = teammates_of(cards, name)
    second = []
    strings = [make_string(name, mate, projects) for mate, projects in first.items()]

    for mate in first:
        for other, projects in teammates_of(cards, mate).items():
            if other == name or other in first:
                continue  # already in the picture
            if other not in second:
                second.append(other)
            strings.append(make_string(mate, other, projects))

    return {"teammates": list(first), "their_teammates": second, "strings": strings}


def find_path(cards, start, end):
    """The shortest chain of strings from one person to another. [] if there is none."""
    paths = {start: []}
    waiting = deque([start])
    while waiting:
        person = waiting.popleft()
        if person == end:
            return paths[person]
        for mate, projects in teammates_of(cards, person).items():
            if mate not in paths:
                paths[mate] = paths[person] + [make_string(person, mate, projects)]
                waiting.append(mate)
    return []


# ---------- The whole home page ----------

def default_request(user):
    """What to look for before someone types their own request."""
    role = missing_role(user)
    return f"a {role} teammate" if role else ""


def editable(user):
    """What the edit form starts with."""
    status = user.get("status_today") or ""
    kind = "looking" if status == "looking for a team" else "open" if missing_role(user) else "full" if status == "on a full team" else "keep"
    return {
        "who": (user.get("experience") or "").split(",")[0],
        "status": kind,
        "team": user.get("team_today") or "",
        "needs": missing_role(user) or "",
    }


def home_page(cards, user):
    name = user["name"]
    return {
        "badge": make_badge(user),
        "interests": user.get("interests", []),
        "goal": user.get("goal", ""),
        "edit": editable(user),
        # "Loft Hacks 2026" -> "Loft Hacks"
        "event": re.sub(r"\s+\d{4}$", "", cards["today"]["name"]),
        "request": default_request(user),
        "hackathons": hackathons_of(cards, user),
        "prizes": prizes_of(cards, name),
        "skills": split_skills(cards, user),
        "network": network_of(cards, name),
        "projects": past_projects(cards, name),
    }
