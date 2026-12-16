// "Create your card": five short steps. The server checks every step
// (see new_profile.py), so the rules live in one place.

const STEP_NAMES = ["name", "skills", "about", "today", "projects"];
const form = $("face-create");

let stepNumber = 0;
let projects = []; // past projects added so far
let checking = false;

// ---------- Opening the form ----------

function makeChoice(type, name, value) {
  const label = make("label", "choice");
  const input = make("input");
  Object.assign(input, { type, name, value });
  label.append(input, make("span", "", value));
  return label;
}

async function openCreate(typedName) {
  if (!$("skill-choices").childElementCount) {
    const options = await getData("/api/form-options");
    $("skill-choices").append(...options.skills.map((skill) => makeChoice("checkbox", "skill", skill)));
    $("experience-choices").append(...options.experience.map((who) => makeChoice("radio", "who", who)));
    $("hackathons").append(...options.hackathons.map((name) => new Option(name, name)));
    for (const id of ["new-needs", "project-role"]) {
      $(id).append(new Option("Choose one", ""), ...options.skills.map((skill) => new Option(skill, skill)));
    }
  }
  if (!$("new-name").value) $("new-name").value = typedName.trim();
  await showFace("create");
  showStep(0);
}

// ---------- Reading the answers ----------

const picked = (name) => [...form.querySelectorAll(`[name="${name}"]:checked`)].map((box) => box.value);

function readProject() {
  const value = (part) => $(`project-${part}`).value;
  return {
    name: value("name"), hackathon: value("hackathon"), role: value("role"),
    teammates: value("teammates"), result: value("result"), prize: value("prize"),
    idea: value("idea"), repo: value("repo"), tools: value("tools"), prompt: value("prompt"),
    theme: value("theme"), location: value("location"), prompts: value("prompts"),
    event_size: value("event-size"), event_type: value("event-type"),
  };
}

function readAnswers() {
  const otherSkills = $("other-skills").value.split(",").filter((skill) => skill.trim());
  return {
    name: $("new-name").value,
    skills: [...picked("skill"), ...otherSkills],
    interests: $("new-interests").value,
    goal: $("new-goal").value,
    profile: $("new-profile").value,
    experience: $("new-experience-line").value,
    github: $("new-github").value,
    linkedin: $("new-linkedin").value,
    who: picked("who")[0],
    status: picked("status")[0],
    team: $("new-team").value,
    needs: $("new-needs").value,
    projects: projects.map((project) => project.answers),
  };
}

// ---------- Moving between steps ----------

function showStep(number) {
  stepNumber = number;
  const last = number === STEP_NAMES.length - 1;
  for (const step of form.querySelectorAll(".step")) step.hidden = step.dataset.step !== STEP_NAMES[number];

  $("step-text").textContent = `Step ${number + 1} of ${STEP_NAMES.length}`;
  $("dots").replaceChildren(...STEP_NAMES.map((_, i) => make("i", i <= number ? "done" : "")));
  $("step-next").textContent = last ? "Make my card" : "Next";
  showMessage($("create-error"), "");
  $("gate").scrollTop = 0;
  form.querySelector(".step:not([hidden]) :is(input, button)")?.focus();
}

// Show what's wrong, and go to the box that needs fixing.
function showProblem(error) {
  const box = error.field && form.querySelector(`[name="${CSS.escape(error.field)}"]`);
  if (box) {
    const step = STEP_NAMES.indexOf(box.closest(".step").dataset.step);
    if (step !== stepNumber) showStep(step);
    if (error.field.startsWith("project-")) $("project-fields").hidden = false;
    box.focus();
  }
  showMessage($("create-error"), error.message);
  $("create-error").scrollIntoView({ block: "nearest" });
}

async function next() {
  const step = STEP_NAMES[stepNumber];
  if (step === "projects") {
    // Someone may have filled in a project but not pressed "Add this project".
    if (projectStarted()) await addProject();
    await getData("/api/profiles", readAnswers());
    await enter(); // in start.js
    return;
  }
  await getData(`/api/profiles/check/${step}`, readAnswers());
  showStep(stepNumber + 1);
}

// Run one thing at a time, so a double click can't send the form twice.
async function oneAtATime(action) {
  if (checking) return;
  checking = true;
  showMessage($("create-error"), "");
  try {
    await action();
  } catch (error) {
    showProblem(error);
  }
  checking = false;
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  // Pressing Enter inside a project adds that project first.
  oneAtATime(event.submitter === $("step-next") && document.activeElement?.name?.startsWith("project-") ? addProject : next);
});

$("step-back").addEventListener("click", async () => {
  if (checking || changing) return;
  if (stepNumber > 0) {
    showStep(stepNumber - 1);
  } else {
    await showFace("login");
    $("login-name").focus();
  }
});

// Once they start fixing something, the old message is out of date.
form.addEventListener("input", () => showMessage($("create-error"), ""));

// Only ask for a team when they have one.
form.addEventListener("change", () => {
  const status = picked("status")[0];
  $("team-box").hidden = !["open", "full"].includes(status);
  $("needs-box").hidden = status !== "open";
  $("prize-box").hidden = $("project-result").value !== "won";
});

// ---------- Past projects ----------

const projectStarted = () =>
  !$("project-fields").hidden && Object.values(readProject()).some((value) => value.trim());

function closeProject() {
  for (const box of $("project-fields").querySelectorAll("input, select, textarea")) box.value = "";
  $("prize-box").hidden = true;
  $("project-fields").hidden = true;
  $("open-project").hidden = false;
}

async function addProject() {
  const answers = readProject();
  const everything = [...projects.map((project) => project.answers), answers];
  const { not_here: notHere } = await getData("/api/profiles/check/projects", { ...readAnswers(), projects: everything });

  // Remember which of this project's teammates don't have a card, to warn about typos.
  const mates = answers.teammates.split(",").map((mate) => mate.trim().replace(/\s+/g, " ").toLowerCase());
  projects.push({ answers, notHere: notHere.filter((mate) => mates.includes(mate.toLowerCase())) });
  closeProject();
  showProjectList();
  $("open-project").focus();
}

function showProjectList() {
  $("open-project").textContent = projects.length ? "Add another project" : "Add a project";
  $("added-projects").replaceChildren(...projects.map((project) => {
    const item = make("li");
    const words = make("div");
    const mates = project.answers.teammates.trim();
    words.append(make("b", "", project.answers.name), make("p", "", mates ? `With ${mates}` : "On your own"));
    if (project.notHere.length) {
      words.append(make("p", "", `${joinNames(project.notHere)} ${project.notHere.length > 1 ? "don’t" : "doesn’t"} have a card yet. If that’s a typo, remove this and add it again.`));
    }

    const remove = make("button", "quiet small", "Remove");
    remove.type = "button";
    remove.setAttribute("aria-label", `Remove ${project.answers.name}`);
    remove.addEventListener("click", () => {
      projects = projects.filter((other) => other !== project);
      showProjectList();
      $("open-project").focus();
    });
    item.append(words, remove);
    return item;
  }));
}

$("open-project").addEventListener("click", () => {
  $("project-fields").hidden = false;
  $("open-project").hidden = true;
  $("project-name").focus();
});

$("save-project").addEventListener("click", () => oneAtATime(addProject));

$("cancel-project").addEventListener("click", () => {
  showMessage($("create-error"), "");
  closeProject();
});
