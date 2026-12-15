// The start of the app: lock screen, login, and the move to your page.
// The gate shows one of three faces: "lock" (the clock), "login", and
// "create" (the form, in create.js).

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
  $("clock").replaceChildren(part("hour"), make("i", "", ":"), part("minute"));
  $("date").textContent = now.toLocaleDateString([], { weekday: "long", month: "long", day: "numeric" });
}

setInterval(showClock, 250);

// ---------- The name types itself out ----------

function typeName() {
  const word = "HackMate";
  const finish = () => $("hint").classList.remove("wait");
  if (calm.matches) {
    $("typed").textContent = word;
    $("caret").classList.add("off");
    finish();
    return;
  }

  let letters = 0;
  const next = () => {
    letters += 1;
    $("typed").textContent = word.slice(0, letters);
    if (letters < word.length) {
      setTimeout(next, letters === 4 ? 420 : 170); // a short pause after "Hack"
    } else {
      finish();
      setTimeout(() => $("caret").classList.add("off"), 2200);
    }
  };
  setTimeout(next, 700);
}

// ---------- Changing between lock, login and create ----------

let changing = false;

async function showFace(face) {
  changing = true;
  const fade = async (element, from, to, time) => {
    if (calm.matches) return;
    const look = (clear) => ({ opacity: clear, filter: `blur(${clear ? 0 : 12}px)` });
    await element.animate([look(from), look(to)], { duration: time, easing: "ease-out" }).finished;
  };

  await fade($(`face-${$("gate").dataset.face}`), 1, 0, 160);
  $("gate").dataset.face = face;
  for (const name of ["lock", "login", "create"]) $(`face-${name}`).hidden = name !== face;
  $("gate").scrollTop = 0;
  fade($(`face-${face}`), 0, 1, 380);
  changing = false;
}

// ---------- Lock screen ----------

async function unlock() {
  if (changing || $("gate").dataset.face !== "lock" || $("gate").hidden) return;
  await showFace("login");
  $("login-name").focus();
}

$("gate").addEventListener("click", unlock);

document.addEventListener("keydown", (event) => {
  // Leave shortcuts like Ctrl+R and F11 (full screen) alone.
  const shortcut = event.ctrlKey || event.altKey || event.metaKey || /^F\d+$/.test(event.key);
  const onlyHelper = ["Shift", "CapsLock", "Control", "Alt", "AltGraph", "Meta"].includes(event.key);
  if (shortcut || onlyHelper || $("gate").hidden || $("gate").dataset.face !== "lock") return;
  event.preventDefault(); // so the key isn't typed into the login box
  unlock();
});

// ---------- Log in ----------

let busy = false;

$("face-login").addEventListener("submit", async (event) => {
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
  if (changing) return;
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

// The blur clears from your card first, then from your matches and the rest.
async function enter() {
  await showHome(); // in home.js

  if (!calm.matches) {
    const clear = [{ filter: "blur(18px)", opacity: 0 }, { filter: "blur(0)", opacity: 1 }];
    const slow = { duration: 1100, easing: "ease-out", fill: "backwards" };
    $("my-card").animate(clear, { ...slow, delay: 200 });
    $("main").animate(clear, { ...slow, delay: 1000 });
    await $("gate").animate([{ opacity: 1, filter: "blur(0)" }, { opacity: 0, filter: "blur(18px)" }],
      { duration: 400, fill: "forwards" }).finished;
  }

  $("gate").hidden = true;
  $("my-card").focus({ preventScroll: true });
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
  showClock();
  typeName();
}

start();
