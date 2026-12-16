// After you log in: search, swipe, then meet your best match.

let me; // this person's data, once it has loaded
let people = []; // everyone in the deck, in name order
let choices = []; // true or false for each card so far
let moving = false; // a card is flying off

const PARTS = ["mine", "problem", "swiping", "result"];
const lessMotion = matchMedia("(prefers-reduced-motion: reduce)");

function showPart(step) {
  for (const id of PARTS) $(id).hidden = id !== step;
  $("show-me").hidden = step === "mine"; // you're already there
}

// ---------- Searching ----------

let latestSearch = 0;
let lastRequest = "";
let searchTrouble = ""; // why the last search failed, if it did

async function search(request) {
  const thisSearch = ++latestSearch;
  lastRequest = request;
  searchTrouble = "";
  $("looking-for").textContent = request ? `Looking for ${request}.` : "Looking for anyone who fits.";
  $("placeholder-note").hidden = true;
  people = [];
  choices = [];
  showMine();

  let found;
  try {
    found = await getData(`/api/me/matches?request=${encodeURIComponent(request)}`);
  } catch (error) {
    if (thisSearch === latestSearch) showTrouble(error.message);
    return;
  }
  if (thisSearch !== latestSearch) return; // a newer search has started
  if (!found.length) {
    showTrouble("Nobody free fits that right now. Try asking for a different skill.");
    return;
  }

  $("placeholder-note").hidden = !found.some((match) => match.placeholder);
  // Name order, so nobody can tell who HackMate likes best until the end.
  people = found.sort((a, b) => a.badge.name.localeCompare(b.badge.name));
  showMine(); // your profile stays up until you're ready
}

// ---------- Your profile ----------

// A title with a list under it. Each item is [bold text, quieter text].
function makeList(title, items, empty) {
  const part = make("div", "facts");
  const list = make("ul");
  for (const [strong, quiet] of items) {
    const item = make("li");
    item.append(make("b", "", strong));
    if (quiet) item.append(make("span", "", quiet));
    list.append(item);
  }
  if (!items.length) list.append(make("li", "", empty));
  part.append(make("h3", "", title), list);
  return part;
}

const resultOf = (project) => [project.result, project.hackathon].filter(Boolean).join(" at ");

function fillMyProfile() {
  const { badge, goal, interests, hackathons, projects, network } = me;
  const card = make("article", "card my-own");
  card.dataset.color = 1;
  const print = makeSvg("svg", { class: "print", "aria-hidden": "true" });
  drawFingerprint(print, badge.name, badge.skills.length + hackathons.length + projects.length + network.teammates.length, "");
  print.removeAttribute("role");
  card.append(make("h2", "name", badge.name));
  const build = make("div", "build");
  if (me.build) {
    build.append(make("p", "build-name", me.build), make("p", "build-text", me.build_description));
  } else {
    build.append(make("p", "build-text", "Your build shows up here after you analyze."));
  }
  card.append(build, makeTags(badge.skills));
  if (typeof me.rating === "number") card.append(make("p", "highlight plain", `Rating ${me.rating}`));
  else card.append(analyzeButton());
  card.append(print);

  const record = make("div", "record");
  const withWho = (p) => (p.teammates.length ? ` with ${joinNames(p.teammates)}` : "");
  const builtLine = (p) => [resultOf(p), p.idea, p.repo].filter(Boolean).join(" · ") + withWho(p);
  const links = [
    me.github ? ["GitHub", me.github] : null,
    me.linkedin ? ["LinkedIn", me.linkedin] : null,
  ].filter(Boolean);
  record.append(...[
    me.profile ? makeList("About", [[me.profile, ""]]) : null,
    makeList("What you’ve built", projects.map((p) => [p.name, builtLine(p)]), "Nothing yet. Your first project shows up here."),
    makeList("Hackathons", hackathons.map((hackathon) => [hackathon.name, hackathon.detail || ""]), "This is your first."),
    makeList("Goal", goal ? [[goal, ""]] : [], "None added yet."),
    makeList("Into", interests.length ? [[joinNames(interests), ""]] : [], "None added yet."),
    links.length ? makeList("Links", links) : null,
    makeList("Reached out to", me.messaged.length ? [[joinNames(me.messaged), ""]] : [], "Nobody yet."),
  ].filter(Boolean));
  $("my-profile").replaceChildren(card, record);
}

