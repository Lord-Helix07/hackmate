// Your page, after you log in.

let me; // this person's data, once it has loaded

// ---------- The top: you ----------

function showMe() {
  const { badge, interests, goal } = me;
  const orNone = (list) => (list.length ? makeTags(list) : make("p", "none", "None added yet"));

  $("event").textContent = me.event;
  $("my-name").textContent = badge.name;
  $("my-experience").textContent = badge.experience;
  $("my-goal").textContent = goal || "None added yet";
  $("my-goal").classList.toggle("long", goal.length > 60);
  $("my-skills").replaceChildren(orNone(badge.skills));
  $("my-interests").replaceChildren(orNone(interests));
  $("my-status").textContent = badge.ribbon.text;

  // One dot for everything on their record.
  const record = [badge.skills, me.hackathons, me.projects, me.prizes, me.network.teammates];
  const dots = record.reduce((total, list) => total + list.length, 0);
  drawFingerprint($("fingerprint"), badge.name, dots,
    `${badge.name}’s fingerprint. It has ${dots} ${dots === 1 ? "dot" : "dots"}, one for each skill, hackathon, project, prize and past teammate.`);
}

// ---------- The record ----------

// One column: a big count, what it counts, and the actual things.
function makeCount(items, one, many) {
  const column = make("div", "count");
  const title = make("h3");
  title.append(make("b", "", items.length), ` ${items.length === 1 ? one : many}`);

  const list = make("ul");
  for (const item of items) list.append(make("li", "", item));
  if (!items.length) list.append(make("li", "none", "None yet"));

  column.append(title, list);
  return column;
}

function makeSkillGroup(title, meaning, skills, className) {
  const group = make("div", `skill-group ${className}`);
  const heading = make("h3", "", title);
  heading.append(" ", make("small", "", meaning));
  group.append(heading, skills.length ? makeTags(skills) : make("p", "none", "None"));
  return group;
}

function showRecord() {
  const counts = make("div", "counts");
  counts.append(
    makeCount(me.hackathons, "hackathon attended", "hackathons attended"),
    makeCount(me.projects.map((p) => p.name), "project", "projects"),
    makeCount(me.prizes.map((p) => `${p.prize} (${p.project})`), "prize", "prizes"),
    makeCount(me.network.teammates, "past teammate", "past teammates"),
  );

  const skills = make("div", "skill-groups");
  skills.append(
    makeSkillGroup("Proven", "done on a past project", me.skills.proven, "proven"),
    makeSkillGroup("Listed", "no project yet", me.skills.listed, "listed"),
  );
  $("record").append(counts, skills);
}

// ---------- Best matches ----------

// "via Maya", or why there's nobody to name.
function whoConnects(match) {
  const between = match.path.slice(0, -1).map((string) => string.to);
  if (between.length) return `via ${joinNames(between)}`;
  if (match.is_new) return "new here";
  return match.path.length ? `built ${match.path[0].project} with you` : "no shared teammates yet";
}

function makeArrow() {
  const arrow = makeSvg("svg", { class: "arrow", viewBox: "0 0 26 16", "aria-hidden": "true" });
  arrow.append(makeSvg("path", { d: "M1 8h23M17 1l7 7-7 7" }));
  return arrow;
}

function makeMatchRow(match) {
  const row = make("button", "match");
  row.type = "button";
  row.setAttribute("aria-pressed", "false");
  row.addEventListener("click", () => selectMatch(match, row));

  const about = make("span");
  about.append(make("span", "skills", match.badge.skills.join(" / ")), make("span", "via", whoConnects(match)));
  // New people have no score, so the space stays empty instead of looking low.
  const score = match.score === null ? make("span") : make("span", "score", `${match.score}%`);
  row.append(make("span", "name", match.badge.name), about, score, makeArrow());

  const item = make("li");
  item.append(row);
  return item;
}

// Show how you're connected to the match that was picked.
function selectMatch(match, row) {
  for (const other of document.querySelectorAll(".match")) other.setAttribute("aria-pressed", String(other === row));
  showConnection(match);
  drawNetwork(match.path); // light up the same path in the network
}

let latestSearch = 0;

async function showMatches(request) {
  const search = ++latestSearch;
  showMessage($("matches-for"), request && `For “${request}”`);
  $("placeholder-note").hidden = true;
  $("matches-list").replaceChildren();
  $("connection").hidden = true;
  showMessage($("matches-message"), "Looking for teammates…");

  let matches = [];
  let error = null;
  try {
    matches = await getData(`/api/me/matches?request=${encodeURIComponent(request)}`);
  } catch (problem) {
    error = problem;
  }
  if (search !== latestSearch) return; // a newer search has started

  if (error) showMessage($("matches-message"), error.message, true);
  else showMessage($("matches-message"), matches.length ? "" : "No matches right now. Try asking for a different skill.");

  $("placeholder-note").hidden = !matches.some((match) => match.placeholder);
  $("matches-list").replaceChildren(...matches.map(makeMatchRow));
  fitNames($("matches-list"));
  $("connection").hidden = !matches.length;
  if (matches.length) selectMatch(matches[0], document.querySelector(".match")); // start with the best one
}

