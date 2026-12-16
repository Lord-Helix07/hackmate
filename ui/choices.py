"""Saves what people decide: who they said yes or no to, and who they messaged.

It goes in ui_data/choices.json, apart from cards.json, so a busy day of swiping
can never damage the cards. The file changes after every swipe and looks like this:
    {"Sam": {"request": "a frontend teammate", "yes": ["Priya"], "no": ["Leo"],
             "messaged": ["Priya"], "updated": "2026-12-15T15:40:12"}}
"""

import json
import os
import pathlib
from datetime import datetime

from . import profiles

CHOICES_FILE = pathlib.Path(__file__).parent.parent / "ui_data" / "choices.json"


class ChoicesError(Exception):
    """The choices can't be saved. The message is safe to show on the page."""


def load():
    try:
        with profiles.FILE_LOCK:
            saved = json.loads(CHOICES_FILE.read_text(encoding="utf-8"))
        return saved if isinstance(saved, dict) else {}
    except (FileNotFoundError, ValueError):
        return {}  # nobody has swiped yet


def messaged_by(name):
    mine = load().get(name)
    return mine.get("messaged", []) if isinstance(mine, dict) else []


def save(cards, name, form):
    """Replace this person's yes and no lists, and add to who they've messaged."""
    real = {user["name"] for user in cards["users"]} - {name}

    def names(key):
        given = form.get(key) or []
        if not isinstance(given, list) or any(person not in real for person in given if isinstance(person, str)):
            raise ChoicesError("One of those people isn't in HackMate.")
        return list(dict.fromkeys(person for person in given if isinstance(person, str)))

    yes, no, new = names("yes"), names("no"), names("messaged")
    with profiles.FILE_LOCK:
        everyone = load()
        everyone[name] = {
            "request": str(form.get("request") or "")[:200],
            "yes": yes,
            "no": no,
            "messaged": list(dict.fromkeys(messaged_by(name) + new)),
            "updated": datetime.now().isoformat(timespec="seconds"),
        }
        # Write a new file, then swap it in, so a crash can't leave half a file.
        new_file = CHOICES_FILE.with_suffix(".tmp")
        new_file.write_text(json.dumps(everyone, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
        os.replace(new_file, CHOICES_FILE)
    return everyone[name]
