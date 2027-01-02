/* Draws the box art. Every category has its own picture idea, and the project
   name decides the details, so a project always gets the same box. */
(function () {
  "use strict";

  function seeded(text) {
    let h = 2166136261;
    for (let i = 0; i < text.length; i++) h = Math.imul(h ^ text.charCodeAt(i), 16777619);
    return function () {
      h = Math.imul(h ^ (h >>> 15), 2246822507);
      h = Math.imul(h ^ (h >>> 13), 3266489909);
      h ^= h >>> 16;
      return (h >>> 0) / 4294967296;
    };
  }

  const n = (v) => Math.round(v * 10) / 10;
  const rect = (x, y, w, h, tone, r = 0, extra = "") =>
    `<rect x="${n(x)}" y="${n(y)}" width="${n(w)}" height="${n(h)}" rx="${r}" class="${tone}" ${extra}/>`;
  const circle = (x, y, r, tone) => `<circle cx="${n(x)}" cy="${n(y)}" r="${n(r)}" class="${tone}"/>`;
  const path = (d, tone) => `<path d="${d}" class="${tone}"/>`;

  // The picture area is 200 wide and 160 high. Tones: a = light, b = middle, c = dark.
  const ART = {
    office(r) { // sheets of paper
      let out = "";
      const tilt = -14 + r() * 10;
      [["c", tilt - 7, 34], ["b", tilt + 4, 48], ["a", tilt + 14, 62]].forEach(([tone, angle, x], i) => {
        out += `<g transform="rotate(${n(angle)} 100 150)">` + rect(x, 26 + i * 8, 92, 150, tone, 6);
        if (i === 2) for (let k = 0; k < 6; k++) out += rect(x + 14, 62 + k * 16, 26 + r() * 40, 6, k ? "b" : "c", 3);
        out += "</g>";
      });
      return out;
    },
    media(r) { // a picture, a player or a sound wave
      const kind = Math.floor(r() * 3);
      let out = "";
      if (kind === 0) {
        const peak = 60 + r() * 34, x = 58 + r() * 30;
        out += rect(24, 22, 152, 150, "a", 8) + circle(138 - r() * 20, 58, 14, "b");
        out += path(`M34 172L${n(x)} ${n(peak)}L${n(x + 62)} 172Z`, "c") + path(`M${n(x + 24)} 172L${n(x + 64)} ${n(peak + 26)}L166 172Z`, "b");
        return out;
      }
      if (kind === 1) {
        const x = 84 + r() * 32, y = 90, size = 62 + r() * 10;
        out += circle(x, y, size, "c") + circle(x, y, size * 0.74, "a");
        return out + path(`M${n(x - 14)} ${y - 25}L${n(x + 29)} ${y}L${n(x - 14)} ${y + 25}Z`, "c");
      }
      for (let i = 0; i < 9; i++) {
        const tall = 24 + r() * 106;
        out += rect(20 + i * 18.5, 88 - tall / 2, 11, tall, i % 3 === 1 ? "b" : "a", 5.5);
      }
      return out;
    },
    games(r) { // a mirrored pixel creature
      const cell = 15, left = 100 - cell * 4.5, top = 18;
      let out = "";
      for (let row = 0; row < 9; row++) {
        for (let col = 0; col < 5; col++) {
          const chance = 0.34 + col * 0.09 - Math.abs(row - 4) * 0.02;
          if (r() > chance + 0.12) continue;
          const tone = r() > 0.72 ? "b" : "a";
          out += rect(left + col * cell, top + row * cell, cell + 0.4, cell + 0.4, tone);
          if (col < 4) out += rect(left + (8 - col) * cell, top + row * cell, cell + 0.4, cell + 0.4, tone);
        }
      }
      return out + rect(left + 2 * cell, top + 3 * cell, cell, cell, "c") + rect(left + 6 * cell, top + 3 * cell, cell, cell, "c");
    },
    money(r) { // stacks of coins
      let out = "";
      for (let i = 0; i < 4; i++) {
        const coins = 2 + Math.floor(r() * 7);
        for (let k = 0; k < coins; k++) out += rect(18 + i * 43, 148 - k * 15, 38, 12, (k + i) % 3 ? "a" : "b", 6);
      }
      return out + rect(0, 160, 200, 4, "c");
    },
    learning(r) { // books on a shelf
      let out = "", x = 14;
      const tones = ["c", "a", "b"];
      for (let i = 0; x < 168; i++) {
        const w = 15 + r() * 15, h = 82 + r() * 58, tone = tones[Math.floor(r() * 2.99 + i) % 3];
        const lean = x > 128 ? 9 : 0;
        out += `<g transform="rotate(${lean} ${n(x)} 160)">` + rect(x, 160 - h, w, h, tone, 2) +
          rect(x + 3.5, 160 - h + 13, w - 7, 5, tone === "a" ? "c" : "a") + "</g>";
        x += w + (lean ? 6 : 2);
      }
      return out;
    },
    health(r) { // a flower
      const petals = 6 + Math.floor(r() * 5), x = 78 + r() * 44, y = 84, turn = r() * 60, len = 62 + r() * 12;
      let out = path(`M${n(x)} ${y}Q${n(x + 16)} 130 ${n(x + 4)} 170`, "stem");
      for (let i = 0; i < petals; i++) {
        out += `<ellipse cx="${n(x)}" cy="${n(y - len / 2)}" rx="${n(150 / petals)}" ry="${n(len / 2)}" class="${i % 2 ? "b" : "a"}" transform="rotate(${n(turn + i * 360 / petals)} ${n(x)} ${y})"/>`;
      }
      return out + circle(x, y, 15, "c");
    },
    home(r) { // a street of houses
      let out = circle(34 + r() * 130, 34, 15, "a"), x = -6;
      const tones = ["b", "a", "c"];
      for (let i = 0; x < 196; i++) {
        const w = 40 + r() * 20, h = 46 + r() * 44, y = 160 - h, tone = tones[i % 3], lit = tone === "a" ? "c" : "a";
        out += path(`M${n(x)} 162V${n(y)}L${n(x + w / 2)} ${n(y - 22)}L${n(x + w)} ${n(y)}V162Z`, tone);
        for (let k = 0; k < Math.floor(h / 26); k++) {
          if (r() > 0.25) out += rect(x + w * 0.2, y + 8 + k * 24, 9, 12, lit, 1);
          if (r() > 0.25) out += rect(x + w * 0.6, y + 8 + k * 24, 9, 12, lit, 1);
        }
        x += w;
      }
      return out;
    },
    system(r) { // a panel of switches
      let out = "";
      for (let row = 0; row < 4; row++) for (let col = 0; col < 3; col++) {
        const on = r() > 0.45, x = 20 + col * 56, y = 18 + row * 36;
        out += rect(x, y, 48, 26, on ? "a" : "c", 13) + circle(on ? x + 35 : x + 13, y + 13, 9, on ? "c" : "b");
      }
      return out;
    },
    ai(r) { // connected points
      const points = [];
      for (let i = 0; i < 9; i++) points.push([22 + (i % 3) * 78 + (r() - 0.5) * 38, 26 + Math.floor(i / 3) * 54 + (r() - 0.5) * 30]);
      let out = "";
      points.forEach((p, i) => points.forEach((q, j) => {
        if (j > i && Math.hypot(p[0] - q[0], p[1] - q[1]) < 88) out += path(`M${n(p[0])} ${n(p[1])}L${n(q[0])} ${n(q[1])}`, "link");
      }));
      points.forEach((p) => { out += circle(p[0], p[1], 5 + r() * 10, r() > 0.6 ? "b" : "a"); });
      return out;
    },
    dev(r) { // lines of code
      let out = "", indent = 0;
      for (let row = 0; row < 7; row++) {
        let x = 20 + indent * 18;
        const parts = 1 + Math.floor(r() * 3);
        for (let k = 0; k < parts && x < 168; k++) {
          const w = Math.min(16 + r() * 54, 182 - x);
          out += rect(x, 18 + row * 21, w, 11, ["a", "b", "c"][Math.floor(r() * 3)], 5.5);
          x += w + 7;
        }
        indent = Math.max(0, Math.min(3, indent + (r() > 0.42 ? 1 : -1)));
      }
      return out;
    },
  };

  /* SVG holding only shapes and numbers made above, never text from a project. */
  function art(category, seed, fit) {
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", "0 0 200 160");
    svg.setAttribute("preserveAspectRatio", fit || "xMidYMax slice");
    svg.setAttribute("aria-hidden", "true");
    svg.setAttribute("class", "art");
    svg.innerHTML = (ART[category] || ART.dev)(seeded(seed));
    return svg;
  }

  /* Letter size, as a share of the box width, at which the wrapped title fits
     in the space above the picture (82 wide, 41 high). */
  function titleSize(title) {
    const words = title.split(/\s+/);
    for (let size = 17; size > 6; size -= 0.5) {
      const fits = 82 / (size * 0.6);
      let lines = 1, used = 0, broken = false;
      for (const word of words) {
        if (word.length > fits) broken = true;
        if (used && used + 1 + word.length > fits) { lines++; used = word.length; } else used += (used ? 1 : 0) + word.length;
      }
      if (!broken && lines * size * 1.04 <= 41) return size;
    }
    return 6;
  }

  window.Covers = { art, titleSize };
})();
