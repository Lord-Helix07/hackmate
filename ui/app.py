"""HackMate web server.

Run it from the main hackmate folder:

    python -m uvicorn ui.app:app --reload

Then open http://127.0.0.1:8000

The other Python files:
    profiles.py     works out everything about a person from cards.json
    find_match.py   finds teammates (a placeholder until Cognee is connected)
"""

import inspect
import logging
import pathlib

from fastapi import FastAPI, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from . import find_match as matcher
from . import profiles

STATIC_FOLDER = pathlib.Path(__file__).parent / "static"
LONGEST_REQUEST = 200  # letters someone can type when asking for a teammate

log = logging.getLogger("uvicorn.error")

# docs_url=None turns off FastAPI's built-in docs pages, which we don't use.
app = FastAPI(title="HackMate", docs_url=None, redoc_url=None, openapi_url=None)


# ---------- Pages ----------

@app.get("/")
def pick_page():
    return FileResponse(STATIC_FOLDER / "index.html")


@app.get("/people/{person_id}")
def person_page(person_id: str):
    # The same page for everyone. home.js then asks for this person's data.
    return FileResponse(STATIC_FOLDER / "home.html")


# ---------- Data for the pages ----------

def get_user(cards, person_id):
    user = profiles.people_by_id(cards).get(person_id)
    if user is None:
        # Don't repeat what was typed: it could be anything.
        raise HTTPException(404, "We couldn't find that person. Go back and pick a badge.")
    return user


@app.get("/api/people")
def list_people():
    people = profiles.people_by_id(profiles.load_cards())
    badges = [profiles.make_badge(person_id, user) for person_id, user in people.items()]
    return sorted(badges, key=lambda badge: badge["name"].lower())


@app.get("/api/people/{person_id}")
def get_person(person_id: str):
    cards = profiles.load_cards()
    return profiles.home_page(cards, person_id, get_user(cards, person_id))


@app.get("/api/people/{person_id}/matches")
async def get_matches(person_id: str, request: str = ""):
    """Ask find_match for teammates and check what comes back."""
    cards = profiles.load_cards()
    user = get_user(cards, person_id)
    request = request.strip()
    if len(request) > LONGEST_REQUEST:
        raise HTTPException(400, f"That's too long. Use {LONGEST_REQUEST} characters or fewer.")

    try:
        found = await run_in_threadpool(matcher.find_match, user["name"], request)
        if inspect.isawaitable(found):  # find_match can be async too
            found = await found
        return [check_match(cards, match) for match in found[:3]]
    except Exception:
        # The details go in the terminal, not on the page.
        log.exception("find_match failed")
        raise HTTPException(
            500, "We couldn't find matches just now. Try again, or check the server's terminal for details."
        )


def check_match(cards, match):
    """Add the person's badge, and fail early if something is missing."""
    people = profiles.people_by_id(cards)
    person_id = next((i for i, u in people.items() if u["name"] == match["name"]), None)
    if person_id is None:
        raise ValueError(f"find_match returned someone who isn't in cards.json: {match['name']!r}")

    is_new = not profiles.projects_of(cards, match["name"])
    score = match["score"]
    return {
        "badge": profiles.make_badge(person_id, people[person_id]),
        "is_new": is_new,
        # New people never get a score, so nobody looks bad for being new.
        "score": None if is_new or score is None else round(score),
        "reasons": [str(reason) for reason in match["reasons"]],
        "message": str(match["message"]),
        "path": [{key: str(s[key]) for key in ("from", "to", "project")} for s in match["path"]],
        "placeholder": bool(match.get("placeholder")),
    }


app.mount("/static", StaticFiles(directory=STATIC_FOLDER), name="static")


# ---------- Safety and errors ----------

@app.exception_handler(StarletteHTTPException)
def show_error(request: Request, error: StarletteHTTPException):
    """Send every error in one shape, so the page can always show it."""
    return JSONResponse({"error": error.detail}, status_code=error.status_code)


@app.exception_handler(profiles.CardsError)
def show_cards_error(request: Request, error: profiles.CardsError):
    return JSONResponse({"error": str(error)}, status_code=500)


@app.middleware("http")
async def add_safety_headers(request: Request, call_next):
    """Tell the browser to only run code and load files from this site."""
    response = await call_next(request)
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
        "object-src 'none'; base-uri 'none'; frame-ancestors 'none'"
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Cache-Control"] = "no-cache"  # always show the latest edits
    return response
