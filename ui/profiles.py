"""Everything the page knows about a person, read from the knowledge graph.

The graph is built from the cards stored for Cognee. The sample deck in
ui_data/cards.json is not used.
"""

import re
import sys
from pathlib import Path
from collections import deque

_AGENTS = Path(__file__).resolve().parents[2] / "AgenticAI2"
if str(_AGENTS) not in sys.path:
    sys.path.insert(0, str(_AGENTS))

from hackmate.agents.hacker_profile.descriptions import BUILD_DESCRIPTIONS
from hackmate.site_graph import GraphError, _LOCK, catalog

# Held while saving, so a new card is added to the graph in one piece.
FILE_LOCK = _LOCK


class CardsError(Exception):
    """The knowledge graph can't be used. The message is safe to show on the page."""


# ---------- Reading the graph ----------

def load_cards():
    """The stored deck behind the graph, for the form that adds a person."""
    try:
        loaded = catalog()
    except GraphError as exc:
        raise CardsError(str(exc)) from exc
    deck = loaded.deck
    today = deck.get("today")
    if not isinstance(today, dict) or not str(today.get("name") or "").strip():
        deck["today"] = {"name": loaded.event_name()}
    return deck


def find_user(cards, name):
    """The person with this name, read from the graph, or None."""
    if not isinstance(name, str) or not name.strip():
        return None
    try:
        return catalog().user_view(name)
    except GraphError as exc:
        raise CardsError(str(exc)) from exc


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
    """Every project this person helped build, from the built edges."""
    try:
        return catalog().projects_of(name)
    except GraphError as exc:
        raise CardsError(str(exc)) from exc


def past_projects(cards, name):
    """The same projects, with just the details the page shows."""
    return [
        {
            "name": project["name"],
            "idea": project.get("idea", ""),
            "hackathon": project.get("submitted_to", ""),
            "result": project.get("result", ""),
            "feedback": project.get("feedback", ""),
            "role": project["built_by"].get(name, ""),
            "teammates": [b for b in project["built_by"] if b != name],
            "tools": project.get("tools") or [],
            "prompt": project.get("prompt_answered") or "",
            "repo": project.get("repo") or "",
        }
        for project in projects_of(cards, name)
    ]


def prizes_of(cards, name):
    """Projects that placed or won something. Being a finalist is not a prize."""
    return [
        {"project": p["name"], "prize": p["result"]}
        for p in projects_of(cards, name)
        if _is_prize(p.get("result", ""))
    ]


def _is_prize(result):
    text = (result or "").lower()
    return text.startswith(("won", "1st", "2nd", "3rd"))


def highlight_of(cards, name):
    """Their best result, like "Finalist at City Hacks 5". Empty if they have none yet."""
    results = [
        (p.get("result", ""), p.get("submitted_to", "")) for p in projects_of(cards, name)
        if p.get("result") and p["result"].lower() != "did not place"
    ]
    if not results:
        return ""
    result, hackathon = sorted(results, key=lambda r: not _is_prize(r[0]))[0]
    return f"{result} at {hackathon}" if hackathon else result


def hackathons_of(cards, user):
    """Hackathons on their badge, plus any from projects teammates added later."""
    from_projects = [p["submitted_to"] for p in projects_of(cards, user["name"]) if p.get("submitted_to")]
    attended = [name for name in user.get("attended", []) if name]
    return list(dict.fromkeys(attended + from_projects))


def hackathon_views(cards, user):
    """Each hackathon name plus the theme and place stored on its card."""
    by_name = {}
    for hackathon in cards.get("hackathons") or []:
        if isinstance(hackathon, dict) and isinstance(hackathon.get("name"), str):
            by_name.setdefault(hackathon["name"].casefold(), hackathon)
    views = []
    for name in hackathons_of(cards, user):
        card = by_name.get(name.casefold(), {})
        size = card.get("event_size", card.get("size"))
        size_text = f"{size} people" if isinstance(size, int) and not isinstance(size, bool) and size > 0 else ""
        detail = " · ".join(
            part for part in (card.get("theme"), card.get("location"), card.get("event_type"), size_text) if part
        )
        views.append({"name": name, "detail": detail})
    return views


def split_skills(cards, user):
    """Proven = they had that role in a past project. Listed = no project yet."""
    proven = []
    for project in projects_of(cards, user["name"]):
        role = (project["built_by"].get(user["name"]) or "").strip()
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


def describe_build(name):
    """The official build name and the sentence that always goes with it."""
    if not isinstance(name, str) or not name.strip():
        return "", ""
    for label, description in BUILD_DESCRIPTIONS.items():
        if label.casefold() == name.strip().casefold():
            return label, description
    return name.strip(), ""


def home_page(cards, user):
    name = user["name"]
    event = cards.get("today", {}).get("name") or catalog().event_name()
    build, description = describe_build(user.get("build") or "")
    return {
        "badge": make_badge(user),
        "interests": user.get("interests", []),
        "goal": user.get("goal", ""),
        "profile": user.get("profile", ""),
        "github": user.get("github", ""),
        "linkedin": user.get("linkedin", ""),
        "build": build,
        "build_description": description,
        "rating": user.get("rating") if isinstance(user.get("rating"), int) else None,
        "edit": editable(user),
        # "Loft Hacks 2026" -> "Loft Hacks"
        "event": re.sub(r"\s+\d{4}$", "", event),
        "request": default_request(user),
        "hackathons": hackathon_views(cards, user),
        "prizes": prizes_of(cards, name),
        "skills": split_skills(cards, user),
        "network": network_of(cards, name),
        "projects": past_projects(cards, name),
    }
