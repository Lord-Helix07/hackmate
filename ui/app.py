"""HackMate web server.

Run it from the main hackmate folder:

    python -m uvicorn ui.app:app --reload

Then open http://127.0.0.1:8000

The other Python files:
    profiles.py          works out everything about a person from the knowledge graph
    new_profile.py       checks the "Create your card" form and saves it
    find_match.py        ranks stored people for the swipe deck
    choices.py           saves every swipe to ui_data/choices.json
    remember_profile.py  saves new people to Cognee (a placeholder too)
"""

import inspect
import logging
import pathlib
import secrets

from fastapi import BackgroundTasks, Body, FastAPI, HTTPException, Request, Response
from fastapi.concurrency import run_in_threadpool
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from . import find_match as matcher
from . import analyze_card, choices, new_profile, profiles
from . import remember_profile as memory

STATIC_FOLDER = pathlib.Path(__file__).parent / "static"
LONGEST_REQUEST = 200  # letters someone can type when asking for a teammate
BIGGEST_FORM = 20_000  # bytes: far more than a real form needs

log = logging.getLogger("uvicorn.error")

# docs_url=None turns off FastAPI's built-in docs pages, which we don't use.
app = FastAPI(title="HackMate", docs_url=None, redoc_url=None, openapi_url=None)


@app.get("/")
def page():
    return FileResponse(STATIC_FOLDER / "index.html")


# ---------- Demo login ----------
#
# DEMO ONLY: anyone can log in as anyone by typing a name. There are no passwords.
# The browser gets a random code in a cookie, and we remember whose code it is.
# That way people only ever get their own page. Restarting the server logs everyone out.

COOKIE = "hackmate_demo"
logged_in = {}  # random code -> name


def start_login(response, name):
    code = secrets.token_urlsafe(32)
    logged_in[code] = name
    response.set_cookie(COOKIE, code, httponly=True, samesite="strict")


def get_me(request):
    """The cards, and the person using this browser."""
    cards = profiles.load_cards()
    user = profiles.find_user(cards, logged_in.get(request.cookies.get(COOKIE)))
    if user is None:
        raise HTTPException(401, "You've been logged out. Reload the page and log in again.")
    return cards, user


@app.get("/api/session")
def check_session(request: Request):
    cards = profiles.load_cards()
    name = logged_in.get(request.cookies.get(COOKIE))
    return {"logged_in": profiles.find_user(cards, name) is not None}


@app.post("/api/login")
def log_in(response: Response, form: dict = Body()):
    typed = form.get("name")
    if not isinstance(typed, str) or not typed.strip():
        raise HTTPException(400, "Type your name first.")
    name = new_profile.find_name(profiles.load_cards(), typed)
    if name is None:
        raise HTTPException(404, "We can't find a card with that name. Check the spelling, or create your card.")
    start_login(response, name)
    return {"name": name}


@app.post("/api/logout")
def log_out(request: Request, response: Response):
    logged_in.pop(request.cookies.get(COOKIE), None)
    response.delete_cookie(COOKIE)
    return {"logged_in": False}


# ---------- Create your card ----------

@app.get("/api/form-options")
def form_options():
    """Choices for the form, taken from the knowledge graph."""
    cards = profiles.load_cards()
    return {
        "skills": sorted({skill for user in cards["users"] for skill in user.get("skills", [])}),
        "hackathons": [hackathon["name"] for hackathon in cards["hackathons"]],
        "experience": new_profile.WHO_YOU_ARE,
    }


@app.post("/api/profiles/check/{step}")
def check_step(step: str, form: dict = Body()):
    """Check one step of the form, so mistakes show up right away."""
    if step not in new_profile.STEPS:
        raise HTTPException(404, "That step doesn't exist.")
    return new_profile.check_step(profiles.load_cards(), step, form)


@app.post("/api/profiles")
def create_profile(response: Response, later: BackgroundTasks, form: dict = Body()):
    profile = new_profile.save_profile(form)
    later.add_task(send_to_memory, profile)  # runs after the person gets their page
    start_login(response, profile["name"])
    return {"name": profile["name"]}


async def call(function, *inputs):
    """Run a teammate's function, whether it's a normal one or an async one."""
    answer = await run_in_threadpool(function, *inputs)
    return await answer if inspect.isawaitable(answer) else answer


