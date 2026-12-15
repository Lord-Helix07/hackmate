// The start of the app: lock screen, login, and the move to your page.
// The big badge flips over to change what's on it. Its three faces are
// "lock" (the clock), "login", and "create" (the form, in create.js).

const gateBadge = $("gate-badge");
const calm = matchMedia("(prefers-reduced-motion: reduce)"); // asks for less movement

// ---------- The live clock ----------

let shownTime = "";

function showClock() {
  const now = new Date();
  const parts = new Intl.DateTimeFormat([], { hour: "numeric", minute: "2-digit" }).formatToParts(now);
  const part = (type) => parts.find((p) => p.type === type).value;
  const time = `${part("hour")}:${part("minute")}`;

  // The two dots blink once a second, so you can see it's running.
  $("clock").classList.toggle("tick", now.getSeconds() % 2 === 1);
  if (time === shownTime) return;
  shownTime = time;

  const text = make("span");
  text.append(part("hour"), make("i", "", ":"), part("minute"));
  $("clock").replaceChildren(text);
  $("date").textContent = now.toLocaleDateString([], { weekday: "long", month: "long", day: "numeric" });
  fitNames($("face-lock"));
}

setInterval(showClock, 250);

// ---------- Flipping the badge ----------

let flipping = false;

async function flipTo(face) {
  flipping = true;
  const turn = async (from, to, timing) => {
    if (calm.matches) return;
    const angle = (degrees) => ({ transform: `perspective(1800px) rotateY(${degrees}deg)` });
    await gateBadge.animate([angle(from), angle(to)], timing).finished;
  };

  await turn(0, 90, { duration: 180, easing: "ease-in" });
  gateBadge.dataset.face = face;
  for (const name of ["lock", "login", "create"]) $(`face-${name}`).hidden = name !== face;
  $("gate-ribbon").hidden = face !== "lock";
  $("gate").scrollTop = 0;
  await turn(-90, 0, { duration: 260, easing: "ease-out" });
  flipping = false;
}

// ---------- Lock screen ----------

async function unlock() {
  if (flipping || gateBadge.dataset.face !== "lock" || $("gate").hidden) return;
  await flipTo("login");
  $("login-name").focus();
}

$("gate").addEventListener("click", unlock);

document.addEventListener("keydown", (event) => {
  // Leave shortcuts like Ctrl+R and F11 (full screen) alone.
  const shortcut = event.ctrlKey || event.altKey || event.metaKey || /^F\d+$/.test(event.key);
  const onlyHelper = ["Shift", "CapsLock", "Control", "Alt", "AltGraph", "Meta"].includes(event.key);
  if (shortcut || onlyHelper || $("gate").hidden || gateBadge.dataset.face !== "lock") return;
  event.preventDefault(); // so the key isn't typed into the login box
  unlock();
});

// ---------- Log in ----------

let busy = false;

$("login-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  if (busy) return;
  busy = true;
  showMessage($("login-error"), "");
  try {
    await getData("/api/login", { name: $("login-name").value });
    await enter();
  } catch (error) {
    showMessage($("login-error"), error.message);
    $("login-name").select();
  }
  busy = false;
});

$("start-create").addEventListener("click", async () => {
  if (flipping) return;
  try {
    await openCreate($("login-name").value); // in create.js
  } catch (error) {
    showMessage($("login-error"), error.message);
  }
});

$("log-out").addEventListener("click", async () => {
  await getData("/api/logout", {}).catch(() => {});
  location.reload();
});

// ---------- From the login to your page ----------

// Your card comes into focus in the middle, then slides into place
// while your matches come into focus beside it.
async function enter() {
  await showHome(); // in home.js

  if (!calm.matches) {
    const side = $("side").getBoundingClientRect();
    const toMiddle = innerWidth / 2 - (side.left + side.width / 2);
    const ease = { easing: "cubic-bezier(.3, 0, .2, 1)", fill: "backwards" };
    const middle = `translateX(${toMiddle}px)`;

    $("side").animate([
      { transform: `${middle} scale(.94)`, filter: "blur(26px)", opacity: 0 },
      { transform: `${middle} scale(1)`, filter: "blur(0)", opacity: 1, offset: 0.5 },
      { transform: `${middle} scale(1)`, filter: "blur(0)", opacity: 1, offset: 0.68 },
      { transform: "none", filter: "blur(0)", opacity: 1 },
    ], { duration: 2000, delay: 200, ...ease });
    $("main").animate([
      { filter: "blur(22px)", opacity: 0 },
      { filter: "blur(0)", opacity: 1 },
    ], { duration: 800, delay: 1800, ...ease });

    $("hang").animate([{ transform: "none" }, { transform: "translateY(-120vh)" }],
      { duration: 500, easing: "ease-in", fill: "forwards" });
    await $("gate").animate([{ opacity: 1 }, { opacity: 0 }],
      { duration: 700, delay: 200, fill: "forwards" }).finished;
  }

  $("gate").hidden = true;
  $("my-badge").focus({ preventScroll: true });
}

// ---------- Start ----------

async function start() {
  await fontReady();
  const session = await getData("/api/session").catch(() => null);
  if (session?.logged_in) {
    // Reloading the page keeps you logged in.
    try {
      await showHome();
      return;
    } catch {
      // Fall back to the lock screen.
    }
  }
  $("gate").hidden = false;
  shownTime = ""; // measure the clock again, now that it's visible
  showClock();
}

window.addEventListener("resize", () => fitNames($("face-lock")));
start();
