"""Choose a build and save the rating for the person who clicked Analyze.

Basic Stats is scored from the stored cards. The build comes from the Hacker
Profile classifier. Code Quality and Growth stay as already saved, because
those come from the repositories. The rating is then written onto the card.
"""

import sys
from pathlib import Path

from . import profiles

_AGENTS = Path(__file__).resolve().parents[2] / "AgenticAI2"
if str(_AGENTS) not in sys.path:
    sys.path.insert(0, str(_AGENTS))

from hackmate.agents.basic_stats.agent import run_basic_stats
from hackmate.agents.hacker_profile.agent import run_hacker_profile
from hackmate.agents.hacker_profile.descriptions import BUILD_DESCRIPTIONS
from hackmate.cognee_memory import feed_from_deck
from hackmate.rating import hackmate_rating


class AnalyzeError(Exception):
    """Analyze could not fill the card. The message is safe to show."""


def analyze_card(name):
    """Update this person's build and rating. Returns a note when the build is still empty."""
    with profiles.FILE_LOCK:
        cards = profiles.load_cards()
        person = profiles.find_user(cards, name)
        if person is None:
            raise AnalyzeError("We can't find your card anymore. Reload the page and log in again.")
        stored = _stored_user(cards, person["name"])
        if stored is None:
            raise AnalyzeError("We can't find your card anymore. Reload the page and log in again.")

        fed = feed_from_deck(cards, person["name"])
        basic, completed = _basic_stats(fed, stored)
        build, build_problem = _choose_build(fed)
        if build:
            stored["build"] = build
        if isinstance(basic, (int, float)):
            stored["basic_stats_score"] = basic
        if isinstance(completed, int):
            stored["hackathons_completed"] = completed

        rating = hackmate_rating(
            basic_stats=basic,
            code_quality=stored.get("code_quality_score"),
            growth=stored.get("growth_score") if stored.get("growth_score") is not None else 50,
            hackathons=completed if isinstance(completed, int) else stored.get("hackathons_completed"),
        )
        if rating is None and not build:
            detail = build_problem or "Analyze could not read enough of your projects."
            raise AnalyzeError(detail)
        if rating is not None:
            stored["rating"] = rating
        try:
            profiles.catalog().rebuild()
        except OSError as exc:
            raise AnalyzeError("We couldn't save your rating.") from exc
        except profiles.GraphError as exc:
            raise AnalyzeError(str(exc)) from exc
        return build_problem if not build else None


def _stored_user(cards, name):
    folded = name.casefold()
    return next(
        (
            record for record in cards.get("users") or []
            if isinstance(record, dict) and str(record.get("name") or "").casefold() == folded
        ),
        None,
    )


def _basic_stats(fed, stored):
    if fed.basic_stats_input is None:
        return stored.get("basic_stats_score"), stored.get("hackathons_completed")
    scored = run_basic_stats(fed.basic_stats_input)
    completed = scored.details.completed_projects if scored.details is not None else None
    return scored.basic_stats_score, completed


def _choose_build(fed):
    if fed.hacker_profile_input is None:
        return None, "Add a project with an idea before choosing a build."
    chosen = run_hacker_profile(fed.hacker_profile_input)
    build = chosen.get("build") if isinstance(chosen, dict) else None
    if isinstance(build, str) and build in BUILD_DESCRIPTIONS:
        return build, None
    errors = chosen.get("validation_errors") if isinstance(chosen, dict) else None
    if isinstance(errors, list) and errors:
        return None, str(errors[0])
    return None, "Analyze could not choose a build from these projects."
