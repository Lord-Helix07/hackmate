// HackMate background: slow bundles of thin lines. Original, no libraries.
// Needs a canvas with id="lines" in the page. Load this file after it.
(() => {
  const c = document.getElementById("lines");
  if (!c) return;
  const g = c.getContext("2d");
  const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const SPEED = 0.05;   // lower is slower
  const STEPS = 72;     // points per line
  // Each bundle blends between two curves, a and b. [height, wave size, wave length, phase]
  const bundles = [
    { n: 34, a: [0.16, 0.16, 1.1, 0.0], b: [0.52, 0.24, 1.7, 1.9], rgb: "168,200,255", alpha: 0.34 },
    { n: 30, a: [0.95, 0.20, 1.3, 2.4], b: [0.50, 0.26, 0.9, 4.2], rgb: "206,220,245", alpha: 0.26 },
    { n: 20, a: [0.34, 0.30, 0.8, 5.1], b: [0.82, 0.12, 1.9, 0.7], rgb: "112,158,235", alpha: 0.30 },
  ];
  let w = 0, h = 0, last = 0;
  function size() {
    const d = Math.min(devicePixelRatio || 1, 2);
    w = innerWidth; h = innerHeight;
    c.width = w * d; c.height = h * d;
    g.setTransform(d, 0, 0, d, 0, 0);
    if (still) draw(0);
  }
  const curve = (p, x, t) =>
    p[0] + p[1] * Math.sin(x * p[2] * 6.283 + p[3] + t) * Math.cos(x * 2.1 + p[3] * 0.6 - t * 0.6);
  function draw(ms) {
    const t = (ms / 1000) * SPEED * 2;
    g.clearRect(0, 0, w, h);
    for (const b of bundles) {
      for (let i = 0; i < b.n; i++) {
        const k = i / (b.n - 1);
        g.beginPath();
        for (let s = 0; s <= STEPS; s++) {
          const x = s / STEPS;
          const xs = x + (k - 0.5) * 0.1;           // shear gives the folded look
          const y = curve(b.a, xs, t) * (1 - k) + curve(b.b, xs, -t * 0.8) * k;
          s ? g.lineTo(x * w, y * h) : g.moveTo(x * w, y * h);
        }
        g.strokeStyle = `rgba(${b.rgb},${(b.alpha * (0.35 + 0.65 * Math.sin(Math.PI * k))).toFixed(3)})`;
        g.lineWidth = 0.7 + 0.6 * k;
        g.stroke();
      }
    }
  }
  function loop(ms) {
    if (ms - last > 32 && !document.hidden) { last = ms; draw(ms); }
    requestAnimationFrame(loop);
  }
  addEventListener("resize", size);
  size();
  if (!still) requestAnimationFrame(loop);
})();
