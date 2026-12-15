"""
Generates FAKE hackathon data for HackMate.
Every person, hackathon, team and project here is invented. No real people.

Run:  python generate_data.py
Out:  data/users.json, data/hackathons.json, data/projects.json

The random seed is fixed, so everyone on the team gets the same data.
"""
import json
import random
from pathlib import Path

random.seed(1215)
OUT = Path(__file__).parent / "data"
OUT.mkdir(exist_ok=True)

# ---------------------------------------------------------------- people
# (name, home city, school_or_job, level, main role, skills, interests)
PEOPLE = [
    ("Maya Okafor", "San Francisco", "UC Berkeley, CS junior", "advanced", "backend", ["Python", "FastAPI", "PostgreSQL", "Docker"], ["health tech", "agents"]),
    ("Leo Tran", "San Jose", "SJSU, design student", "intermediate", "design", ["Figma", "UX research", "Tailwind"], ["education", "accessibility"]),
    ("Priya Raman", "Oakland", "Data analyst at a logistics startup", "advanced", "ml", ["Python", "PyTorch", "LangChain", "pandas"], ["climate", "agents"]),
    ("Sam Kowalski", "San Francisco", "Self-taught frontend dev", "intermediate", "frontend", ["React", "TypeScript", "Next.js"], ["fintech", "games"]),
    ("Aisha Bello", "Berkeley", "UC Berkeley, EECS senior", "advanced", "fullstack", ["React", "Node.js", "MongoDB", "AWS"], ["civic tech", "health tech"]),
    ("Diego Alvarez", "Palo Alto", "Stanford, MS in CS", "advanced", "ml", ["Python", "RAG", "vector databases", "OpenAI API"], ["agents", "developer tools"]),
    ("Hana Sato", "San Francisco", "Product manager at a SaaS company", "intermediate", "pm", ["pitching", "user interviews", "Notion", "Figma"], ["education", "productivity"]),
    ("Marcus Reed", "Oakland", "Bootcamp grad, junior dev", "beginner", "frontend", ["HTML", "CSS", "JavaScript"], ["music", "social good"]),
    ("Elena Petrova", "Mountain View", "ML engineer", "advanced", "ml", ["Python", "PyTorch", "Hugging Face", "MLOps"], ["health tech", "computer vision"]),
    ("Kofi Mensah", "San Jose", "SJSU, computer engineering", "intermediate", "hardware", ["Arduino", "C++", "Raspberry Pi", "Python"], ["IoT", "climate"]),
    ("Zoe Chen", "San Francisco", "Freelance UI designer", "advanced", "design", ["Figma", "brand design", "motion design"], ["fintech", "consumer apps"]),
    ("Raj Patel", "Fremont", "Backend engineer at a fintech", "advanced", "backend", ["Go", "PostgreSQL", "Kafka", "Kubernetes"], ["fintech", "developer tools"]),
    ("Nina Rossi", "San Francisco", "City College of SF, first year", "beginner", "design", ["Canva", "Figma basics"], ["education", "social good"]),
    ("Omar Haddad", "Berkeley", "UC Berkeley, data science", "intermediate", "data", ["SQL", "pandas", "Streamlit", "Tableau"], ["civic tech", "climate"]),
    ("Grace Kim", "Palo Alto", "Stanford, HCI PhD student", "advanced", "design", ["UX research", "prototyping", "React"], ["accessibility", "health tech"]),
    ("Tomás Silva", "Oakland", "DevOps engineer", "advanced", "backend", ["AWS", "Terraform", "Python", "CI/CD"], ["developer tools", "security"]),
    ("Ivy Nguyen", "San Jose", "High school senior", "beginner", "frontend", ["Python", "HTML", "Scratch"], ["games", "education"]),
    ("Ben Carter", "San Francisco", "Founder, between startups", "intermediate", "pm", ["pitching", "sales", "no-code tools"], ["fintech", "productivity"]),
    ("Fatima Zahra", "Fremont", "SJSU, software engineering", "intermediate", "fullstack", ["Vue", "Flask", "SQLite", "Python"], ["social good", "education"]),
    ("Lucas Meyer", "Mountain View", "Mobile developer", "advanced", "mobile", ["Swift", "Kotlin", "Flutter", "Firebase"], ["health tech", "consumer apps"]),
    ("Sofia Moreno", "San Francisco", "Security engineer", "advanced", "security", ["Python", "threat modeling", "Snyk", "OAuth"], ["security", "developer tools"]),
    ("Jamal Wright", "Oakland", "Community college, CS", "beginner", "backend", ["Python", "Flask"], ["civic tech", "music"]),
    ("Mei Lin", "San Francisco", "Data scientist", "advanced", "data", ["Python", "SQL", "scikit-learn", "dbt"], ["climate", "fintech"]),
    ("Arjun Iyer", "Sunnyvale", "Santa Clara Univ, CS sophomore", "intermediate", "ml", ["Python", "OpenAI API", "prompt engineering", "Streamlit"], ["agents", "education"]),
    ("Chloe Dubois", "San Francisco", "Content designer", "intermediate", "pm", ["copywriting", "demo videos", "user interviews"], ["social good", "consumer apps"]),
    ("Noah Feldman", "Berkeley", "UC Berkeley, math + CS", "advanced", "fullstack", ["TypeScript", "Next.js", "Supabase", "Python"], ["agents", "productivity"]),
    ("Yuki Tanaka", "San Jose", "Hardware hobbyist, retail job", "beginner", "hardware", ["Arduino", "3D printing"], ["IoT", "games"]),
    ("Carmen Ortiz", "Oakland", "Nonprofit program coordinator", "beginner", "pm", ["project planning", "public speaking"], ["civic tech", "social good"]),
]

