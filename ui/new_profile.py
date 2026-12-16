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


def optional_text(value, field, longest):
    """A box the person may leave empty."""
    if not isinstance(value, str) or not value.strip():
        return ""
    return clean_text(value, field, "Type that again.", longest)


def optional_list(value, field, longest):
    """A comma list the person may leave empty."""
    if not isinstance(value, str) or not value.strip():
        if isinstance(value, list) and value:
            return clean_list(value, field, "Type that again.", lambda item: clean_text(item, field, "Type that again.", longest))
        return []
    return clean_list(value, field, "Type that again.", lambda item: clean_text(item, field, "Type that again.", longest))


def optional_url(value, field):
    """A link the person may leave empty. A missing https:// is added."""
    text = optional_text(value, field, 200)
    if not text:
        return ""
    if any(character.isspace() for character in text) or "." not in text:
        raise ProfileError("Paste a full link, like https://github.com/name.", field)
    if not text.startswith(("http://", "https://")):
        text = "https://" + text
    return text


def optional_count(value, field):
    """A number of people, or nothing if the box is empty."""
    if value is None or value == "":
        return None
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return None
        if not text.isdigit():
            raise ProfileError("Use a whole number of people.", field)
        value = int(text)
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0 or value > 100000:
        raise ProfileError("Use a whole number of people.", field)
    return value


def _links(github, linkedin):
    links = {}
    if github:
        links["github"] = github
    if linkedin:
        links["linkedin"] = linkedin
    return links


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
    goal_missing = "Add a goal. One short phrase is enough."
    goals = clean_list(
        form.get("goal"), "goal", goal_missing,
        lambda goal: clean_text(goal, "goal", goal_missing, 60),
    )
    return {
        "interests": clean_list(
            form.get("interests"), "interests", missing,
            lambda interest: clean_text(interest, "interests", missing, 30),
        ),
        "goals": goals,
        "goal": ", ".join(goals),
        "profile": optional_text(form.get("profile"), "profile", 500),
        "experience_line": optional_text(form.get("experience"), "experience", 400),
        "github": optional_url(form.get("github"), "github"),
        "linkedin": optional_url(form.get("linkedin"), "linkedin"),
    }


