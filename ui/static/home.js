// One person's home page, from top to bottom.

const $ = (id) => document.getElementById(id);

// The id is the last part of the address: /people/sam -> sam
const personId = location.pathname.split("/").pop();
const dataAddress = `/api/people/${personId}`;

let me; // this person's data, once it has loaded

// ---------- Left column: the full badge ----------

function makeSection(title, text) {
  const section = make("section");
  section.append(make("h2", "", title), make("p", "", text));
  return section;
}

function showMyBadge() {
  const { badge, interests, goal } = me;
  const paper = make("div", "paper");
  paper.append(
    makeName("h1", badge.name),
    make("p", "experience", badge.experience),
    makeStickers(badge.skills),
    makeSection("Interests", joinNames(interests) || "None added yet"),
    makeSection("Goal", goal || "None added yet"),
  );
  $("my-badge").append(paper, makeRibbon(badge.ribbon.text, badge.ribbon.kind));
}

// ---------- Top right: the record ----------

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
  group.append(heading, skills.length ? makeStickers(skills) : make("p", "none", "None"));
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
  return between.length ? `Connected by ${joinNames(between)}` : "No shared teammates yet";
}

function makeMatchBadge(match) {
  const button = make("button", "badge");
  button.type = "button";
  button.addEventListener("click", () => openMatch(match));

  const paper = make("div", "paper");
  paper.append(
    makeName("p", match.badge.name),
    make("p", "connects", whoConnects(match)),
    makeStickers(match.badge.skills),
  );
  button.append(paper, makeRibbon(scoreText(match), match.is_new ? "new" : "looking"));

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
    matches = await getData(`${dataAddress}/matches?request=${encodeURIComponent(request)}`);
  } catch (problem) {
    error = problem;
  }
  if (search !== latestSearch) return; // a newer search has started

  if (error) showMessage($("matches-message"), error.message, true);
  else showMessage($("matches-message"), matches.length ? "" : "No matches right now. Try asking for a different skill.");

  $("placeholder-note").hidden = !matches.some((match) => match.placeholder);
  $("matches-list").replaceChildren(...matches.map(makeMatchBadge));
  fitNames($("matches-list"));
}

// ---------- Your network ----------

function showNetwork() {
  const { teammates, their_teammates: second, strings } = me.network;
  const myName = me.badge.name;

  if (!teammates.length) {
    $("network-intro").textContent =
      "No strings yet. Finish a project with a teammate and your first one shows up here.";
    $("network-scroller").hidden = true;
    return;
  }

  $("network-intro").textContent = second.length
    ? "First row: people you’ve built with. Second row: people they’ve built with. Each string is a project they share."
    : "These are the people you’ve built with. Each string is a project you share.";

  const badges = {};
  for (const names of [[myName], teammates, second]) {
    if (!names.length) continue;
    const row = make("ul", "network-row");
    for (const name of names) {
      badges[name] = makeMiniBadge(name);
      const item = make("li");
      item.append(badges[name]);
      // The strings are a picture, so say the same thing for screen readers.
      const ties = strings.filter((s) => s.to === name).map((s) => `built ${s.project} with ${s.from}`);
      if (ties.length) item.append(make("span", "hidden-text", joinNames(ties)));
      row.append(item);
    }
    $("network").append(row);
  }
  badges[myName].classList.add("me");

  const tied = strings.map((s) => ({ from: badges[s.from], to: badges[s.to], project: s.project }));
  // Draw now, and again whenever the space changes size.
  new ResizeObserver(() => {
    fitNames($("network"));
    drawStrings($("network"), tied, "hang");
  }).observe($("network"));
}

// ---------- Past projects ----------

function makeProject(project) {
  const item = make("li", "project paper-sheet");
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

// The row of badges and strings from you to them.
function makeConnection(match) {
  const names = [match.path[0].from, ...match.path.map((string) => string.to)];
  const badges = names.map(makeMiniBadge);
  badges[0].classList.add("me");

  const box = make("div", "chain");
  box.append(...badges);
  const scroller = make("div", "sideways");
  scroller.append(box);

  const strings = match.path.map((s, i) => ({ from: badges[i], to: badges[i + 1], project: s.project }));
  return { scroller, draw: () => drawStrings(box, strings, "arch") };
}

// A Message button that turns into a draft you can edit and copy.
function makeMessageArea(match) {
  const area = make("div", "message-area");
  const open = make("button", "big-button", `Message ${match.badge.name}`);
  open.type = "button";

  open.addEventListener("click", () => {
    const label = make("label", "", "Your message. Change anything you like.");
    const text = make("textarea");
    text.id = label.htmlFor = "draft";
    text.value = match.message;
    text.rows = 5;

    const copy = make("button", "big-button", "Copy message");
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
  const name = makeName("h2", match.badge.name);
  name.id = "match-name";
  const top = make("div", "match-top");
  top.append(name, makeRibbon(scoreText(match), match.is_new ? "new" : "looking"));

  const content = [top, makeStickers(match.badge.skills)];

  let drawConnection = () => {};
  if (match.path.length) {
    const connection = makeConnection(match);
    drawConnection = connection.draw;
    content.push(connection.scroller);
  } else {
    content.push(make("p", "no-path", "No string between you yet. You haven’t shared a teammate."));
  }

  const reasons = make("section", "reasons");
  const list = make("ul");
  for (const reason of match.reasons) list.append(make("li", "", reason));
  reasons.append(make("h3", "", `Why ${match.badge.name}`), list);

  if (match.placeholder) {
    reasons.append(make("p", "placeholder-note", "Placeholder match until Cognee is connected."));
  }

  const columns = make("div", "match-columns");
  columns.append(reasons, makeMessageArea(match));
  content.push(columns);

  $("match-content").replaceChildren(...content);
  $("match").showModal();
  $("match").scrollTop = 0;

  const fit = () => {
    fitNames($("match"));
    drawConnection();
  };
  fit();
  window.addEventListener("resize", fit);
  $("match").addEventListener("close", () => window.removeEventListener("resize", fit), { once: true });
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

// Both windows close from their button, or by clicking outside the paper.
for (const dialog of document.querySelectorAll("dialog")) {
  dialog.addEventListener("click", (event) => {
    if (event.target === dialog || event.target.closest("[data-close]")) dialog.close();
  });
}

// ---------- Start ----------

async function start() {
  await fontReady();
  try {
    me = await getData(dataAddress);
  } catch (error) {
    showMessage($("message"), error.message, true);
    return;
  }

  document.title = `${me.badge.name} | HackMate`;
  showMessage($("message"), "");
  $("home").hidden = false;

  showMyBadge();
  showRecord();
  $("matches-title").textContent = `Best matches at ${me.event}`;
  $("ask-text").value = me.request;
  showNetwork();
  showProjects();
  fitNames($("my-badge"));
  showMatches(me.request);
}

window.addEventListener("resize", () => {
  fitNames($("my-badge"));
  fitNames($("matches-list"));
});

start();
