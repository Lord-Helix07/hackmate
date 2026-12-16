"""Saves people to Cognee when they sign up or change their card, so it lasts
through a restart.

The website calls this in the background right after someone saves their card.
If it fails, their card still works and the error shows in the terminal.
"""

from datetime import datetime

from . import memory_store, profiles


async def remember_profile(profile):
    name = profile["name"]
    cards = profiles.load_cards()
    projects = profiles.projects_of(cards, name)

    parts = []
    if profile.get("updated"):
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        parts.append(f"Update from {now}. This replaces everything older about {name}.")
    parts.append(memory_store.people_text([profile]))
    if projects:
        parts.append(memory_store.projects_text(projects))
    parts.append(memory_store.checkin_text([profile], cards["today"]["name"]))

    await memory_store.save(["\n\n".join(parts)])
    print(f"Saved {name} to Cognee.")