def check_today(cards, form, require_who=False):
    who = form.get("who")
    if who in (None, ""):
        if require_who:
            raise ProfileError("Choose what describes you best.", "who")
        who = None
    elif who not in WHO_YOU_ARE:
        raise ProfileError("Choose what describes you best.", "who")

    status = form.get("status")
    if status == "looking":
        return {"who": who, "status_today": "looking for a team", "team_today": None}
    if status not in ("open", "full"):
        raise ProfileError("Choose what you're doing today.", "status")

    team = clean_text(form.get("team"), "team", "Type your team's name.", 30)
    if status == "full":
        return {"who": who, "status_today": "on a full team", "team_today": team}

    needs = clean_text(form.get("needs"), "needs", "Choose who your team needs.", 24).lower()
    a = "an" if needs[0] in "aeiou" else "a"
    return {
        "who": who,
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

    return {
        "name": name,
        "hackathon": hackathon,
        "role": role,
        "teammates": teammates,
        "result": result,
        "idea": optional_text(project.get("idea"), "project-idea", 200),
        "repo": optional_url(project.get("repo"), "project-repo"),
        "tools": optional_list(project.get("tools"), "project-tools", 24),
        "prompt": optional_text(project.get("prompt"), "project-prompt", 120),
        "theme": optional_text(project.get("theme"), "project-theme", 60),
        "location": optional_text(project.get("location"), "project-location", 60),
        "prompts": optional_list(project.get("prompts"), "project-prompts", 80),
        "event_size": optional_count(project.get("event_size"), "project-event-size"),
        "event_type": optional_text(project.get("event_type"), "project-event-type", 24).lower(),
    }


def check_projects(cards, form):
    projects = form.get("projects") or []
    if not isinstance(projects, list) or len(projects) > MOST_ITEMS:
        raise ProfileError(f"Add {MOST_ITEMS} projects at most.", "project-name")
    cleaned = [check_project(cards, project, str(form.get("name", "")).strip()) for project in projects]
    names = [project["name"].casefold() for project in cleaned]
    if len(set(names)) < len(names):
        raise ProfileError("You've added that project already.", "project-name")
    return {"past_projects": cleaned}


def check_today_step(cards, form):
    """The create-card step, which asks which description fits."""
    return check_today(cards, form, require_who=True)


STEPS = {
    "name": check_name,
    "skills": check_skills,
    "about": check_about,
    "today": check_today_step,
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
        user = {
            "name": name,
            "skills": answers["skills"],
            "interests": answers["interests"],
            "goal": answers["goal"],
            "goals": answers["goals"],
            "profile": answers["profile"],
            "links": _links(answers["github"], answers["linkedin"]),
            "experience": _experience(answers, count),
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
        user.update(
            skills=answers["skills"],
            interests=answers["interests"],
            goal=answers["goal"],
            goals=answers["goals"],
            profile=answers["profile"],
            links=_links(answers["github"], answers["linkedin"]),
            experience=answers["experience_line"],
            status_today=today["status_today"],
            team_today=today["team_today"],
            projects=[p["name"] for p in projects],
            attended=attended,
        )
        write_cards(cards)
        return {**user, "past_projects": profiles.past_projects(cards, name), "updated": True}


def _experience(answers, count):
    """The line they typed, or a short one from the description they picked."""
    if answers.get("experience_line"):
        return answers["experience_line"]
    who = answers.get("who")
    if not who:
        return ""
    times = "first hackathon" if count == 0 else f"{count} hackathon{'s' if count > 1 else ''}"
    return f"{who}, {times}"


def _fill_blank(record, key, value):
    """Write a source field only when the card doesn't already have one."""
    if value in (None, "", []):
        return
    current = record.get(key)
    if current in (None, "", []):
        record[key] = value


def _card_id(prefix, name, rows):
    slug = "".join(character.lower() if character.isalnum() else "-" for character in name).strip("-")
    slug = "-".join(part for part in slug.split("-") if part) or "item"
    taken = {row.get("id") for row in rows if isinstance(row, dict)}
    candidate = f"{prefix}-{slug}"
    number = 2
    while candidate in taken:
        candidate = f"{prefix}-{slug}-{number}"
        number += 1
    return candidate


def _log_hackathon(cards, project):
    """Add the hackathon this project was built for, or fill the blanks on one that exists."""
    for known in cards["hackathons"]:
        if isinstance(known, dict) and same(str(known.get("name") or ""), project["hackathon"]):
            break
    else:
        known = {
            "id": _card_id("h", project["hackathon"], cards["hackathons"]),
            "name": project["hackathon"],
            "theme": project["theme"],
            "location": project["location"],
            "prompts": project["prompts"],
            "event_type": project["event_type"],
        }
        if project["event_size"]:
            known["event_size"] = project["event_size"]
            known["size"] = project["event_size"]
        cards["hackathons"].append(known)
        return
    _fill_blank(known, "theme", project["theme"])
    _fill_blank(known, "location", project["location"])
    _fill_blank(known, "prompts", project["prompts"])
    _fill_blank(known, "event_type", project["event_type"])
    if project["event_size"] and not known.get("event_size") and not known.get("size"):
        known["event_size"] = project["event_size"]
        known["size"] = project["event_size"]


def add_project(cards, name, project):
    """Join a project that's already in the graph, or add a new one."""
    for known in cards["projects"]:
        if same(known["name"], project["name"]) and same(known.get("submitted_to", ""), project["hackathon"]):
            _fill_blank(known, "idea", project["idea"])
            _fill_blank(known, "tools", project["tools"])
            _fill_blank(known, "prompt_answered", project["prompt"])
            _fill_blank(known, "result", project["result"])
            _fill_blank(known, "github_url", project["repo"])
            break
    else:
        known = {
            "name": project["name"],
            "submitted_to": project["hackathon"],
            "prompt_answered": project["prompt"],
            "built_by": {},
            "idea": project["idea"],
            "tools": project["tools"],
            "result": project["result"],
            "feedback": "",
            "github_url": project["repo"],
        }
        cards["projects"].append(known)

    if not isinstance(known.get("built_by"), dict):
        known["built_by"] = {}
    known["built_by"][name] = project["role"]
    for mate in project["teammates"]:
        known["built_by"].setdefault(mate, "")  # we don't know their role
    _log_hackathon(cards, project)


def write_cards(cards):
    """Rebuild the graph from the deck the form just edited."""
    try:
        profiles.catalog().rebuild()
    except OSError as exc:
        raise profiles.CardsError("We couldn't save your card.") from exc
    except profiles.GraphError as exc:
        raise profiles.CardsError(str(exc)) from exc
