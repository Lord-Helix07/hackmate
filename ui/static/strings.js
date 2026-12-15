// Draws the lanyard strings between badges.

const SVG = "http://www.w3.org/2000/svg";

// A little badge with just a name, for the network and for match connections.
function makeMiniBadge(name) {
  const badge = make("div", "mini");
  const paper = make("div", "paper");
  paper.append(makeName("p", name));
  badge.append(paper);
  return badge;
}

// Where a badge sits inside the box the strings are drawn in.
function placeOf(badge, box) {
  let x = 0;
  let y = 0;
  for (let el = badge; el && el !== box; el = el.offsetParent) {
    x += el.offsetLeft;
    y += el.offsetTop;
  }
  return { middle: x + badge.offsetWidth / 2, slot: y + 15, bottom: y + badge.offsetHeight };
}

function drawStrap(svg, curve) {
  // Three lines on top of each other make one woven strap.
  for (const part of ["strap-edge", "strap", "strap-stitch"]) {
    const line = document.createElementNS(SVG, "path");
    line.setAttribute("d", curve);
    line.setAttribute("class", part);
    svg.append(line);
  }
}

// When several straps share a badge, set them side by side.
function spread(string, sharing) {
  return (sharing.indexOf(string) - (sharing.length - 1) / 2) * 16;
}

// strings: [{ from: badge, to: badge, project: "Lantern" }]
// shape "hang": each badge hangs below the one it's tied to (the network).
// shape "arch": straps go up and over between badges in a row (a match).
function drawStrings(box, strings, shape) {
  box.querySelectorAll(".strings, .tag").forEach((old) => old.remove());

  const svg = document.createElementNS(SVG, "svg");
  svg.setAttribute("class", "strings");
  svg.setAttribute("aria-hidden", "true");
  box.append(svg);

  for (const string of strings) {
    const start = placeOf(string.from, box);
    const end = placeOf(string.to, box);
    const tag = make("span", "tag", string.project);
    tag.setAttribute("aria-hidden", "true");

    if (shape === "hang") {
      const x1 = start.middle + spread(string, strings.filter((s) => s.from === string.from));
      const x2 = end.middle + spread(string, strings.filter((s) => s.to === string.to));
      const y1 = start.bottom;
      const y2 = end.slot;
      const half = (y1 + y2) / 2;
      drawStrap(svg, `M${x1} ${y1} C${x1} ${half} ${x2} ${half} ${x2} ${y2}`);
      // Near the lower badge, where the straps have moved apart.
      // (These two numbers are the point 80% of the way along the curve.)
      tag.style.left = `${x1 + (x2 - x1) * 0.896}px`;
      tag.style.top = `${y1 + (y2 - y1) * 0.752}px`;
    } else {
      const x1 = start.middle + 11;
      const x2 = end.middle - 11;
      const top = start.slot - 72;
      drawStrap(svg, `M${x1} ${start.slot} C${x1} ${top} ${x2} ${top} ${x2} ${end.slot}`);
      tag.style.left = `${(x1 + x2) / 2}px`;
      tag.style.top = `${start.slot - 54}px`;
    }

    box.append(tag);
  }
}
