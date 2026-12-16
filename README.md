# HackMate

The people in the knowledge graph are **sample data**. Sign in with any sample name. There is no password.

## Log in and use it

Clone this repo and [AgenticAI2](https://github.com/Lord-Helix07/AgenticAI2) so the two folders sit next to each other. The folder must be named `AgenticAI2`. The sample graph is `AgenticAI2/cognee_data/site_deck.json`.

```bash
git clone https://github.com/Lord-Helix07/hackmate.git
git clone https://github.com/Lord-Helix07/AgenticAI2.git
cd hackmate
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m uvicorn ui.app:app
```

Open http://127.0.0.1:8000.

1. Click the lock screen, type a sample name, and press **Log in**. Try `Shivaji Ganesh`. `Sukirth Chanda`, `Maya Okafor`, and `Sanjeev Reddy Velagala` work too.
2. Your card shows your build and the description that goes with it. The line under that is your rating. If it says **Analyze**, press it and the rating and build are filled in from the sample projects.
3. Press **Meet your matches**. Swipe **Yes** or **No**, or use the arrow keys. Scores stay hidden until you finish.
4. At the end, HackMate recommends the highest score among the people you accepted, with the reason and a message you can copy.

Log out from the top of the page. Restarting the server signs everyone out.

## Files

| File | What it is |
|---|---|
| `data/users.json` | 28 fake user cards |
| `data/hackathons.json` | 10 fake hackathon cards |
| `data/projects.json` | 34 fake project cards (the links between users and hackathons) |
| `people/*.json` | Optional fill-in cards. The site does not read these. It reads the sample graph. |
| `fetch_github.py` | Fills the `people/` cards from each person's public GitHub |
| `merge_people.py` | Adds the `people/` cards to the fake data. Run it to see who has filled theirs in. |
| `generate_data.py` | Makes the 3 fake JSON files. Same output every time. |
| `hackmate_memory.py` | Loads the cards into Cognee and answers questions |

## Run it (about 5 minutes)

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # then paste your OpenAI key into .env

python fetch_github.py             # fills people/ cards from their public GitHub
python merge_people.py             # optional: shows who has filled in their card
python hackmate_memory.py load     # merges people/ in, then loads. Calls the LLM, takes a few minutes
python hackmate_memory.py ask "Who has placed 1st with Maya Okafor?"
```

Memory is saved in `memory/`. Close the terminal, open it again, and `ask`
still works without loading again. That is the "survives a restart" demo.
`python hackmate_memory.py reset` wipes it.

When someone fills in or changes their card, run `reset` and then `load`
again so memory has the new version.

See [DECISIONS.md](DECISIONS.md) for why the site is built around swiping. The sample graph is what the page reads. `ui_data/cards.json` is not.

## Questions to try

- `Which first-time hackers have no projects yet?`
- `Who is a designer that has won a hackathon?`
- `Which people have placed well together more than once?`
- `Suggest a backend developer to team up with Ivy Nguyen, and say why.`

## Card schema (your team's schema)

**User**: `id, name, profile, rating, goals, skills, build, interests, experience`
- `rating` is `null` until the user has a project. Fake formula (a guess):
  experience level base + average placement points, max 10.
- `build` is `null` until the user has 2+ projects. Picked from their role and
  tracks: technical builder, innovator, product builder, specialist,
  polymath, impact builder.

**Hackathon**: `id, name, theme, location, prompts, event_size`

**Project**: `id, name, idea, github_url, tools, result, prompt_answered, collaborators`
- `collaborators` holds **every** team member's user id (a guess; the
  schema did not say if the author is included).
- **One extra field: `hackathon_id`.** The schema had no way to say which
  hackathon a project was built at, so "who attended which hackathon" was
  lost. Delete it from `generate_data.py` if you don't want it.
- `github_url` points to `example.com`, not real repos.

## Patterns planted for matching

So the graph has something to find:
- Duos that keep winning together: Maya + Leo (u01, u02), Diego + Noah
  (u06, u26), Aisha + Grace (u05, u15).
- Someone who has done 4 hackathons and never placed above finalist: u13 (Nina Rossi).
- First-timers with no history: u17, u27, u28.
- Every user's profile says which roles they want (backend wants frontend or
  design, ML wants frontend or a pitch person, and so on).

## How the loader works

Each card becomes one short paragraph that has both names and ids, like
"Project card p01: MedMinder, built at Bay Builders Hack (h01) by Maya Okafor
(u01), ...". Then `cognee.remember(paragraphs, dataset_name=...)` is called
once per card type, so there are 3 datasets: `users`, `hackathons`,
`projects`. `cognee.recall(question, datasets=[...])` searches all three.

## Real people's cards

**Filling from GitHub:** `python fetch_github.py` reads each person's public
GitHub (bio, repo languages, repo topics, and up to 5 of their own repos) and
fills only the blank fields, so anything typed by hand is kept. It adds a
`github_source` note to each card it changes, and marks repo projects with
`"source": "github"`. It leaves result, prompt, hackathon, goals,
experience, rating and build blank because GitHub doesn't have them.
Run `python fetch_github.py r08` to redo one person.

- Same fields as the user card, plus `links` (their own LinkedIn and GitHub)
  and `past_projects`. `rating` and `build` stay `null` for the app to fill.
- Each past project becomes a project card with id like `r01p1`. Its
  `collaborators` are the person plus any teammates listed by name or id
  who are also in HackMate.
- If the hackathon name matches one already in `data/hackathons.json`, it
  links to that one. Otherwise a new hackathon card is made (`h11`, `h12`...).
- To add someone new later: copy a card, give it the next id (`r14`), and
  only add people who agreed.