ROLE_LABEL = {
    "backend": "backend developer", "frontend": "frontend developer", "fullstack": "full-stack developer",
    "ml": "ML / AI engineer", "design": "designer", "pm": "product / pitch lead", "data": "data person",
    "hardware": "hardware hacker", "mobile": "mobile developer", "security": "security engineer",
}
# What each role usually wants on a team (used for "looking_for")
COMPLEMENTS = {
    "backend": ["frontend", "design"], "frontend": ["backend", "ml"], "fullstack": ["design", "ml"],
    "ml": ["frontend", "pm"], "design": ["fullstack", "backend"], "pm": ["fullstack", "ml"],
    "data": ["frontend", "pm"], "hardware": ["backend", "design"], "mobile": ["backend", "design"],
    "security": ["frontend", "pm"],
}

users = []
for i, (name, city, school, level, role, skills, interests) in enumerate(PEOPLE, start=1):
    users.append({
        "user_id": f"u{i:02d}",
        "name": name,
        "handle": name.split()[0].lower() + str(random.randint(10, 99)),
        "city": city,
        "school_or_job": school,
        "experience_level": level,
        "primary_role": role,
        "skills": skills,
        "interests": interests,
        "looking_for_roles": COMPLEMENTS[role],
        "availability": random.choice(["in-person only", "in-person or virtual", "virtual only"]),
        # filled in below from projects:
        "hackathons_attended": [],
        "projects": [],
        "past_teammates": [],
        "best_placement": None,
    })
U = {u["user_id"]: u for u in users}

# ---------------------------------------------------------------- hackathons
HACKATHONS = [
    ("Bay Builders Hack", "2025-02-08", "San Francisco", "in-person", "Open innovation", ["Health", "Education", "Open"]),
    ("Golden Gate AI Jam", "2025-03-22", "San Francisco", "in-person", "Generative AI apps", ["Agents", "Creative AI"]),
    ("ClimateCode Weekend", "2025-04-26", "Oakland", "in-person", "Climate and sustainability", ["Energy", "Food", "Data"]),
    ("Campus Hacks Berkeley", "2025-05-10", "Berkeley", "in-person", "Student projects", ["Beginner", "Social Good", "Open"]),
    ("FinFuture Virtual", "2025-06-14", "online", "virtual", "Fintech", ["Payments", "Personal Finance"]),
    ("Silicon Valley Hardware Hack", "2025-07-19", "San Jose", "in-person", "Hardware and IoT", ["IoT", "Robotics"]),
    ("CivicTech Sprint", "2025-08-23", "Oakland", "in-person", "Government and community", ["Transit", "Housing", "Open Data"]),
    ("DevTools Day", "2025-09-27", "Palo Alto", "in-person", "Developer tools", ["Security", "Productivity"]),
    ("HealthHack SF", "2025-10-18", "San Francisco", "in-person", "Health tech", ["Patient tools", "Mental health"]),
    ("Agents Assemble", "2025-11-15", "San Francisco", "in-person", "Agentic AI", ["Memory", "Multi-agent", "Tools"]),
]