async def send_to_memory(profile):
    try:
        await call(memory.remember_profile, profile)
    except Exception:
        # They're already saved in the graph, so their card still works.
        log.exception("remember_profile failed")


# ---------- Your page ----------

@app.get("/api/me")
def my_page(request: Request):
    cards, user = get_me(request)
    return {**profiles.home_page(cards, user), "messaged": choices.messaged_by(user["name"])}


@app.post("/api/me/analyze")
def analyze_me(request: Request):
    """Choose the build and save the rating for the person who is logged in."""
    _, user = get_me(request)
    try:
        note = analyze_card.analyze_card(user["name"])
    except analyze_card.AnalyzeError as error:
        raise HTTPException(400, str(error))
    page = my_page(request)
    if note:
        page["analysis_error"] = note
    return page


@app.post("/api/me/profile")
def edit_profile(request: Request, later: BackgroundTasks, form: dict = Body()):
    """Save changes to your own card in the knowledge graph."""
    _, user = get_me(request)
    profile = new_profile.update_profile(user["name"], form)
    later.add_task(send_to_memory, profile)
    return my_page(request)


@app.post("/api/me/choices")
def save_choices(request: Request, form: dict = Body()):
    """Every swipe, undo and copied message updates ui_data/choices.json."""
    cards, user = get_me(request)
    try:
        return choices.save(cards, user["name"], form)
    except choices.ChoicesError as error:
        raise HTTPException(400, str(error))
    except OSError:
        raise HTTPException(500, "We couldn't save that choice. Check that choices.json isn't open in another program.")


@app.get("/api/me/matches")
async def my_matches(http: Request, request: str = ""):
    """Ask find_match for teammates and check what comes back."""
    cards, user = get_me(http)
    request = request.strip()
    if len(request) > LONGEST_REQUEST:
        raise HTTPException(400, f"That's too long. Use {LONGEST_REQUEST} characters or fewer.")

    try:
        found = await call(matcher.find_match, user["name"], request)
        return [check_match(cards, match) for match in found]
    except Exception:
        # The details go in the terminal, not on the page.
        log.exception("find_match failed")
        raise HTTPException(
            500, "We couldn't find matches just now. Try again, or check the server's terminal for details."
        )


def check_match(cards, match):
    """Add the person's badge, and fail early if something is missing."""
    person = profiles.find_user(cards, match["name"])
    if person is None:
        raise ValueError(f"find_match returned someone who isn't in the knowledge graph: {match['name']!r}")

    is_new = not profiles.projects_of(cards, match["name"])
    score = match["score"]
    build, description = profiles.describe_build(person.get("build") or "")
    rating = person.get("rating")
    return {
        "badge": profiles.make_badge(person),
        "is_new": is_new,
        "highlight": profiles.highlight_of(cards, match["name"]),
        "built": profiles.past_projects(cards, match["name"]),
        "build": build,
        "build_description": description,
        "rating": rating if isinstance(rating, int) and not isinstance(rating, bool) else None,
        "score": None if score is None else round(score),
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
    # Someone opened an old or mistyped address in their browser: go to the start.
    if error.status_code == 404 and "text/html" in request.headers.get("accept", ""):
        return RedirectResponse("/")
    return JSONResponse({"error": error.detail}, status_code=error.status_code)


@app.exception_handler(profiles.CardsError)
def show_cards_error(request: Request, error: profiles.CardsError):
    return JSONResponse({"error": str(error)}, status_code=500)


@app.exception_handler(new_profile.ProfileError)
def show_form_error(request: Request, error: new_profile.ProfileError):
    return JSONResponse({"error": str(error), "field": error.field}, status_code=400)


@app.exception_handler(RequestValidationError)
def show_bad_request(request: Request, error: RequestValidationError):
    return JSONResponse({"error": "That didn't come through properly. Reload the page and try again."}, status_code=400)


@app.middleware("http")
async def add_safety_headers(request: Request, call_next):
    """Turn away huge forms, and tell the browser to only use code from this site."""
    if request.method == "POST":
        size = request.headers.get("content-length", "")
        if not size.isdigit() or int(size) > BIGGEST_FORM:
            return JSONResponse({"error": "That's too much text. Shorten it and try again."}, status_code=413)

    response = await call_next(request)
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
        "object-src 'none'; base-uri 'none'; frame-ancestors 'none'"
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Cache-Control"] = "no-cache"  # always show the latest edits
    return response