function analyzeButton() {
  const button = make("button", "analyze", "Analyze");
  button.type = "button";
  button.addEventListener("click", async () => {
    button.disabled = true;
    button.textContent = "Analyzing…";
    try {
      const page = await getData("/api/me/analyze", {});
      me = page;
      fillMyProfile();
      if (page.analysis_error) $("search-text").textContent = page.analysis_error;
    } catch (error) {
      button.disabled = false;
      button.textContent = "Analyze";
      $("search-text").textContent = error.message;
    }
  });
  return button;
}

// The button says what's next: meet your matches, or go back to them.
function showMine() {
  const ready = people.length > 0;
  $("headline").textContent = `Hey, ${me.badge.name}`;
  $("search-bar").hidden = ready || Boolean(searchTrouble);
  $("go").hidden = !ready && !searchTrouble;
  $("search-text").textContent = ready
    ? `Found ${people.length} ${people.length === 1 ? "person" : "people"} for you.`
    : searchTrouble || "Searching HackMate’s memory for people who fit…";
  $("go").textContent = searchTrouble ? "Try again" : choices.length ? "Back to your matches" : "Meet your matches";
  showPart("mine");
  fitNames($("my-profile"));
}

function showMatches() {
  if (searchTrouble) search(lastRequest);
  if (!people.length) return;
  if (choices.length >= people.length) {
    showResult();
    return;
  }
  $("headline").textContent = "Best matches";
  showPart("swiping");
  showDeck();
}

$("go").addEventListener("click", showMatches);
$("show-me").addEventListener("click", showMine);

function showTrouble(text) {
  searchTrouble = text;
  $("headline").textContent = "Hang on";
  $("problem-text").textContent = text;
  showPart("problem");
}

// ---------- A card ----------

function connectedBy(match) {
  const between = match.path.slice(0, -1).map((link) => link.to);
  if (between.length) return `You’re connected through ${joinNames(between)}`;
  if (match.is_new) return "New here. This is their first hackathon";
  return "No shared teammates yet";
}

function buildAndRating(match) {
  const block = make("div", "match-stats");
  if (match.build) block.append(make("p", "build-name", match.build));
  if (typeof match.rating === "number") block.append(make("p", "highlight plain", `Rating ${match.rating}`));
  return block.childElementCount ? block : null;
}

function makeCard(match, position) {
  const { name, skills, experience } = match.badge;
  const card = make("article", "card");
  card.dataset.color = position % 5;
  card.setAttribute("aria-label", name);

  const print = makeSvg("svg", { class: "print", "aria-hidden": "true" });
  drawFingerprint(print, name, skills.length + match.path.length + match.reasons.length, "");
  print.removeAttribute("role");

  card.append(make("h2", "name", name));
  const stats = buildAndRating(match);
  if (stats) card.append(stats);
  card.append(make("p", "experience", experience), makeTags(skills));
  if (match.highlight) card.append(make("p", "highlight", match.highlight));
  if (match.built.length) {
    const built = make("p", "built", "Built ");
    built.append(make("b", "", joinNames(match.built.map((p) => p.name))));
    card.append(built);
  }
  card.append(
    make("p", "reason", match.reasons.at(-1) || ""),
    make("p", "connected", connectedBy(match)),
    print,
    make("span", "stamp stamp-yes", "YES"),
    make("span", "stamp stamp-pass", "NO"),
  );
  return card;
}

function showDeck() {
  const at = choices.length;
  if (at >= people.length) {
    showResult();
    return;
  }
  // The card you're choosing on, with up to two waiting behind it.
  const cards = people.slice(at, at + 3).map((match, i) => {
    const card = makeCard(match, at + i);
    card.style.setProperty("--back", i);
    if (i) {
      card.inert = true;
      card.setAttribute("aria-hidden", "true");
    }
    return card;
  });
  $("deck").replaceChildren(...cards.reverse());
  fitNames($("deck"));
  makeDraggable(cards.at(-1));
  $("undo").disabled = !at;
  $("progress").textContent = `${at + 1} of ${people.length}. Swipe, click, or use the arrow keys.`;
}

// ---------- Swiping ----------

const topCard = () => $("deck").lastElementChild;

function lean(card, x, y = 0) {
  card.style.translate = `${x}px ${y}px`;
  card.style.rotate = `${x / 22}deg`;
  const sure = Math.min(1, Math.abs(x) / 110);
  card.style.setProperty("--yes", x > 0 ? sure : 0);
  card.style.setProperty("--pass", x < 0 ? sure : 0);
}

