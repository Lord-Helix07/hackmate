"""
Merges the real people's cards (people/*.json) with the fake data (data/*.json).

    python merge_people.py      # prints a summary so you can check it

hackmate_memory.py load calls merge() itself, so you don't have to run this
before loading. Run it to see who has filled in their card.
"""
import json
from pathlib import Path

HERE = Path(__file__).parent
DATA = HERE / "data"
PEOPLE = HERE / "people"


def _read(name):
    return json.loads((DATA / f"{name}.json").read_text())


def merge():
    """Returns (users, hackathons, projects) with the real people added."""
    users, hackathons, projects = _read("users"), _read("hackathons"), _read("projects")
    cards = [json.loads(f.read_text()) for f in sorted(PEOPLE.glob("*.json"))]

    by_name = {u["name"].lower(): u["id"] for u in users}
    by_name.update({c["name"].lower(): c["id"] for c in cards})
    all_ids = set(by_name.values())
    hack_by_name = {h["name"].lower(): h["id"] for h in hackathons}

    def teammate_id(t):
        t = t.strip()
        return t if t in all_ids else by_name.get(t.lower())

    for c in cards:
        done = [p for p in c.get("past_projects", []) if p.get("name", "").strip()]
        users.append({
            "id": c["id"],
            "name": c["name"],
            "profile": c.get("profile", ""),
            "rating": None,   # worked out later by the app
            "goals": c.get("goals", []),
            "skills": c.get("skills", []),
            "build": None,    # worked out later by the app
            "interests": c.get("interests", []),
            "experience": c.get("experience", ""),
            "links": c.get("links", {}),   # EXTRA field: real people's own links
        })
        for n, p in enumerate(done, start=1):
            hid = None
            hname = p.get("hackathon_name", "").strip()
            if hname:
                hid = hack_by_name.get(hname.lower())
                if not hid:
                    hid = f"h{len(hackathons) + 1:02d}"
                    hack_by_name[hname.lower()] = hid
                    hackathons.append({
                        "id": hid, "name": hname,
                        "theme": p.get("hackathon_theme", ""),
                        "location": p.get("hackathon_location", ""),
                        "prompts": [p["prompt_answered"]] if p.get("prompt_answered") else [],
                        "event_size": 0,
                    })
            team = [c["id"]] + [i for i in map(teammate_id, p.get("teammates", [])) if i and i != c["id"]]
            projects.append({
                "id": f"{c['id']}p{n}",
                "name": p["name"],
                "idea": p.get("idea", ""),
                "github_url": p.get("github_url", ""),
                "tools": p.get("tools", []),
                "result": p.get("result", ""),
                "prompt_answered": p.get("prompt_answered", ""),
                "collaborators": team,
                "hackathon_id": hid,
            })
    return users, hackathons, projects


if __name__ == "__main__":
    users, hackathons, projects = merge()
    print(f"{len(users)} users, {len(hackathons)} hackathons, {len(projects)} projects after merging\n")
    for f in sorted(PEOPLE.glob("*.json")):
        c = json.loads(f.read_text())
        filled = bool(c.get("profile") or c.get("skills"))
        nproj = len([p for p in c.get("past_projects", []) if p.get("name", "").strip()])
        print(f"  {c['id']} {c['name']:<24} {'filled in' if filled else 'NOT filled in yet'}, {nproj} projects")
