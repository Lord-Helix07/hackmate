// Your page, after you log in. strings.js draws the map, and details.js has the small
// panel for people on it.

let me; // this person's data, once it has loaded
let people = {}; // details for everyone on the map: { Maya: { skills, interests, ... } }
let chosen = null; // the selected match

// ---------- The top: you ----------

function showMe() {
  const { badge } = me;
  $("event").textContent = me.event;
  $("my-name").textContent = badge.name;
  $("my-experience").textContent = badge.experience;
  $("my-goal").textContent = me.goal || "None added yet";
  $("my-skills").textContent = badge.skills.join(", ") || "None added yet";
  $("my-interests").textContent = me.interests.join(", ") || "None added yet";
  $("my-status").textContent = badge.ribbon.text;
  $("looking").textContent = me.looking;

  // One dot for everything on their record.
  const record = [badge.skills, me.hackathons, me.projects, me.prizes, me.teammates];
  const dots = record.reduce((total, list) => total + list.length, 0);
  drawFingerprint($("fingerprint"), badge.name, dots,
    `${badge.name}’s fingerprint. It has ${dots} ${dots === 1 ? "dot" : "dots"}, one for each skill, hackathon, project, prize and past teammate.`);
}

// Keep the count of people looking for a team up to date while the page is open.
setInterval(async () => {
  if (!me || document.hidden) return;
  const news = await getData("/api/me/looking").catch(() => null);
  if (news) $("looking").textContent = news.text;
}, 15000);

// ---------- Best matches ----------

// "via Maya", or nothing if nobody connects you.
function whoConnects(match) {
  const between = match.path.slice(0, -1).map((string) => string.to);
  if (between.length > 3) return `via ${between[0]} and ${between.length - 1} others`; // the map shows them all
  return between.length ? `via ${joinNames(between)}` : "";
}

function makeArrow() {
  const arrow = makeSvg("svg", { class: "arrow", viewBox: "0 0 26 16", "aria-hidden": "true" });
  arrow.append(makeSvg("path", { d: "M1 8h23M17 1l7 7-7 7" }));
  return arrow;
}

function makeMatchRow(match) {
  const row = make("button", "match");
  row.type = "button";
  row.dataset.name = match.badge.name;
  row.addEventListener("click", () => selectMatch(match));

  const about = make("span", "about");
  about.append(make("span", "skills", match.badge.skills.join(", ")), make("span", "proof", match.proof));
  if (whoConnects(match)) about.append(make("span", "via", whoConnects(match)));
  // New people have no score, so the space stays empty instead of looking low.
  const score = match.score === null ? make("span") : make("span", "score", `${match.score}%`);
  row.append(make("span", "name", match.badge.name), score, makeArrow(), about);

  const item = make("li");
  item.append(row);
  return item;
}

function selectMatch(match) {
  chosen = match;
  for (const row of document.querySelectorAll(".match")) {
    row.setAttribute("aria-pressed", String(row.dataset.name === match.badge.name));
  }
  showWhy(match);
  showNetwork();
}

let latestSearch = 0;

async function showMatches(request) {
  const search = ++latestSearch;
  // Only say what was searched for if they typed something themselves.
  showMessage($("matches-for"), request === me.request ? "" : `For “${request}”`);
  $("placeholder-note").hidden = true;
  $("matches-list").replaceChildren();
  showMessage($("matches-message"), "Looking for teammates…");
  chosen = null;
  $("why").replaceChildren();
  showNetwork();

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

  people = Object.assign({}, me.people, ...matches.map((match) => match.people));
  $("placeholder-note").hidden = !matches.some((match) => match.placeholder);
  $("matches-list").replaceChildren(...matches.map(makeMatchRow));
  fitNames($("matches-list"));
  if (matches.length) selectMatch(matches[0]); // start with the best one
}

// ---------- The network map ----------