hackathons = []
for i, (name, date, city, fmt, theme, tracks) in enumerate(HACKATHONS, start=1):
    hackathons.append({
        "hackathon_id": f"h{i:02d}",
        "name": name,
        "date": date,
        "city": city,
        "format": fmt,
        "theme": theme,
        "tracks": tracks,
        "num_participants": random.choice([60, 80, 120, 150, 200, 300]),
        "teams": [],        # filled in below: project ids
        "winners": [],      # filled in below: project ids with 1st/2nd/3rd
    })
H = {h["hackathon_id"]: h for h in hackathons}

# ---------------------------------------------------------------- teams + projects
# Hand-planted patterns so graph matching has something real to find:
#  * "power duos" that keep placing well together: u01+u02 (Maya, Leo), u06+u26 (Diego, Noah), u05+u15 (Aisha, Grace)
#  * someone with 4 hackathons who never placed above finalist: u13
#  * a few beginners who have never attended (u17, u27, u28 have no history)
# Each entry: hackathon -> list of (members, track, placement)
TEAMS = {
    "h01": [(["u01", "u02", "u07"], "Health", 1), (["u04", "u11", "u18"], "Open", None), (["u08", "u13"], "Education", None), (["u05", "u15"], "Health", 3)],
    "h02": [(["u06", "u26", "u11"], "Agents", 1), (["u03", "u04"], "Creative AI", 2), (["u24", "u25", "u08"], "Agents", None), (["u09", "u20"], "Creative AI", None)],
    "h03": [(["u03", "u14", "u23"], "Data", 1), (["u10", "u02"], "Energy", None), (["u05", "u22", "u13"], "Food", "finalist")],
    "h04": [(["u05", "u15", "u19"], "Social Good", 1), (["u08", "u22", "u25"], "Beginner", 2), (["u14", "u24"], "Open", None), (["u13", "u19"], "Beginner", None)],
    "h05": [(["u12", "u11", "u18"], "Payments", 1), (["u23", "u04"], "Personal Finance", 2), (["u26", "u07"], "Personal Finance", None)],
    "h06": [(["u10", "u16", "u02"], "IoT", 1), (["u20", "u09"], "Robotics", None), (["u22", "u19"], "IoT", "finalist")],
    "h07": [(["u14", "u05", "u25"], "Transit", 2), (["u15", "u01"], "Housing", 1), (["u22", "u08", "u13"], "Open Data", None)],
    "h08": [(["u21", "u16", "u04"], "Security", 1), (["u12", "u06"], "Productivity", 3), (["u26", "u24"], "Productivity", None)],
    "h09": [(["u01", "u02", "u09"], "Patient tools", 1), (["u20", "u15"], "Mental health", 2), (["u25", "u19", "u07"], "Mental health", None)],
    "h10": [(["u06", "u26", "u14"], "Memory", 1), (["u03", "u24", "u11"], "Multi-agent", 3), (["u21", "u12"], "Tools", "finalist"), (["u18", "u23"], "Tools", None)],
}