async function choose(yes) {
  const card = topCard();
  if (moving || !card || $("swiping").hidden) return;
  moving = true;
  card.classList.remove("held");
  if (!lessMotion.matches) {
    const from = { translate: card.style.translate || "0 0", rotate: card.style.rotate || "0deg" };
    lean(card, yes ? 130 : -130);
    const far = (yes ? 1 : -1) * (innerWidth / 2 + 320);
    await card.animate([from, { translate: `${far}px 40px`, rotate: `${yes ? 24 : -24}deg` }],
      { duration: 340, easing: "cubic-bezier(.4, 0, .9, .6)", fill: "forwards" }).finished;
  }
  choices.push(yes);
  moving = false;
  saveChoices();
  showDeck();
}

// Every change goes into choices.json on the server, one at a time and in order.
let saving = Promise.resolve();

function saveChoices(messaged = []) {
  const said = (answer) => people.filter((_, i) => choices[i] === answer).map((match) => match.badge.name);
  const now = { request: lastRequest, yes: said(true), no: said(false), messaged };
  saving = saving.then(() => getData("/api/me/choices", now)).then((saved) => {
    me.messaged = saved.messaged;
    fillMyProfile();
  }).catch((error) => console.warn("Choice not saved:", error.message)); // swiping still works
}

function makeDraggable(card) {
  let start = null;
  card.addEventListener("pointerdown", (event) => {
    if (moving || event.button) return;
    start = { x: event.clientX, y: event.clientY };
    card.setPointerCapture(event.pointerId);
    card.classList.add("held");
  });
  card.addEventListener("pointermove", (event) => {
    if (start) lean(card, event.clientX - start.x, (event.clientY - start.y) / 3);
  });
  const letGo = (event) => {
    if (!start) return;
    const x = event.clientX - start.x;
    start = null;
    card.classList.remove("held");
    if (event.type === "pointerup" && Math.abs(x) > 110) choose(x > 0);
    else lean(card, 0); // not far enough, so it goes back
  };
  card.addEventListener("pointerup", letGo);
  card.addEventListener("pointercancel", letGo);
}

$("yes").addEventListener("click", () => choose(true));
$("pass").addEventListener("click", () => choose(false));
$("undo").addEventListener("click", () => {
  if (moving || !choices.length) return;
  choices.pop();
  saveChoices();
  showDeck();
});

document.addEventListener("keydown", (event) => {
  if ($("home").hidden || $("swiping").hidden || document.querySelector("dialog[open]")) return;
  if (event.key === "ArrowRight") choose(true);
  if (event.key === "ArrowLeft") choose(false);
});

// ---------- Your best match ----------

// You, then each project and person on the way to them.
function makeChain(path) {
  const chain = make("ol", "chain");
  const addStep = (text, className) => {
    const step = make("li");
    step.style.setProperty("--step", chain.children.length);
    step.append(make("span", className, text));
    chain.append(step);
  };
  addStep(path[0].from, "you");
  for (const link of path) {
    addStep(link.project, "project-step");
    addStep(link.to, "");
  }
  chain.lastElementChild.firstElementChild.classList.add("them");
  return chain;
}

function makeButton(className, text, action) {
  const button = make("button", className, text);
  button.type = "button";
  button.addEventListener("click", action);
  return button;
}

function startOver() {
  choices = [];
  saveChoices();
  showMatches();
}

function showResult() {
  const chosen = people.filter((_, i) => choices[i]);
  if (!chosen.length) {
    $("headline").textContent = "No picks this time";
    $("result").replaceChildren(
      make("p", "lead", "You said no to everyone. Go through them again, or ask for a different skill."),
      makeButton("main-button", "Start over", startOver),
    );
    showPart("result");
    return;
  }
  // The highest score wins. New people have no score, so they come last.
  const best = chosen.reduce((top, match) => ((match.score ?? -1) > (top.score ?? -1) ? match : top));
  $("headline").textContent = "Your choices";

  const list = make("ul", "choices-list");
  const story = make("div", "story");
  const rows = chosen.map((match) => {
    const row = make("button", "choice-row");
    row.type = "button";
    row.dataset.color = people.indexOf(match) % 5;
    row.append(make("span", "name", match.badge.name), make("span", "skills", match.badge.skills.join(", ")));
    const about = [match.build, typeof match.rating === "number" ? `Rating ${match.rating}` : ""].filter(Boolean);
    if (about.length) row.append(make("span", "meta", about.join(" · ")));
    if (match === best) row.append(make("span", "star", "★ Recommended"));
    row.addEventListener("click", () => pick(match));
    const item = make("li");
    item.append(row);
    list.append(item);
    return row;
  });
  const pick = (match) => {
    rows.forEach((row, i) => row.setAttribute("aria-pressed", String(chosen[i] === match)));
    showStory(story, match);
  };

  const left = make("div");
  left.append(list, makeButton("link", "Start over", startOver));
  $("result").replaceChildren(left, story);
  showPart("result");
  pick(best);
  fitNames($("result"));
  popConfetti(rows[chosen.indexOf(best)]);
}

