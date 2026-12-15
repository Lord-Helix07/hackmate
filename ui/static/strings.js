// Draws the network map: the path from you to the selected match, and your other
// teammates above it. A long path turns at the edge and carries on in the next row.
// Each string between two people is a group of thin lines.

const SVG = "http://www.w3.org/2000/svg";

function makeSvg(tag, details, text) {
  const element = document.createElementNS(SVG, tag);
  for (const [name, value] of Object.entries(details)) element.setAttribute(name, value);
  if (text) element.textContent = text;
  return element;
}

// How much two boxes cover each other, in square pixels.
const overlap = (a, b) =>
  Math.max(0, Math.min(a.right, b.right) - Math.max(a.left, b.left))
  * Math.max(0, Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top));

// A box with its center at x, y.
const boxAt = (x, y, width, height) =>
  ({ x, y, width, height, left: x - width / 2, right: x + width / 2, top: y - height / 2, bottom: y + height / 2 });

const limit = (value, low, high) => Math.max(low, Math.min(high, value));

// start:       your name
// path:        the strings to the match, in order: [{ from, to, project, projects }]
// teammates:   everyone you've built with
// openProject: what to do when a project name is clicked
// The box must be on the page already, because everything is measured.
function drawMap(box, { start, path, teammates, openProject }) {
  const rem = parseFloat(getComputedStyle(document.documentElement).fontSize);
  const width = box.clientWidth;
  const height = box.clientHeight;
  const picture = makeSvg("svg", { width, height, "aria-hidden": "true" });
  box.replaceChildren(picture);

  const steps = [start, ...path.map((string) => string.to)];
  const others = teammates.filter((name) => !steps.includes(name));

  // ---------- Where everyone goes ----------

  // Rows of other teammates first, then the rows of the path.
  const perRow = limit(Math.floor(width / (9 * rem)), 2, 3);
  const othersPerRow = limit(Math.floor(width / (7 * rem)), 2, 4);
  const otherRows = Math.ceil(others.length / othersPerRow);
  const pathRows = Math.ceil(steps.length / perRow);
  const rows = otherRows + pathRows;
  const margin = (height / rows) * 0.36; // above the first row and below the last
  const rowHeight = rows > 1 ? (height - 2 * margin) / (rows - 1) : height;
  const rowY = (row) => (rows > 1 ? margin + rowHeight * row : height / 2);
  const places = new Map();

  const addPerson = (name, className, widest) => {
    const button = make("button", `person ${className}`, name);
    button.type = "button";
    box.append(button);
    // Long names get smaller, then wrap.
    const natural = button.offsetWidth;
    if (natural > widest) {
      const size = parseFloat(getComputedStyle(button).fontSize);
      const sides = 1.8 * rem; // the space around the name, which doesn't shrink
      button.style.fontSize = `${Math.max(0.95 * rem, (size * (widest - sides)) / (natural - sides))}px`;
      button.style.maxWidth = `${widest}px`;
      button.classList.add("wrap");
    }
    return button;
  };

  const place = (name, button, x, y) => {
    const halfWide = button.offsetWidth / 2 + 2;
    const halfHigh = button.offsetHeight / 2 + 2;
    const spot = boxAt(limit(x, halfWide, width - halfWide), limit(y, halfHigh, height - halfHigh), button.offsetWidth, button.offsetHeight);
    button.style.left = `${spot.x}px`;
    button.style.top = `${spot.y}px`;
    places.set(name, spot);
  };

  others.forEach((name, i) => {
    const row = Math.floor(i / othersPerRow);
    const inRow = Math.min(othersPerRow, others.length - row * othersPerRow);
    const button = addPerson(name, "other", width / othersPerRow - rem);
    place(name, button, (width * ((i % othersPerRow) + 0.5)) / inRow, rowY(row));
  });

  const pathButtons = steps.map((name, i) => addPerson(name, i ? "lit" : "lit you", width / perRow - 2.5 * rem));
  const columns = Math.max(2, Math.min(perRow, steps.length));
  const edge = Math.max(...pathButtons.map((button) => button.offsetWidth)) / 2 + 2;
  const wave = Math.min(1.6 * rem, rowHeight * 0.1); // so the strings curve
  steps.forEach((name, i) => {
    const row = Math.floor(i / perRow);
    const along = i % perRow;
    const column = row % 2 ? perRow - 1 - along : along; // every other row runs back
    const x = edge + ((width - 2 * edge) * column) / (columns - 1);
    place(name, pathButtons[i], x, rowY(otherRows + row) + (column % 2 ? wave : -wave));
  });

  // ---------- Strings ----------

  const linePoints = []; // everywhere there's a line, so project names can stay off them
  const addString = (from, to, className, upDown) => {
    let middle;
    for (let i = -3; i <= 3; i++) {
      const spread = i * 0.3 * rem;
      let d;
      if (upDown) {
        const way = Math.sign(to.y - from.y);
        const [y1, y2] = [from.y + way * (from.height / 2 + 3), to.y - way * (to.height / 2 + 3)];
        const bend = (y2 - y1) / 2;
        d = `M${from.x} ${y1} C${from.x + spread} ${y1 + bend} ${to.x + spread} ${y2 - bend} ${to.x} ${y2}`;
      } else {
        const way = Math.sign(to.x - from.x);
        const [x1, x2] = [from.x + way * (from.width / 2 + 3), to.x - way * (to.width / 2 + 3)];
        const bend = (x2 - x1) / 2;
        d = `M${x1} ${from.y} C${x1 + bend} ${from.y + spread} ${x2 - bend} ${to.y + spread} ${x2} ${to.y}`;
      }
      const line = makeSvg("path", { d, class: `string ${className}` });
      picture.append(line);
      const length = line.getTotalLength();
      for (let at = 0; at <= length; at += 5) linePoints.push(line.getPointAtLength(at));
      if (i === 0) middle = line.getPointAtLength(length / 2);
    }
    return middle;
  };

  for (const name of others) addString(places.get(start), places.get(name), "", true);
  const middles = path.map((string, i) => {
    const turns = Math.floor(i / perRow) !== Math.floor((i + 1) / perRow);
    return addString(places.get(steps[i]), places.get(steps[i + 1]), "lit", turns);
  });

  // ---------- Project names ----------

  // Each one goes in the closest spot to its string that's clear of everything.
  const taken = [...places.values()];
  path.forEach((string, i) => {
    const label = make("div", "project-label");
    for (const project of string.projects) {
      const button = make("button", "", project);
      button.type = "button";
      button.addEventListener("click", () => openProject(project, button));
      label.append(button);
    }
    if (!string.projects.length) label.textContent = string.project;
    box.append(label);

    const { offsetWidth: wide, offsetHeight: high } = label;
    let best = null;
    for (let right = -9; right <= 9; right += 0.5) {
      for (let down = -6; down <= 6; down += 0.25) {
        const x = middles[i].x + right * rem;
        const y = middles[i].y + down * rem;
        const spot = boxAt(x, y, wide + 8, high + 4);
        if (spot.left < 0 || spot.top < 0 || spot.right > width || spot.bottom > height) continue;
        const cost = taken.filter((other) => overlap(spot, other)).length * 1e6
          + linePoints.filter((p) => p.x > spot.left && p.x < spot.right && p.y > spot.top && p.y < spot.bottom).length * 1e4
          + Math.hypot(right * 0.8, down) * rem;
        if (!best || cost < best.cost) best = { ...spot, cost };
      }
    }
    best ||= boxAt(middles[i].x, middles[i].y, wide, high);
    label.style.left = `${best.x}px`;
    label.style.top = `${best.y}px`;
    taken.push(best);
  });
}

// Everywhere the lit path is on the screen: its people, project names and strings.
function litAreas(box) {
  const areas = [...box.querySelectorAll(".person.lit, .project-label")].map((e) => e.getBoundingClientRect());
  const corner = box.querySelector("svg").getBoundingClientRect();
  for (const line of box.querySelectorAll(".string.lit")) {
    const length = line.getTotalLength();
    for (let at = 0; at <= length; at += 12) {
      const point = line.getPointAtLength(at);
      areas.push(boxAt(corner.left + point.x, corner.top + point.y, 4, 4));
    }
  }
  return areas;
}

// The same thing in words, for people who can't see the picture.
function describeStrings(strings) {
  return strings.map((s) => `${s.from} worked with ${s.to} on ${s.project}.`).join(" ");
}
