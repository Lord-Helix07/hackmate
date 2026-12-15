// Your page, after you log in.

let me; // this person's data, once it has loaded

// ---------- Left column: your card ----------

function showMyCard() {
  const { badge, interests, goal } = me;
  const facts = make("dl");
  const addFact = (label, value) => facts.append(make("dt", "", label), make("dd", "", value || "None added yet"));
  addFact("Interests", joinNames(interests));
  addFact("Goal", goal);
  addFact("Today", badge.ribbon.text);

  $("my-details").append(
    make("h1", "name", badge.name),
    make("p", "experience", badge.experience),
    makeTags(badge.skills),
    facts,
  );
}

// ---------- The record ----------

// One column: a big count, what it counts, and the actual things.
function makeCount(items, one, many) {
  const column = make("div", "count");
  const title = make("h2");
  title.append(make("b", "", items.length), ` ${items.length === 1 ? one : many}`);

  const list = make("ul");
  for (const item of items) list.append(make("li", "", item));
  if (!items.length) list.append(make("li", "none", "None yet"));

  column.append(title, list);
  return column;
}

function makeSkillGroup(title, meaning, skills, className) {
  const group = make("div", `skill-group ${className}`);
  const heading = make("h2", "", title);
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

function scoreText(match) {
  if (match.is_new) return "New here";
  return match.score === null ? "No score yet" : `${match.score}% match`;
}

// Everyone on the string between you and them.
function whoConnects(match) {
  const between = match.path.slice(0, -1).map((string) => string.to);
  return between.length ? `Through ${joinNames(between)}` : "No shared teammates yet";
}

function makeMatchCard(match) {
  const button = make("button", "glass match");
  button.type = "button";
  button.addEventListener("click", () => openMatch(match));
  button.append(
    make("span", "name", match.badge.name),
    make("span", "connects", whoConnects(match)),
    makeTags(match.badge.skills),
    make("span", "score", scoreText(match)),
  );

  const item = make("li");
  item.append(button);
  return item;
}

let latestSearch = 0;

async function showMatches(request) {
  const search = ++latestSearch;
  showMessage($("matches-for"), request && `For “${request}”`);
  $("placeholder-note").hidden = true;
  $("matches-list").replaceChildren();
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
  $("matches-list").replaceChildren(...matches.map(makeMatchCard));
  fitNames($("matches-list"));
  drawNetwork(matches[0]?.path || []); // light up the way to the best match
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
  const item = make("li", "glass project");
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

// ---------- Window: one match, up close ----------

// The string from you to them, through everyone who connects you.
function makeConnection(match) {
  const picture = makeSvg("svg", { role: "img", viewBox: "0 0 880 84", "aria-label": describeStrings(match.path) });
  const box = make("div", "connection");
  box.append(picture);

  const names = [match.path[0].from, ...match.path.map((string) => string.to)];
  const gap = 864 / (names.length - 1);
  const places = {};
  names.forEach((name, i) => {
    const anchor = i === 0 ? "start" : i === names.length - 1 ? "end" : "middle";
    places[name] = { x: 8 + gap * i, y: 52, anchor };
  });
  const widestName = Math.min(200, gap * 0.55);
  return { box, draw: () => drawStrings(picture, places, match.path, match.path, widestName, gap * 0.9, true) };
}

// A Message button that turns into a draft you can edit and copy.
function makeMessageArea(match) {
  const area = make("div", "message-area");
  const open = make("button", "main-button", `Message ${match.badge.name}`);
  open.type = "button";

  open.addEventListener("click", () => {
    const label = make("label", "", "Your message. Change anything you like.");
    const text = make("textarea");
    text.id = label.htmlFor = "draft";
    text.value = match.message;
    text.rows = 5;

    const copy = make("button", "main-button", "Copy message");
    copy.type = "button";
    const status = make("p", "copy-status");
    status.setAttribute("role", "status");

    // After an edit, the copied version is out of date.
    text.addEventListener("input", () => {
      copy.textContent = "Copy message";
      status.textContent = "";
    });

    copy.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(text.value);
        copy.textContent = "Copied";
        status.textContent = `Now paste it wherever you chat with ${match.badge.name}.`;
      } catch {
        text.select();
        status.textContent = "Your browser blocked copying. The message is selected, so press Ctrl+C.";
      }
    });

    area.replaceChildren(label, text, copy, status);
    text.focus();
  });

  area.append(open);
  return area;
}

function openMatch(match) {
  const name = make("h2", "name", match.badge.name);
  name.id = "match-name";
  const top = make("div", "match-top");
  top.append(name, make("p", "score", scoreText(match)), makeTags(match.badge.skills));

  const content = [top];
  let drawConnection = () => {};
  if (match.path.length) {
    const connection = makeConnection(match);
    drawConnection = connection.draw;
    content.push(connection.box);
  } else {
    content.push(make("p", "no-path", "No string between you yet. You haven’t shared a teammate."));
  }

  const reasons = make("div", "reasons");
  const list = make("ul");
  for (const reason of match.reasons) list.append(make("li", "", reason));
  reasons.append(make("h3", "", `Why ${match.badge.name}`), list);

  if (match.placeholder) {
    reasons.append(make("p", "note", "Placeholder match until Cognee is connected."));
  }

  const columns = make("div", "match-columns");
  columns.append(reasons, makeMessageArea(match));
  content.push(columns);

  $("match-content").replaceChildren(...content);
  $("match").showModal();
  $("match").scrollTop = 0;

  // These measure words, so the window has to be open first.
  fitNames($("match"));
  drawConnection();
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

  showMyCard();
  showRecord();
  $("matches-title").textContent = `Best matches at ${me.event}`;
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
