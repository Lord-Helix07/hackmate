"""Saves each new person to Cognee, so they can be matched, even after a restart.

The website calls this in the background right after someone creates a card.
If it fails, their card still works and the error shows in the terminal.
"""

from . import memory_store, profiles


async def remember_profile(profile):
    texts = [memory_store.people_text([profile])]

    cards = profiles.load_cards()
    projects = profiles.projects_of(cards, profile["name"])
    if projects:
        texts.append(memory_store.projects_text(projects))
    texts.append(memory_store.checkin_text([profile], cards["today"]["name"]))

    await memory_store.save(texts)
    print(f"Saved {profile['name']} to Cognee.")
