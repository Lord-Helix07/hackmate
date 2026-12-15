// Draws a person's fingerprint. Their name decides the pattern, so it's always the
// same for them and different for everyone else. The dots are things on their record.

// A repeatable stream of "random" numbers from 0 to 1, started by some text.
function numbersFrom(text) {
  let seed = 2166136261;
  for (const letter of text) seed = Math.imul(seed ^ letter.codePointAt(0), 16777619);
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let n = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    n = (n + Math.imul(n ^ (n >>> 7), 61 | n)) ^ n;
    return ((n ^ (n >>> 14)) >>> 0) / 4294967296;
  };
}

// dots: how many to draw. label: what the picture means, in words.
function drawFingerprint(svg, name, dots, label) {
  const next = numbersFrom(name);
  const between = (low, high) => low + (high - low) * next();

  // What makes this print different from the others.
  const lean = between(0.12, 0.3) * (next() < 0.5 ? -1 : 1);
  const sweep = between(0.0016, 0.0032) * -Math.sign(lean);
  const wave = between(2, 5);
  const waveStart = between(0, 6);
  const narrow = between(0.74, 0.86);

  svg.setAttribute("viewBox", "-106 -150 212 300");
  svg.setAttribute("aria-label", label);
  svg.replaceChildren();

  // Each ridge is a hairpin around the one inside it: up, over the top, and down.
  // Bending them all the same way, then keeping only the part inside an oval,
  // is what makes it look like a fingertip.
  const onRidges = [];
  for (let ridge = 0; ridge < 14; ridge++) {
    const r = 5 + ridge * 10;
    const points = [];
    for (let y = 190; y > 0; y -= 4) points.push([-r, y]);
    for (let turn = Math.PI; turn > 0; turn -= 0.06) points.push([r * Math.cos(turn), -r * 1.12 * Math.sin(turn)]);
    for (let y = 0; y < 190; y += 4) points.push([r, y]);

    // One or two small breaks in each ridge.
    const breaks = Array.from({ length: ridge > 2 ? 2 : 1 }, () => between(0.12, 0.88) * points.length);

    let line = [];
    const finish = () => {
      if (line.length > 5) {
        svg.append(makeSvg("path", { class: "ridge", d: `M${line.map((p) => p.map((n) => n.toFixed(1)).join(" ")).join("L")}` }));
        onRidges.push(...line.slice(2, -2));
      }
      line = [];
    };

    points.forEach(([x0, y0], i) => {
      let x = x0 * narrow + sweep * Math.max(0, y0) ** 2 + wave * Math.sin(y0 / 34 + waveStart);
      let y = y0 - 8;
      [x, y] = [x * Math.cos(lean) - y * Math.sin(lean), x * Math.sin(lean) + y * Math.cos(lean)];
      const inside = (x / 98) ** 2 + (y / 142) ** 2 < 1;
      if (inside && !breaks.some((b) => Math.abs(i - b) < 1.6)) line.push([x, y]);
      else finish();
    });
    finish();
  }

  // Put each dot on a ridge, as far as possible from the dots already there.
  const placed = [];
  for (let i = 0; i < Math.min(dots, 40); i++) {
    let best = null;
    let bestRoom = -1;
    for (let attempt = 0; attempt < 14; attempt++) {
      const spot = onRidges[Math.floor(next() * onRidges.length)];
      const room = Math.min(999, ...placed.map((p) => Math.hypot(p[0] - spot[0], p[1] - spot[1])));
      if (room > bestRoom) [best, bestRoom] = [spot, room];
    }
    placed.push(best);
    svg.append(makeSvg("circle", { class: "dot", cx: best[0].toFixed(1), cy: best[1].toFixed(1), r: 4.6 }));
  }
}
