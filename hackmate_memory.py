"""
HackMate memory: loads the user, hackathon and project cards (fake ones plus
the real people's own cards in people/) into Cognee
and lets you ask questions about them.

    python hackmate_memory.py load               # put all cards into memory (run once)
    python hackmate_memory.py ask "question"     # ask the memory a question
    python hackmate_memory.py reset              # wipe memory and start over

Memory is saved in the ./memory folder, so it is still there after you
close the terminal or restart the computer. Only `reset` deletes it.
"""
import asyncio
import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()  # reads LLM_API_KEY from the .env file
import cognee  # noqa: E402  (import after load_dotenv so cognee sees the key)

from merge_people import merge  # noqa: E402

HERE = Path(__file__).parent
MEMORY_DIR = HERE / "memory"

# Keep Cognee's files next to this script so the team can see them.
cognee.config.system_root_directory(str(MEMORY_DIR / "system"))
cognee.config.data_root_directory(str(MEMORY_DIR / "data"))

# One Cognee dataset per card type.
DATASETS = ["users", "hackathons", "projects"]


def lst(items):
    return ", ".join(items) if items else "none"


# ---------- turn each card into a short paragraph -----------------------------
# Cognee builds its graph from text. Writing names AND ids into every paragraph
# lets it link the same person, project and hackathon across the 3 datasets.

def user_text(u):
    rating = f"{u['rating']} out of 10" if u["rating"] is not None else "not rated yet"
    build = u["build"] or "not known yet"
    links = " ".join(v for v in u.get("links", {}).values() if v)
    return (
        f"User card {u['id']}: {u['name']}. {u['profile'] or 'No profile written yet.'} "
        f"Experience: {u['experience'] or 'not given'}. Skills: {lst(u['skills'])}. "
        f"Interests: {lst(u['interests'])}. Goals: {lst(u['goals'])}. "
        f"Hackathon rating: {rating}. Builder type: {build}."
        + (f" Links: {links}" if links else "")
    )


def hackathon_text(h):
    size = h["event_size"] or "unknown"
    return (
        f"Hackathon card {h['id']}: {h['name']}, held in {h['location'] or 'unknown location'}. "
        f"Theme: {h['theme'] or 'unknown'}. Prompts: {'; '.join(h['prompts']) or 'unknown'}. Participants: {size}."
    )


def project_text(p, users, hackathons):
    team = [f"{users[c]['name']} ({c})" for c in p["collaborators"]]
    who = "a solo builder" if len(team) <= 1 else ", ".join(team)
    h = hackathons.get(p.get("hackathon_id"))
    where = f" at {h['name']} ({h['id']})" if h else ""
    return (
        f"Project card {p['id']}: {p['name']}, built{where} by {who}. "
        f"Idea: {p['idea']} Prompt answered: {p['prompt_answered'] or 'unknown'}. "
        f"Tools: {lst(p['tools'])}. Result: {p['result'] or 'unknown'}. "
        + (f"Teammates on this project: {', '.join(team)}. " if len(team) > 1 else "")
        + (f"Code: {p['github_url']}" if p["github_url"] else "")
    )


# ---------- commands ----------------------------------------------------------

async def load():
    # fake cards + the real people's own cards from people/
    users, hackathons, projects = merge()
    users = {u["id"]: u for u in users}
    hackathons = {h["id"]: h for h in hackathons}

    texts = {
        "users": [user_text(u) for u in users.values()],
        "hackathons": [hackathon_text(h) for h in hackathons.values()],
        "projects": [project_text(p, users, hackathons) for p in projects],
    }
    for name in DATASETS:
        print(f"Remembering {len(texts[name])} {name} cards... (this calls the LLM, give it a minute)")
        await cognee.remember(texts[name], dataset_name=name, node_set=[name])
    print("Done. Memory is saved in", MEMORY_DIR)


async def ask(question):
    answers = await cognee.recall(question, datasets=DATASETS)
    for a in answers if isinstance(answers, list) else [answers]:
        print(a)


async def reset():
    await cognee.prune.prune_data()
    await cognee.prune.prune_system(metadata=True)
    print("Memory wiped. Run `python hackmate_memory.py load` to load it again.")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "load":
        asyncio.run(load())
    elif cmd == "ask" and len(sys.argv) > 2:
        asyncio.run(ask(" ".join(sys.argv[2:])))
    elif cmd == "reset":
        asyncio.run(reset())
    else:
        print(__doc__)
