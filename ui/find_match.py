"""Finds teammates from the knowledge graph.

The people are the stored cards, not the sample deck in ui_data/cards.json.
The ranking is the deterministic recommender: skills, a missing team role,
and shared interests. It does not call a model. The swipe page sorts these
people by name and only reveals the scores after someone finishes choosing.
"""

import sys
from pathlib import Path

from .profiles import find_path, find_user, load_cards, teammates_of

_AGENTS = Path(__file__).resolve().parents[2] / "AgenticAI2"
if not (_AGENTS / "hackmate" / "recommend.py").is_file():
    raise RuntimeError(
        "The friend recommender is missing. Expected it at "
        f"{_AGENTS / 'hackmate' / 'recommend.py'}."
    )
if str(_AGENTS) not in sys.path:
    sys.path.insert(0, str(_AGENTS))

from hackmate.recommend import recommend_friends


def find_match(user, request):
    """Every other stored person, best score first."""
    cards = load_cards()
    me = find_user(cards, user)
    if me is None:
        return []

    people = []
    seen = set()
    for record in cards.get("users") or []:
        if not isinstance(record, dict):
            continue
        person = find_user(cards, record.get("name"))
        if person is None:
            continue
        key = person["name"].casefold()
        if key == me["name"].casefold() or key in seen:
            continue
        seen.add(key)
        people.append(person)

    paths = {person["name"]: find_path(cards, me["name"], person["name"]) for person in people}
    ranked = recommend_friends(
        me,
        people,
        request=request or "",
        teammates=set(teammates_of(cards, me["name"])),
        paths=paths,
    )
    return [
        {
            "name": item["name"],
            "score": item["score"],
            "reasons": item["reasons"],
            "message": item["message"],
            "path": paths.get(item["name"], []),
        }
        for item in ranked
    ]