IDEAS = {
    "Health": [("MedMinder", "a voice reminder app for seniors who take many medicines"), ("AllergyAlert", "scans menus and flags dishes with your allergens")],
    "Patient tools": [("ClinicQueue", "texts patients a live wait time so they can wait at home"), ("CareNotes", "turns doctor visit audio into plain-language notes")],
    "Mental health": [("MoodPal", "a journaling buddy that spots stress patterns"), ("CalmCommute", "short breathing exercises timed to your bus ride")],
    "Open": [("SnapSplit", "split a group bill from a photo of the receipt"), ("LostAndFound", "a campus lost-and-found board with photo search")],
    "Education": [("StudyBuddy", "matches students by class to form study groups")],
    "Agents": [("InboxZero Agent", "an agent that triages email and drafts replies"), ("TripPlanner AI", "an agent that books a full weekend trip under budget")],
    "Creative AI": [("StoryLoom", "turns kids' drawings into illustrated stories"), ("BeatBot", "generates backing tracks from a hummed melody")],
    "Data": [("GridWatch", "predicts neighborhood power outages from weather data")],
    "Energy": [("SolarScout", "estimates rooftop solar savings from a street address")],
    "Food": [("FridgeRescue", "suggests recipes for food that is about to expire")],
    "Social Good": [("ShelterMap", "a live map of open shelter beds")],
    "Beginner": [("HabitHero", "a pixel-art habit tracker"), ("PetMatch", "swipe to find adoptable pets nearby")],
    "Payments": [("TipJar", "instant tips for street musicians by QR code")],
    "Personal Finance": [("BudgetBuddy", "a chat coach that explains where your money went"), ("RentReady", "helps renters build a credit history")],
    "IoT": [("PlantPulse", "a soil sensor that texts you when to water"), ("DoorDash-less", "a smart mailbox that detects package theft")],
    "Robotics": [("SortBot", "a small arm that sorts recycling by camera")],
    "Transit": [("BusBuddy", "predicts late buses from rider reports")],
    "Housing": [("FairRent", "compares rent to neighborhood averages")],
    "Open Data": [("Pothole Patrol", "maps potholes from dashcam clips")],
    "Security": [("LeakLens", "scans repos for leaked secrets before you push")],
    "Productivity": [("StandupBot", "writes the daily standup from your commits"), ("FocusFence", "blocks distracting tabs during deep work")],
    "Memory": [("RecallRoom", "a team assistant that remembers every past decision")],
    "Multi-agent": [("DebateClub", "two agents argue both sides so you can decide")],
    "Tools": [("API Sherpa", "an agent that reads API docs and writes the client code"), ("TestTwin", "an agent that writes tests from bug reports")],
}
used_names = set()

def pick_idea(track):
    for name, desc in IDEAS[track]:
        if name not in used_names:
            used_names.add(name)
            return name, desc
    raise ValueError(f"Out of ideas for track {track}")

def stack_for(members):
    skills = []
    for m in members:
        skills += U[m]["skills"][:2]
    return sorted(set(skills))

projects = []
pid = 0
for hid, teams in TEAMS.items():
    for members, track, placement in teams:
        pid += 1
        proj_id = f"p{pid:02d}"
        name, desc = pick_idea(track)
        project = {
            "project_id": proj_id,
            "name": name,
            "team_name": f"Team {name}",
            "hackathon_id": hid,
            "track": track,
            "member_ids": members,
            "member_roles": {m: U[m]["primary_role"] for m in members},
            "tagline": desc,
            "tech_stack": stack_for(members),
            "placement": placement,   # 1, 2, 3, "finalist" or None
            "repo_url": f"https://example.com/fake-repos/{name.lower().replace(' ', '-')}",
        }
        projects.append(project)
        H[hid]["teams"].append(proj_id)
        if placement in (1, 2, 3):
            H[hid]["winners"].append(proj_id)
        for m in members:
            u = U[m]
            if hid not in u["hackathons_attended"]:
                u["hackathons_attended"].append(hid)
            u["projects"].append(proj_id)
            for other in members:
                if other != m and other not in u["past_teammates"]:
                    u["past_teammates"].append(other)


# ---------------------------------------------------------------- export in the team's card schema
PROMPTS = {  # the prompt text for each track
    "Health": "Help people manage their health day to day",
    "Education": "Make learning easier for students",
    "Open": "Build anything that solves a real problem",
    "Agents": "Build an AI agent that completes a real task for the user",
    "Creative AI": "Use generative AI to help people create",
    "Energy": "Help households use cleaner or cheaper energy",
    "Food": "Reduce food waste",
    "Data": "Use open climate data to make a useful prediction",
    "Beginner": "First-timers: ship a fun, complete app",
    "Social Good": "Help a community in need",
    "Payments": "Make sending money faster or fairer",
    "Personal Finance": "Help people understand and grow their money",
    "IoT": "Connect a physical device to something useful",
    "Robotics": "Build a robot that automates a chore",
    "Transit": "Improve public transit for riders",
    "Housing": "Make renting or finding housing fairer",
    "Open Data": "Turn city open data into a public tool",
    "Security": "Help developers ship safer code",
    "Productivity": "Save developers time every day",
    "Patient tools": "Improve the patient experience at clinics",
    "Mental health": "Support everyday mental wellbeing",
    "Memory": "Build an agent with long-term memory",
    "Multi-agent": "Make several agents work together",
    "Tools": "Give an agent tools that take real actions",
}
RESULT = {1: "1st place", 2: "2nd place", 3: "3rd place", "finalist": "Finalist", None: "Did not place"}
POINTS = {1: 3.0, 2: 2.5, 3: 2.0, "finalist": 1.0, None: 0.3}
LEVEL_BASE = {"beginner": 3.0, "intermediate": 4.5, "advanced": 6.0}
EXPERIENCE = {
    "beginner": "Beginner: under 1 year of coding",
    "intermediate": "Intermediate: 1 to 3 years of coding",
    "advanced": "Advanced: 3+ years of coding or working as an engineer",
}
GOALS = {
    "beginner": ["learn by building with a strong team", "finish and demo my first project"],
    "intermediate": ["place in the top 3", "ship a full working product in one day"],
    "advanced": ["win first place", "mentor newer teammates", "turn a hack into a real product"],
}
BUILD_BY_ROLE = {
    "backend": "technical builder", "fullstack": "technical builder", "mobile": "technical builder",
    "ml": "innovator", "data": "specialist", "security": "specialist", "hardware": "specialist",
    "design": "product builder", "pm": "product builder", "frontend": "product builder",
}

