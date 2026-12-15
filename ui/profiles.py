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
    """The same projects, with the details remember_profile gets."""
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


def person_details(cards, name):
    """What the small panel shows about someone. Works for teammates without a card too."""
    user = find_user(cards, name)
    return {
        "has_card": user is not None,
        "skills": user.get("skills", []) if user else [],
        "interests": user.get("interests", []) if user else [],
        "status": ribbon_for(user)["text"] if user else "",
        "projects": [{"name": p["name"], "role": p["built_by"][name]} for p in projects_of(cards, name)],
    }


def prizes_of(cards, name):
    """Projects that won something. Being a finalist is not a prize."""
    return [
        {"project": p["name"], "prize": p["result"]}
        for p in projects_of(cards, name)
        if p.get("result", "").lower().startswith("won")
    ]


def hackathons_of(cards, user):
    """Hackathons on their badge, plus any from projects teammates added later."""
    from_projects = [p["submitted_to"] for p in projects_of(cards, user["name"])]
    return list(dict.fromkeys(user.get("attended", []) + from_projects))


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
    """One string between two people, labeled with what they built."""
    return {"from": from_name, "to": to_name, "project": " and ".join(projects)}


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


# ---------- About a match ----------

def project_details(project):
    """What the page shows when someone clicks a project's name on the map."""
    return {
        "name": project["name"],
        "idea": project.get("idea", ""),
        "hackathon": project.get("submitted_to", ""),
        "result": project.get("result", ""),
        "built_by": [{"name": name, "role": role} for name, role in project["built_by"].items()],
    }


def shared_projects(cards, string):
    """The projects behind one string on a path, so each name can be clicked."""
    return [
        p for p in projects_of(cards, string["from"])
        if string["to"] in p["built_by"] and p["name"] in string["project"]
    ]


def best_project(cards, name, request):
    """The project where they did what was asked for, or else their first one."""
    projects = projects_of(cards, name)
    asked_for = (p for p in projects if p["built_by"][name] and p["built_by"][name] in request.lower())
    return next(asked_for, projects[0] if projects else None)


def proof_for(cards, name, request):
    """One line that backs up their skills, like "Frontend on ClearClass, Finalist"."""
    project = best_project(cards, name, request)
    if project is None:
        return "First hackathon"
    role = project["built_by"][name] or "worked"
    return ", ".join(filter(None, [f"{role[0].upper()}{role[1:]} on {project['name']}", project.get("result")]))


def quote_about(cards, name, request, reasons):
    """What a past teammate said about them, from project feedback. None if nobody has.

    Feedback looks like "Maya said Priya rebuilt the whole page overnight." It only
    counts if the speaker was on the project and is talking about this person.
    """
    quotes = []
    for project in projects_of(cards, name):
        feedback = project.get("feedback", "")
        speaker, said, words = feedback.partition(" said ")
        if said and speaker != name and speaker in project["built_by"] and re.search(rf"\b{re.escape(name)}\b", words):
            in_reasons = any(repeats(reason, feedback) for reason in reasons)
            is_best = project is best_project(cards, name, request)
            quotes.append((in_reasons, is_best, {"from": speaker, "text": words[0].upper() + words[1:], "feedback": feedback}))
    # Prefer the one find_match picked, then the one about their best project.
    return max(quotes, key=lambda q: q[:2])[2] if quotes else None


def status_for(user):
    """Today's status, with the team's name if that team needs someone."""
    role = missing_role(user)
    if role and user.get("team_today"):
        return f"Team {user['team_today']} needs {role}"
    return ribbon_for(user)["text"]


SMALL_WORDS = {"a", "an", "the", "for", "their", "they", "is", "are", "currently", "today"}


def repeats(reason, shown):
    """True if a reason only says something the page already shows."""
    words = lambda text: set(re.findall(r"[\w']+", text.lower())) - SMALL_WORDS
    return words(reason) <= words(shown)


# ---------- The whole home page ----------

def looking_today(cards, user):
    """A count of who's free, like "7 people looking for a team, 3 do frontend."."""
    looking = [u for u in cards["users"] if u.get("status_today") == "looking for a team" and u["name"] != user["name"]]
    other = "other " if user.get("status_today") == "looking for a team" else ""
    text = f"{len(looking)} {other}{'person' if len(looking) == 1 else 'people'} looking for a team"
    role = missing_role(user)
    if role:
        count = sum(role in u.get("skills", []) for u in looking)
        text += f", {count or 'none'} {'does' if count == 1 else 'do'} {role}"
    return text + "."


def default_request(user):
    """What to look for before someone types their own request."""
    role = missing_role(user)
    return f"a {role} teammate" if role else ""


def home_page(cards, user):
    name = user["name"]
    teammates = list(teammates_of(cards, name))
    return {
        "badge": make_badge(user),
        "interests": user.get("interests", []),
        "goal": user.get("goal", ""),
        # "Loft Hacks 2026" -> "Loft Hacks"
        "event": re.sub(r"\s+\d{4}$", "", cards["today"]["name"]),
        "request": default_request(user),
        "hackathons": hackathons_of(cards, user),
        "prizes": prizes_of(cards, name),
        "projects": [p["name"] for p in projects_of(cards, name)],
        "teammates": teammates,
        "looking": looking_today(cards, user),
        # Only this person's own teammates, not everyone.
        "people": {mate: person_details(cards, mate) for mate in teammates},
    }
