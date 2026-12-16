"""Checks the "Create your card" form and saves new people to the knowledge graph.

Everything typed in the form is treated as unsafe. Each piece is checked here,
on the server, because checks in the browser can be skipped.
"""

import unicodedata

from . import profiles

WHO_YOU_ARE = ["Student", "Graduate student", "Works full time", "Career changer"]
MOST_ITEMS = 6  # the most skills, interests, projects or teammates


class ProfileError(Exception):
    """Something in the form needs fixing. "field" is the box to send them back to."""

    def __init__(self, message, field):
        super().__init__(message)
        self.field = field


# ---------- Checking one piece of text ----------

def clean_text(value, field, missing, longest):
    """Tidy the spaces, then check the text isn't empty, too long or strange."""
    if not isinstance(value, str):
        raise ProfileError(missing, field)
    text = " ".join(unicodedata.normalize("NFC", value).split())
    if not text:
        raise ProfileError(missing, field)
    if len(text) > longest:
        raise ProfileError(f"That's too long. Use {longest} characters or fewer.", field)
    if not text.isprintable():
        raise ProfileError("That has a character we can't use. Try typing it again.", field)
    return text


def clean_name(value, field, missing):
    name = clean_text(value, field, missing, 30)
    allowed = all(
        letter.isalpha() or letter in " .-'’" or unicodedata.category(letter)[0] == "M"
        for letter in name
    )
    if not allowed or not any(letter.isalpha() for letter in name):
        raise ProfileError("Names can only use letters, spaces, hyphens, periods and apostrophes.", field)
    return name


def clean_list(value, field, missing, clean_one):
    """Check a list, or text with commas like "music, maps". Repeats are dropped."""
    if isinstance(value, str):
        value = [part for part in value.split(",") if part.strip()]
    if not isinstance(value, list) or not value:
        raise ProfileError(missing, field)
    if len(value) > MOST_ITEMS:
        raise ProfileError(f"That's a lot! Choose {MOST_ITEMS} at most.", field)
    cleaned = {}
    for item in value:
        item = clean_one(item)
        cleaned.setdefault(item.casefold(), item)
    return list(cleaned.values())


def same(one, other):
    """True if two names match, ignoring capital letters."""
    return one.casefold() == other.casefold()


def find_name(cards, typed):
    """Find a person by what someone typed: " maya " -> "Maya". None if not found."""
    if not isinstance(typed, str):
        return None
    typed = " ".join(unicodedata.normalize("NFC", typed).split())
    return next((u["name"] for u in cards["users"] if same(u["name"], typed)), None)


# ---------- Checking each step of the form ----------

def check_name(cards, form):
    name = clean_name(form.get("name"), "name", "Type your name first.")
    taken = find_name(cards, name)
    if taken:
        raise ProfileError(
            f"There's already a card for {taken}. If that's you, go back and log in. "
            "If not, add a last name or initial.", "name"
        )
    return {"name": name}


def check_skills(cards, form):
    def one(skill):
        return clean_text(skill, "skills", "Pick at least one skill.", 24).lower()
    return {"skills": clean_list(form.get("skills"), "skills", "Pick at least one skill.", one)}


def check_about(cards, form):
    missing = "Add at least one interest."
    return {
        "interests": clean_list(
            form.get("interests"), "interests", missing,
            lambda interest: clean_text(interest, "interests", missing, 30),
        ),
        "goal": clean_text(form.get("goal"), "goal", "Add a goal. One short sentence is enough.", 100),
    }


def check_today(cards, form):
    if form.get("experience") not in WHO_YOU_ARE:
        raise ProfileError("Choose what describes you best.", "experience")

    status = form.get("status")
    if status == "looking":
        return {"who": form["experience"], "status_today": "looking for a team", "team_today": None}
    if status not in ("open", "full"):
        raise ProfileError("Choose what you're doing today.", "status")

    team = clean_text(form.get("team"), "team", "Type your team's name.", 30)
    if status == "full":
        return {"who": form["experience"], "status_today": "on a full team", "team_today": team}

    needs = clean_text(form.get("needs"), "needs", "Choose who your team needs.", 24).lower()
    a = "an" if needs[0] in "aeiou" else "a"
    return {
        "who": form["experience"],
        "status_today": f"on a team, missing {a} {needs} teammate",
        "team_today": team,
    }


