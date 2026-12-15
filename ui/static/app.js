// The first page: "Who are you?" One badge per person, A to Z.

const table = document.getElementById("table");
const message = document.getElementById("message");

function makeSmallBadge(person) {
  // The whole badge is one link to that person's home page.
  const badge = make("a", "badge");
  badge.href = `/people/${encodeURIComponent(person.id)}`;

  const paper = make("div", "paper");
  paper.append(
    makeName("h2", person.name),
    make("p", "experience", person.experience),
    makeStickers(person.skills),
  );
  badge.append(paper, makeRibbon(person.ribbon.text, person.ribbon.kind));

  const item = make("li");
  item.append(badge);
  return item;
}

async function start() {
  await fontReady();
  try {
    const people = await getData("/api/people");
    table.replaceChildren(...people.map(makeSmallBadge));
    showMessage(message, people.length ? "" : "No badges yet. Add people to ui_data/cards.json, then reload.");
    fitNames(table);
  } catch (error) {
    showMessage(message, error.message, true);
  }
}

window.addEventListener("resize", () => fitNames());
start();
