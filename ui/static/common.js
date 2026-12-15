// Shared by every script: small helpers and the parts every card is made of.
//
// Safety rule for all our JavaScript: names and other text always go on the page
// with textContent, never innerHTML. That way, text can never run as code.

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
  return document.fonts.load('500 48px "Atkinson Hyperlegible Next"').catch(() => {});
}

// ---------- Names ----------

// Make long names smaller so they fit on one line. --smallest (set in the CSS next to
// .name) is how far they can shrink, like .5 for half size. After that they wrap.
function fitNames(root = document) {
  for (const name of root.querySelectorAll(".name")) {
    name.style.fontSize = "";
    name.style.whiteSpace = "nowrap";
    const style = getComputedStyle(name);
    const size = parseFloat(style.fontSize);
    const smallest = size * (parseFloat(style.getPropertyValue("--smallest")) || 0.5);
    const shrink = Math.min(1, name.clientWidth / name.scrollWidth);
    name.style.whiteSpace = "";
    if (shrink < 1) name.style.fontSize = `${Math.max(smallest, size * shrink * 0.98)}px`;
  }
}