// Who they are to you, and how to reach them.
function showStory(story, match) {
  const { name } = match.badge;
  story.replaceChildren(
    make("h2", "", name),
    make("p", "score", match.score === null ? "First hackathon, no score yet" : `${match.score}% match`),
  );
  if (match.build) story.append(make("p", "lead", match.build));
  if (match.build_description) story.append(make("p", "lead", match.build_description));
  if (typeof match.rating === "number") story.append(make("p", "lead", `Rating ${match.rating}`));
  if (match.path.length) story.append(make("h3", "", "How you’re connected"), makeChain(match.path));
  else story.append(make("p", "lead", `You and ${name} haven’t shared a teammate yet.`));

  const reasons = make("ul", "reasons");
  for (const reason of match.reasons) reasons.append(make("li", "", reason));
  story.append(make("h3", "", `Why ${name}`), reasons);
  if (match.built.length) {
    const built = make("ul", "reasons");
    for (const p of match.built) {
      const item = make("li");
      item.append(make("b", "", p.name), p.idea ? `: ${p.idea}` : "");
      built.append(item);
    }
    story.append(make("h3", "", `What ${name} built`), built);
  }
  story.append(
    makeButton("connect", `Connect with ${name}`, () => openMessage(match)));
}

// A quick burst of color from the recommended person.
function popConfetti(row) {
  if (lessMotion.matches) return;
  const box = row.getBoundingClientRect();
  for (let i = 0; i < 46; i++) {
    const bit = make("i", "confetti");
    bit.dataset.color = i % 5;
    bit.style.left = `${box.left + box.width / 2}px`;
    bit.style.top = `${box.top + box.height / 2}px`;
    document.body.append(bit);
    const angle = Math.random() * Math.PI * 2;
    const far = 140 + Math.random() * 320;
    const x = Math.cos(angle) * far;
    const y = Math.sin(angle) * far * 0.7;
    bit.animate([
      { transform: "translate(0, 0) scale(.4)" },
      { transform: `translate(${x}px, ${y - 60}px) rotate(${Math.random() * 500}deg)`, opacity: 1, offset: 0.55 },
      { transform: `translate(${x * 1.15}px, ${y + 260}px) rotate(${Math.random() * 900}deg)`, opacity: 0 },
    ], { duration: 1500 + Math.random() * 700, easing: "cubic-bezier(.15, .7, .5, 1)" }).finished.then(() => bit.remove());
  }
}

// ---------- Window: edit your profile ----------

let leaving = new Set(); // projects to take off your card

function matchFormToChoices() {
  const status = $("e-status").value;
  $("e-team-box").hidden = status === "looking" || status === "keep";
  $("e-needs-box").hidden = status !== "open";
  $("e-prize-box").hidden = $("e-p-result").value !== "won";
}

function listMyProjects() {
  $("e-projects").replaceChildren(...me.projects.map((project) => {
    const item = make("li", leaving.has(project.name) ? "gone" : "");
    item.append(make("span", "", project.name), makeButton("quiet small", leaving.has(project.name) ? "Put back" : "Remove", () => {
      if (!leaving.delete(project.name)) leaving.add(project.name);
      listMyProjects();
    }));
    return item;
  }));
  if (!me.projects.length) $("e-projects").append(make("li", "", "None yet."));
}