def check_project(cards, project, my_name):
    """Check one past project."""
    if not isinstance(project, dict):
        raise ProfileError("That project didn't come through. Add it again.", "project-name")

    name = clean_text(project.get("name"), "project-name", "Type the project's name.", 30)
    hackathon = clean_text(project.get("hackathon"), "project-hackathon", "Type which hackathon it was for.", 40)
    # "bay hacks 12" -> "Bay Hacks 12"
    hackathon = next((h["name"] for h in cards["hackathons"] if same(h["name"], hackathon)), hackathon)
    role = clean_text(project.get("role"), "project-role", "Choose what you did on the project.", 24).lower()

    teammates = []
    if project.get("teammates"):  # working alone is fine
        teammates = clean_list(
            project["teammates"], "project-teammates", "Type your teammates' names.",
            lambda mate: clean_name(mate, "project-teammates", "Type your teammates' names."),
        )
        if any(same(mate, my_name) for mate in teammates):
            raise ProfileError("List only the other people. You're already on the project.", "project-teammates")
        teammates = [find_name(cards, mate) or mate for mate in teammates]

    result = project.get("result")
    if result == "won":
        prize = clean_text(project.get("prize"), "project-prize", "Type which prize you won.", 50)
        if prize.lower().startswith("won "):
            prize = prize[4:]
        result = f"Won {prize}"
    elif result not in ("Finalist", "Did not place"):
        raise ProfileError("Choose how the project did.", "project-result")

    return {"name": name, "hackathon": hackathon, "role": role, "teammates": teammates, "result": result}


def check_projects(cards, form):
    projects = form.get("projects") or []
    if not isinstance(projects, list) or len(projects) > MOST_ITEMS:
        raise ProfileError(f"Add {MOST_ITEMS} projects at most.", "project-name")
    cleaned = [check_project(cards, project, str(form.get("name", "")).strip()) for project in projects]
    names = [project["name"].casefold() for project in cleaned]
    if len(set(names)) < len(names):
        raise ProfileError("You've added that project already.", "project-name")
    return {"past_projects": cleaned}


STEPS = {
    "name": check_name,
    "skills": check_skills,
    "about": check_about,
    "today": check_today,
    "projects": check_projects,
}


def check_step(cards, step, form):
    """Check one step. Returns notes to show, like teammates we don't know."""
    cleaned = STEPS[step](cards, form)
    mates = {mate for p in cleaned.get("past_projects", []) for mate in p["teammates"]}
    return {"not_here": sorted(mate for mate in mates if not find_name(cards, mate))}


# ---------- Saving ----------

def _mine(cards, name):
    """Projects this person is on in the deck being edited.

    The graph is rebuilt only after the save, so it does not see these edits yet.
    """
    return [
        project for project in cards["projects"]
        if isinstance(project.get("built_by"), dict) and name in project["built_by"]
    ]


