"""Everything we work out about a person from ui_data/cards.json.

Nothing here is typed in by hand: change cards.json and every page changes too.
"""

import json
import pathlib
import re
from collections import deque

CARDS_FILE = pathlib.Path(__file__).parent.parent / "ui_data" / "cards.json"


class CardsError(Exception):
    """cards.json can't be used. The message is safe to show on the page."""


# ---------- Reading the data ----------

def load_cards():
    try:
        cards = json.loads(CARDS_FILE.read_text(encoding="utf-8"))
        # All of these must be there.
        cards["users"], cards["projects"], cards["hackathons"], cards["today"]["name"]
        return cards
    except FileNotFoundError:
        raise CardsError("The file ui_data/cards.json is missing.")
    except (ValueError, KeyError, TypeError):
        raise CardsError("The file ui_data/cards.json isn't in the expected format.")


def people_by_id(cards):
    """Give each person a web-safe id: "Sam" -> "sam". A second Sam is "sam-2"."""
    people = {}
    for user in cards["users"]:
        base = re.sub(r"[^a-z0-9]+", "-", user["name"].lower()).strip("-") or "person"
        person_id, number = base, 2
        while person_id in people:
            person_id, number = f"{base}-{number}", number + 1
        people[person_id] = user
    return people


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


def make_badge(person_id, user):
    return {
        "id": person_id,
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


def split_skills(cards, user):
    """Proven = they had that role in a past project. Listed = no project yet."""
    proven = []
    for project in projects_of(cards, user["name"]):
        role = project["built_by"][user["name"]]
        if role not in proven:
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


def home_page(cards, person_id, user):
    name = user["name"]
    return {
        "badge": make_badge(person_id, user),
        "interests": user.get("interests", []),
        "goal": user.get("goal", ""),
        # "Loft Hacks 2026" -> "Loft Hacks"
        "event": re.sub(r"\s+\d{4}$", "", cards["today"]["name"]),
        "request": default_request(user),
        "hackathons": user.get("attended", []),
        "prizes": prizes_of(cards, name),
        "skills": split_skills(cards, user),
        "network": network_of(cards, name),
        "projects": past_projects(cards, name),
    }