// ---------- Connection ----------

// You, then each project and person on the way to them.
function makeChain(path) {
  const chain = make("ol", "chain");
  const addStep = (text, className) => {
    const step = make("li");
    step.append(make("span", className, text));
    chain.append(step);
  };
  addStep(path[0].from, "you");
  for (const string of path) {
    addStep(string.project, "project-step");
    addStep(string.to, "");
  }
  return chain;
}

function showConnection(match) {
  const name = match.badge.name;
  const path = match.path.length
    ? makeChain(match.path)
    : make("p", "no-path", `No connection yet. You and ${name} haven’t worked with any of the same people.`);

  const reasons = make("div", "reasons");
  const list = make("ul");
  for (const reason of match.reasons) list.append(make("li", "", reason));
  reasons.append(make("h3", "", `Why ${name}`), list);

  const message = make("button", "quiet", `Message ${name}`);
  message.type = "button";
  message.addEventListener("click", () => openMessage(match));

  const why = make("div", "why");
  why.append(reasons, message);
  $("connection-content").replaceChildren(path, why);
}

// ---------- Your network ----------

function showNetwork() {
  const { teammates, their_teammates: second, strings } = me.network;

  if (!teammates.length) {
    $("network-intro").textContent =
      "No strings yet. Finish a project with a teammate and your first one shows up here.";
    $("network-box").hidden = true;
    return;
  }

  $("network-intro").textContent = second.length
    ? "You, the people you’ve built with, and the people they’ve built with. The words are the projects they share."
    : "You and the people you’ve built with. The words are the projects you share.";

  const picture = makeSvg("svg", { role: "img", "aria-label": describeStrings(strings) });
  $("network-box").append(picture);
  drawNetwork([]);
}

// Three columns: you, your teammates, and their teammates.
function drawNetwork(bright) {
  const picture = $("network-box").querySelector("svg");
  if (!picture) return;
  const { teammates, their_teammates: second, strings } = me.network;

  const height = Math.max(150, 85 * Math.max(teammates.length, second.length));
  picture.setAttribute("viewBox", `0 0 800 ${height}`);

  const places = { [me.badge.name]: { x: 8, y: height / 2, anchor: "start" } };
  const addColumn = (names, x, anchor) => names.forEach((name, i) => {
    places[name] = { x, y: (height * (i + 0.5)) / names.length, anchor };
  });
  addColumn(teammates, second.length ? 400 : 792, second.length ? "middle" : "end");
  addColumn(second, 792, "end");
  drawStrings(picture, places, strings, bright, 150, 150);
}

// ---------- Past projects ----------

function makeProject(project) {
  const item = make("li", "project");
  item.append(make("h3", "", project.name), make("p", "", project.idea));

  const facts = make("dl");
  const addFact = (label, value) => {
    if (value) facts.append(make("dt", "", label), make("dd", "", value));
  };
  const others = project.teammates.length ? `with ${joinNames(project.teammates)}` : "";
  addFact("Role", [project.role, others].filter(Boolean).join(", "));
  addFact("Result", [project.result, project.hackathon].filter(Boolean).join(" at "));
  addFact("Feedback", project.feedback);
  item.append(facts);
  return item;
}

function showProjects() {
  if (!me.projects.length) {
    $("projects").append(make("p", "", "No projects yet. They’ll show up here after your first hackathon."));
    return;
  }
  const list = make("ul", "projects");
  list.append(...me.projects.map(makeProject));
  $("projects").append(list);
}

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

$("ask-form").addEventListener("submit", (event) => {
  event.preventDefault();
  const request = $("ask-text").value.trim();
  if (!request) {
    showMessage($("ask-error"), "Type who you need first, like “backend” or “design”.");
    $("ask-text").focus();
    return;
  }
  $("ask").close();
  showMatches(request);
  $("matches").scrollIntoView();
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

  showMe();
  showRecord();
  $("ask-text").value = me.request;
  showNetwork();
  showProjects();
  fitNames($("my-card"));
  showMatches(me.request); // carries on by itself, so slow matches don't hold up the page
}

window.addEventListener("resize", () => {
  fitNames($("my-card"));
  fitNames($("matches-list"));
});
