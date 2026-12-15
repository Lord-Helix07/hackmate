// The small panel about someone on the map who isn't the selected match. It opens when
// you hover over them, tab to them, or click them, and stays clear of the lit path.

let shownFor = null; // the person on the map the panel is open for
let pinned = null; // the one that was clicked, so it stays open

function fillDetails(name) {
  const person = people[name];
  const facts = make("dl");
  const addFact = (label, value) => {
    if (value) facts.append(make("dt", "", label), make("dd", "", value));
  };
  addFact("Today", person.status);
  addFact("Skills", person.skills.join(", "));
  addFact("Interests", person.interests.join(", "));
  addFact("Built", person.projects.map((p) => (p.role ? `${p.name} (${p.role})` : p.name)).join(", "));

  $("details").replaceChildren(make("h3", "", name), facts);
  if (!person.has_card) $("details").append(make("p", "note", "No HackMate card yet."));
}

// Try spots all over the page and keep the best: never on the lit path, then not on
// what you're pointing at, then on screen, then off other words, then close by.
function placeDetails() {
  const panel = $("details");
  const home = $("home").getBoundingClientRect();
  const { offsetWidth: width, offsetHeight: height } = panel;
  const target = shownFor.getBoundingClientRect();
  const gap = 5; // keep a little space around the lit path
  const lit = litAreas($("map")).map((a) => ({ left: a.left - gap, right: a.right + gap, top: a.top - gap, bottom: a.bottom + gap }));
  const others = [...document.querySelectorAll(".person:not(.lit), .match, #why > *, .hero > *")].map((e) => e.getBoundingClientRect());
  const screen = { left: 8, top: 8, right: innerWidth - 8, bottom: innerHeight - 8 };

  let best = null;
  const tryAt = (left, top) => {
    const spot = { left, top, right: left + width, bottom: top + height };
    const apartX = Math.max(0, spot.left - target.right, target.left - spot.right);
    const apartY = Math.max(0, spot.top - target.bottom, target.top - spot.bottom);
    const cost = lit.filter((area) => overlap(spot, area)).length * 1e7
      + (overlap(spot, target) ? 1e6 : 0)
      + (width * height - overlap(spot, screen)) * 10
      + others.filter((area) => overlap(spot, area)).length * 100
      + Math.hypot(apartX, apartY);
    if (!best || cost < best.cost) best = { left, top, cost };
  };

  const lastLeft = home.right - width - 8;
  const lastTop = home.bottom - height - 8;
  for (let left = home.left + 8; left < lastLeft + 16; left += 16) {
    for (let top = home.top + 8; top < lastTop + 16; top += 16) {
      tryAt(Math.min(left, lastLeft), Math.min(top, lastTop));
    }
  }

  panel.style.left = `${best.left - home.left}px`;
  panel.style.top = `${best.top - home.top}px`;
}

function showDetails(element) {
  hideDetails();
  if (!element?.isConnected || !people[element.dataset.person]) return;
  shownFor = element;
  element.setAttribute("aria-describedby", "details");
  fillDetails(element.dataset.person);
  $("details").hidden = false;
  placeDetails();
}

function hideDetails() {
  shownFor?.removeAttribute("aria-describedby");
  shownFor = null;
  $("details").hidden = true;
}

const personAt = (event) => event.target.closest?.("[data-person]");

$("map").addEventListener("pointerover", (event) => {
  const element = personAt(event);
  if (element && element !== shownFor) showDetails(element);
});

$("map").addEventListener("pointerout", (event) => {
  if (personAt(event)) showDetails(pinned);
});

$("map").addEventListener("focusin", (event) => {
  const element = personAt(event);
  if (element?.matches(":focus-visible")) showDetails(element);
});

$("map").addEventListener("focusout", (event) => {
  const element = personAt(event);
  if (!element) return;
  if (pinned === element) pinned = null;
  if (shownFor === element) hideDetails();
});

// A click keeps the panel open until you click somewhere else.
document.addEventListener("click", (event) => {
  pinned = personAt(event) || null;
  showDetails(pinned);
});

document.addEventListener("keydown", (event) => {
  if (event.key !== "Escape") return;
  pinned = null;
  hideDetails();
});
