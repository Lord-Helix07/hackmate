// Shared by every script: small helpers and the parts every badge is made of.
//
// Safety rule for all our JavaScript: names and other text always go on the page
// with textContent, never innerHTML. That way, text can never run as code.

// Each skill has its own sticker color in style.css. Anything else gets a plain one.
const KNOWN_SKILLS = [
  "frontend", "backend", "design", "data",
  "machine learning", "mobile", "cloud", "hardware",
];

// ---------- Small helpers ----------

const $ = (id) => document.getElementById(id);

// Make an element: make("p", "goal", "Launch an app")
function make(tag, className, text) {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (text !== undefined && text !== null) element.textContent = text;
  return element;
}

// ["Maya", "Alex", "Kai"] -> "Maya, Alex, and Kai"
function joinNames(names) {
  return new Intl.ListFormat("en").format(names);
}

// Ask our server for data, or send it some. If it fails, throw an error with a
// clear message. error.field is the box to fix, when there is one.
async function getData(address, send) {
  let response;
  try {
    response = await fetch(address, send && {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(send),
    });
  } catch {
    throw new Error("Can't reach the HackMate server. Check that it's still running, then reload this page.");
  }
  const data = await response.json().catch(() => null);
  if (!response.ok || data === null) {
    const error = new Error(data?.error || "Something went wrong on the server. Reload the page to try again.");
    error.field = data?.field;
    throw error;
  }
  return data;
}

// Show a message in an element, or hide the element if there's no text.
function showMessage(element, text, isError = false) {
  element.textContent = text;
  element.hidden = !text;
  element.classList.toggle("error", isError);
}

// Names are measured to fit, so the font has to be ready first.
function fontReady() {
  return document.fonts.load("800 80px Anybody").catch(() => {});
}

// ---------- Badge parts ----------

function makeStickers(skills) {
  const list = make("ul", "stickers");
  for (const skill of skills) {
    const sticker = make("li", "sticker", skill);
    if (KNOWN_SKILLS.includes(skill)) sticker.dataset.skill = skill;
    list.append(sticker);
  }
  return list;
}

function makeRibbon(text, kind) {
  const element = make("p", "ribbon", text);
  element.dataset.kind = kind;
  return element;
}

function makeName(tag, text) {
  const name = make(tag, "name");
  name.append(make("span", "", text));
  return name;
}

// Stretch or squeeze each name until it fills its badge.
// The Anybody font can go from 50% to 150% of its normal width.
function fitNames(root = document) {
  for (const name of root.querySelectorAll(".name")) {
    const room = name.clientWidth;
    if (!room) continue;
    const text = name.firstElementChild;
    name.style.fontSize = "";

    let narrow = 50;
    let wide = 150;
    for (let i = 0; i < 8; i++) {
      const middle = (narrow + wide) / 2;
      name.style.fontStretch = `${middle}%`;
      if (text.offsetWidth > room) wide = middle;
      else narrow = middle;
    }
    name.style.fontStretch = `${narrow}%`;

    // A very long name can still be too wide, so make the letters smaller.
    if (text.offsetWidth > room) {
      const size = parseFloat(getComputedStyle(name).fontSize);
      name.style.fontSize = `${size * room / text.offsetWidth}px`;
    }
  }
}