def rating_for(u):
    # GUESS at a simple formula: level base + average placement points, capped at 10.
    places = [P[pid]["placement"] for pid in u["projects"]]
    if not places:
        return None   # schema: null until the first project
    avg = sum(POINTS[p] for p in places) / len(places)
    return round(min(10.0, LEVEL_BASE[u["experience_level"]] + avg + 0.2 * len(places)), 1)

def build_for(u):
    # schema: null until there is enough project data (GUESS: 2+ projects)
    if len(u["projects"]) < 2:
        return None
    tracks = {P[pid]["track"] for pid in u["projects"]}
    social = {"Social Good", "Health", "Patient tools", "Mental health", "Housing", "Transit", "Open Data", "Data", "Energy", "Food"}
    if len(tracks & social) >= 2 and u["primary_role"] in ("pm", "design", "data", "fullstack"):
        return "impact builder"
    if len(tracks) >= 3 and len(u["skills"]) >= 4 and u["experience_level"] == "advanced":
        return "polymath"
    return BUILD_BY_ROLE[u["primary_role"]]

def profile_for(u):
    n = len(u["hackathons_attended"])
    hist = "This will be my first hackathon." if n == 0 else f"I've done {n} hackathon{'s' if n > 1 else ''}."
    want = " or ".join(ROLE_LABEL[r] for r in u["looking_for_roles"])
    return (f"{u['school_or_job']} based in {u['city']}. I'm a {ROLE_LABEL[u['primary_role']]} and mostly use "
            f"{', '.join(u['skills'][:3])}. {hist} I'd love to team up with a {want}. "
            f"Availability: {u['availability']}.")

P = {p["project_id"]: p for p in projects}

out_users = [{
    "id": u["user_id"],
    "name": u["name"],
    "profile": profile_for(u),
    "rating": rating_for(u),
    "goals": GOALS[u["experience_level"]],
    "skills": u["skills"],
    "build": build_for(u),
    "interests": u["interests"],
    "experience": EXPERIENCE[u["experience_level"]],
} for u in users]

out_hackathons = [{
    "id": h["hackathon_id"],
    "name": h["name"],
    "theme": h["theme"],
    "location": h["city"],
    "prompts": [PROMPTS[t] for t in h["tracks"]],
    "event_size": h["num_participants"],
} for h in hackathons]

out_projects = [{
    "id": p["project_id"],
    "name": p["name"],
    "idea": p["tagline"][0].upper() + p["tagline"][1:] + ".",
    "github_url": p["repo_url"],
    "tools": p["tech_stack"],
    "result": RESULT[p["placement"]],
    "prompt_answered": PROMPTS[p["track"]],
    "collaborators": p["member_ids"],   # every team member's user id
    "hackathon_id": p["hackathon_id"],  # EXTRA field, not in the team's schema (see README)
} for p in projects]

for fname, obj in [("users.json", out_users), ("hackathons.json", out_hackathons), ("projects.json", out_projects)]:
    (OUT / fname).write_text(json.dumps(obj, indent=2, ensure_ascii=False))
print(f"Wrote {len(out_users)} users, {len(out_hackathons)} hackathons, {len(out_projects)} projects to {OUT}")
