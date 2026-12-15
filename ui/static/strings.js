// Draws people joined by strings. Each string is a group of thin lines.

const SVG = "http://www.w3.org/2000/svg";

function makeSvg(tag, details, text) {
  const element = document.createElementNS(SVG, tag);
  for (const [name, value] of Object.entries(details)) element.setAttribute(name, value);
  if (text) element.textContent = text;
  return element;
}

// Add some words to the picture. Long words get smaller until they fit.
function addWords(svg, text, details, size, widest) {
  const words = makeSvg("text", { ...details, "font-size": size }, text);
  svg.append(words);
  const width = words.getComputedTextLength();
  if (width > widest) words.setAttribute("font-size", (size * widest) / width);
  return Math.min(width, widest);
}

// places:  { Sam: { x: 10, y: 115, anchor: "start" } }
// strings: [{ from: "Sam", to: "Maya", project: "Lantern" }]
// bright:  the strings to light up, like the ones that lead to the best match
// inRow:   true when everyone is side by side, so project names go mid-string
// The svg must be on the page already, so the words can be measured.
function drawStrings(svg, places, strings, bright, widestName, widestProject, inRow = false) {
  svg.replaceChildren();
  const lines = makeSvg("g", { fill: "none" });
  svg.append(lines);

  // Names first, because the lines start and stop beside them.
  const sides = {};
  for (const [name, { x, y, anchor }] of Object.entries(places)) {
    const width = addWords(svg, name, { x, y: y + 8, "text-anchor": anchor, class: "person" }, 23, widestName);
    const left = anchor === "start" ? x : anchor === "end" ? x - width : x - width / 2;
    sides[name] = { left: left - 12, right: left + width + 12, y };
  }

  const taken = {}; // so two project names never land on the same spot
  for (const { from, to, project } of strings) {
    const start = sides[from];
    const end = sides[to];
    const lit = bright.some((b) => b.from === from && b.to === to);
    const bend = Math.min(90, (end.left - start.right) / 2);

    for (let i = -3; i <= 3; i++) {
      const spread = i * 5;
      lines.append(makeSvg("path", {
        d: `M${start.right} ${start.y} C${start.right + bend} ${start.y + spread} ${end.left - bend} ${end.y + spread} ${end.left} ${end.y}`,
        class: lit ? "string lit" : "string",
      }));
    }

    // The project name sits next to the person it leads to, on the side the
    // string isn't coming from.
    let side = start.y < end.y ? 1 : -1;
    if (taken[to + side]) side = -side;
    taken[to + side] = (taken[to + side] || 0) + 1;
    const level = start.y === end.y ? 6 : 0; // level strings bulge up, so leave more room
    addWords(svg, project, {
      x: inRow ? (start.right + end.left) / 2 : end.left - 4,
      y: end.y + (side > 0 ? 8 + 19 * taken[to + side] : 5 - level - 19 * taken[to + side]),
      "text-anchor": inRow ? "middle" : "end",
      class: "project-name",
    }, 18, widestProject);
  }
}

// The same thing in words, for people who can't see the picture.
function describeStrings(strings) {
  return strings.map((s) => `${s.from} worked with ${s.to} on ${s.project}.`).join(" ");
}