// The path to the selected match, and your direct teammates.
function showNetwork() {
  const path = chosen ? chosen.path : [];
  const empty = !path.length && !me.teammates.length;
  $("no-path").hidden = !chosen || path.length > 0;
  $("network").classList.toggle("empty", empty);
  $("network-words").textContent = describeStrings(path);
  hideDetails(); // in details.js
  if (empty) {
    $("map").replaceChildren();
    return;
  }

  drawMap($("map"), { start: me.badge.name, path, teammates: me.teammates, openProject: showProject });
  // You and the match are already on the page, so only the others open a small panel.
  for (const button of document.querySelectorAll(".person")) {
    const name = button.textContent;
    if (name === me.badge.name || name === chosen?.badge.name) button.disabled = true;
    else button.dataset.person = name;
  }
}

// ---------- The "Why" panel ----------

function makeFacts(facts) {
  const list = make("dl", "facts");
  for (const [label, value] of facts) {
    if (value) list.append(make("dt", "", label), make("dd", "", value));
  }
  return list;
}

// Why this person fits, and a message to send them.
function showWhy(match) {
  const name = match.badge.name;
  const top = make("div", "why-top");
  const title = make("h2", "name", `Why ${name}`);
  title.id = "why-title";
  top.append(title);
  if (match.score !== null) top.append(make("span", "score", `${match.score}% match`));

  const parts = [top, make("p", "status", match.status),
    makeFacts([["Skills", match.badge.skills.join(", ")], ["Goal", match.goal]])];

  if (match.reasons.length) {
    const reasons = make("ul", "reasons");
    for (const reason of match.reasons) reasons.append(make("li", "", reason));
    parts.push(reasons);
  }
  if (match.quote) {
    const quote = make("figure");
    quote.append(make("blockquote", "", `“${match.quote.text}”`), make("figcaption", "", match.quote.from));
    parts.push(quote);
  }

  $("why").replaceChildren(...parts, makeDraft(match));
  fitNames($("why"));
}

// A message they can change and copy.
function makeDraft(match) {
  const form = make("form", "draft");
  const label = make("label", "", "Your message");
  const text = make("textarea");
  text.id = label.htmlFor = "draft";
  text.value = match.message;
  const copy = make("button", "main-button", "Copy message");
  const problem = make("p", "field-error");
  problem.setAttribute("role", "alert");
  problem.hidden = true;

  text.addEventListener("input", () => {
    match.message = text.value; // so it's still there if they look at someone else
    copy.textContent = "Copy message"; // the copied version is out of date
  });

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    try {
      await navigator.clipboard.writeText(text.value);
      copy.textContent = "Copied";
      problem.hidden = true;
    } catch {
      text.select();
      showMessage(problem, "Your browser blocked copying. Press Ctrl+C instead.");
    }
  });

  form.append(label, text, copy, problem);
  return form;
}

// A project from the map. Selecting a match brings the person back.
function showProject(name, button) {
  const project = chosen.projects[name];
  for (const other of document.querySelectorAll(".project-label button")) {
    other.setAttribute("aria-pressed", String(other === button));
  }

  const title = make("h2", "name", project.name);
  title.id = "why-title";
  const builders = project.built_by.map((b) => (b.role ? `${b.name} (${b.role})` : b.name));
  const parts = [title];
  if (project.idea) parts.push(make("p", "idea", project.idea));
  parts.push(makeFacts([["Hackathon", project.hackathon], ["Result", project.result], ["Built by", joinNames(builders)]]));
  $("why").replaceChildren(...parts);
  fitNames($("why"));
}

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
  $("matches").scrollIntoView({ block: "nearest" });
});

// It closes from its button, or by clicking outside it.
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
  people = me.people;
  document.title = `${me.badge.name} | HackMate`;
  $("home").hidden = false;
  document.body.classList.add("in"); // dims the moving lines

  showMe();
  $("ask-text").value = me.request;
  fitNames($("my-card"));
  showMatches(me.request); // carries on by itself, so slow matches don't hold up the page
}

// Draw the map again whenever the window changes size.
let drawnSize = "";
new ResizeObserver(() => {
  const size = `${$("network").clientWidth} ${$("network").clientHeight}`;
  if (!me || size === drawnSize) return;
  drawnSize = size;
  fitNames($("home"));
  showNetwork();
}).observe($("network"));