$("edit-me").addEventListener("click", async () => {
  const { badge, interests, goal, edit } = me;
  $("edit-form").reset();
  $("e-new").open = false;
  $("e-skills").value = badge.skills.join(", ");
  $("e-interests").value = interests.join(", ");
  $("e-goal").value = goal.replaceAll("; ", ", ");
  $("e-profile").value = me.profile || "";
  $("e-experience").value = badge.experience || "";
  $("e-github").value = me.github || "";
  $("e-linkedin").value = me.linkedin || "";
  $("e-status").value = edit.status;
  $("e-status").querySelector("[value=keep]").hidden = edit.status !== "keep";
  $("e-team").value = edit.team;
  $("e-needs").value = edit.needs;
  leaving = new Set();
  listMyProjects();
  matchFormToChoices();
  showMessage($("edit-error"), "");
  $("edit").showModal();
});

$("e-status").addEventListener("change", matchFormToChoices);
$("e-p-result").addEventListener("change", matchFormToChoices);

let savingProfile = false;

$("edit-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  if (savingProfile) return;
  savingProfile = true;
  const form = new FormData($("edit-form"));
  const changes = { remove: [...leaving], projects: [] };
  for (const key of ["skills", "interests", "goal", "profile", "experience", "github", "linkedin", "status", "team", "needs"]) {
    changes[key] = form.get(key);
  }
  const projectKeys = ["name", "hackathon", "role", "teammates", "result", "prize", "idea", "repo", "tools", "prompt", "theme", "location", "prompts", "event-size", "event-type"];
  // Only send a new project if they started typing one.
  if (["name", "hackathon", "idea", "repo", "tools", "prompt", "theme", "location", "prompts", "event-size", "event-type"].some((key) => (form.get(`project-${key}`) || "").trim())) {
    const project = {};
    for (const key of projectKeys) {
      project[key === "event-size" ? "event_size" : key === "event-type" ? "event_type" : key] = form.get(`project-${key}`);
    }
    changes.projects.push(project);
  }
  try {
    me = await getData("/api/me/profile", changes);
    $("edit").close();
    $("ask-text").value = me.request;
    fillMyProfile();
    search(me.request); // a new profile can mean new matches
  } catch (error) {
    showMessage($("edit-error"), error.message);
    const box = error.field && $("edit-form").elements[error.field];
    if (box) {
      if (box.closest("details")) $("e-new").open = true;
      box.focus();
    }
  }
  savingProfile = false;
});

// ---------- Window: a message to copy ----------

let writingTo = "";

function openMessage(match) {
  writingTo = match.badge.name;
  $("write-title").textContent = `Message ${writingTo}`;
  $("draft").value = match.message;
  notCopied();
  $("write").showModal();
  $("draft").focus();
}

// After an edit, the copied version is out of date.
function notCopied() {
  $("copy").textContent = "Copy message";
  $("copy-status").textContent = "";
}

$("draft").addEventListener("input", notCopied);

$("write-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    await navigator.clipboard.writeText($("draft").value);
    $("copy").textContent = "Copied";
    saveChoices([writingTo]);
    $("copy-status").textContent = `Now paste it wherever you chat with ${writingTo}.`;
  } catch {
    $("draft").select();
    $("copy-status").textContent = "Your browser blocked copying. The message is selected, so press Ctrl+C.";
  }
});

// ---------- Window: "Who do you need?" ----------

$("find").addEventListener("click", () => {
  showMessage($("ask-error"), "");
  $("ask").showModal();
  $("ask-text").focus();
});

$("retry").addEventListener("click", () => search(lastRequest));

$("ask-form").addEventListener("submit", (event) => {
  event.preventDefault();
  const request = $("ask-text").value.trim();
  if (!request) {
    showMessage($("ask-error"), "Type who you need first, like “backend” or “design”.");
    $("ask-text").focus();
    return;
  }
  $("ask").close();
  search(request);
});

// Both windows close from their button, or by clicking outside the window.
for (const dialog of document.querySelectorAll("dialog")) {
  dialog.addEventListener("click", (event) => {
    const box = dialog.getBoundingClientRect();
    const outside = event.target === dialog && (event.clientX < box.left || event.clientX > box.right
      || event.clientY < box.top || event.clientY > box.bottom);
    if (outside || event.target.closest("[data-close]")) dialog.close();
  });
}

// ---------- Putting the page together ----------

// start.js calls this once someone has logged in.
async function showHome() {
  me = await getData("/api/me");
  document.title = `${me.badge.name} | HackMate`;
  $("home").hidden = false;
  document.body.classList.add("in"); // dims the moving lines
  $("event").textContent = me.event;
  $("ask-text").value = me.request;
  fillMyProfile();
  search(me.request); // carries on by itself, so a slow search doesn't hold up the page
}

window.addEventListener("resize", () => fitNames($("main")));
