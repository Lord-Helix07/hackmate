# HackMate data + memory

There are two kinds of cards:
- **Fake cards** in `data/`: 28 made-up users (ids `u01`..`u28`), 10 hackathons and
  34 projects, so matching has enough data.
- **Real people's cards** in `people/`: 11 people (ids `r01`..`r13`, with no `r05` or `r06`) who agreed
  to be included. Each card starts with only their name and the LinkedIn and
  GitHub links they gave. **They fill in the rest themselves.** Nothing was
  copied from LinkedIn or GitHub.

> **Check with the organizers before the demo.** The hackathon rules say
> "sample data only", and this repo, its commits and its checkpoints are
> public. Ask an organizer if real people (with their consent) are OK. If
> they say no, delete the `people/*.json` files and everything still works
> on the fake data.

## Files

| File | What it is |
|---|---|
| `data/users.json` | 28 fake user cards |
| `data/hackathons.json` | 10 fake hackathon cards |
| `data/projects.json` | 34 fake project cards (the links between users and hackathons) |
| `people/*.json` | One fill-in card per real person (see `people/HOW_TO_FILL_IN.md`) |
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

## Run the website

The website uses its own made-up people in `ui_data/cards.json` and its own
Cognee memory in `memory/website`. Do the first four steps above (through
`.env`), then run these from the main folder:

```bash
python -m ui.memory_store load     # first time only, takes a few minutes
python -m uvicorn ui.app:app
```

Open http://127.0.0.1:8000 and log in with a name like `Sam`. It's a demo
login, so there are no passwords. Stop the website before you run `load` again.

See [DECISIONS.md](DECISIONS.md) for why it's built around swiping.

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