def save_profile(form):
    """Check the whole form, add the person to the graph, and return their profile."""
    with profiles.FILE_LOCK:  # one save at a time, so nobody's card gets lost
        cards = profiles.load_cards()
        answers = {}
        for check in STEPS.values():
            answers.update(check(cards, form))

        name = answers["name"]
        # Someone may have listed this person as a teammate already. Use one spelling.
        for project in cards["projects"]:
            built_by = project.get("built_by")
            if not isinstance(built_by, dict):
                continue
            project["built_by"] = {
                (name if same(builder, name) else builder): role
                for builder, role in built_by.items()
            }
        for project in answers["past_projects"]:
            add_project(cards, name, project)

        mine = _mine(cards, name)
        attended = list(dict.fromkeys(
            project["submitted_to"] for project in mine if project.get("submitted_to")
        ))
        count = len(attended)
        times = "first hackathon" if count == 0 else f"{count} hackathon{'s' if count > 1 else ''}"
        user = {
            "name": name,
            "skills": answers["skills"],
            "interests": answers["interests"],
            "goal": answers["goal"],
            "experience": f"{answers['who']}, {times}",
            "status_today": answers["status_today"],
            "team_today": answers["team_today"],
            "projects": [project["name"] for project in mine],
            "attended": attended,
        }
        cards["users"].append(user)
        write_cards(cards)
        return {**user, "past_projects": profiles.past_projects(cards, name)}


def update_profile(name, form):
    """Change someone's card. Same checks as signing up, but the name stays the same."""
    with profiles.FILE_LOCK:
        cards = profiles.load_cards()
        user = next(
            (record for record in cards["users"] if isinstance(record, dict) and same(record.get("name", ""), name)),
            None,
        )
        if user is None:
            raise ProfileError("We can't find your card anymore. Reload the page and log in again.", "name")
        form = {**form, "name": name}

        keep = form.get("status") == "keep"  # like "not attending", which the form doesn't offer
        today = check_today(cards, {**form, "status": "looking"} if keep else form)
        if keep:
            today.update(status_today=user.get("status_today"), team_today=user.get("team_today"))
        answers = {**check_skills(cards, form), **check_about(cards, form), **check_projects(cards, form)}

        # Take them off projects they removed. Their teammates keep the project.
        leaving = form.get("remove") or []
        if not isinstance(leaving, list):
            raise ProfileError("That didn't come through properly. Try again.", "projects")
        for project in cards["projects"]:
            built_by = project.get("built_by")
            if project["name"] in leaving and isinstance(built_by, dict):
                built_by.pop(name, None)
        cards["projects"] = [p for p in cards["projects"] if isinstance(p.get("built_by"), dict) and p["built_by"]]

        mine = {p["name"].casefold() for p in _mine(cards, name)}
        for project in answers["past_projects"]:
            if project["name"].casefold() in mine:
                raise ProfileError("That project is already on your card.", "project-name")
            add_project(cards, name, project)

        projects = _mine(cards, name)
        attended = list(dict.fromkeys(p["submitted_to"] for p in projects if p.get("submitted_to")))
        count = len(attended)
        record = "first hackathon" if not count else f"{count} hackathon{'' if count == 1 else 's'}"
        user.update(
            skills=answers["skills"], interests=answers["interests"], goal=answers["goal"],
            experience=f"{today['who']}, {record}", status_today=today["status_today"],
            team_today=today["team_today"], projects=[p["name"] for p in projects], attended=attended,
        )
        write_cards(cards)
        return {**user, "past_projects": profiles.past_projects(cards, name), "updated": True}


def add_project(cards, name, project):
    """Join a project that's already in the graph, or add a new one."""
    for known in cards["projects"]:
        if same(known["name"], project["name"]) and same(known["submitted_to"], project["hackathon"]):
            break  # same project: keep what's there and just add the people
    else:
        known = {
            "name": project["name"],
            "submitted_to": project["hackathon"],
            "prompt_answered": "",
            "built_by": {},
            "idea": "",
            "tools": [],
            "result": project["result"],
            "feedback": "",
            "repo": "",
        }
        cards["projects"].append(known)

    known["built_by"][name] = project["role"]
    for mate in project["teammates"]:
        known["built_by"].setdefault(mate, "")  # we don't know their role


def write_cards(cards):
    """Rebuild the graph from the deck the form just edited."""
    try:
        profiles.catalog().rebuild()
    except OSError as exc:
        raise profiles.CardsError("We couldn't save your card.") from exc
    except profiles.GraphError as exc:
        raise profiles.CardsError(str(exc)) from exc
