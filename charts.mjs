// The two charts on the home page. The paper prints the same ones.
import { ahead } from "./studies.mjs";
import { frontier, median, readings } from "./story.mjs";

export const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
export const pc = (x, d = x > 0 && x < .00995 ? 2 : 1) => (100 * x).toFixed(d), num = n => Number(n).toLocaleString("en-US"), people = n => `${num(n)} ${n === 1 ? "person" : "people"}`;
const SHORT = [[1e12, " trillion"], [1e9, " billion"], [1e6, " million"], [1e3, ",000"]];
export const big = n => { for (const [v, w] of SHORT) if (n >= v) return w === ",000" ? num(+n.toPrecision(2)) : +(n / v).toPrecision(2) + w; return num(Math.round(n)); };
export const middle = ranked => median(ranked.map(readings));
const dot = (x, y, s, t, r = 6) => `<g class="hit" data-tip="${esc(t)}"><circle cx="${x}" cy="${y}" r="14" fill="transparent"/><circle class="pt${s.group === "ani" ? " ani" : ""}${ahead(s) ? " ring" : ""}" cx="${x}" cy="${y}" r="${r}"/></g>`;
const kind = s => s.group === "ani" ? (ahead(s) ? 3 : 2) : ahead(s) ? 1 : 0;

export function readingsChart(ranked, planned) {
  const shown = [...ranked, ...planned], mid = middle(ranked), goal = mid * 1e6;
  const W = 1000, L = 20, R = 20, lo = 1, hi = Math.max(10.3, Math.log10(goal) + .15), X = v => L + (Math.log10(v) - lo) / (hi - lo) * (W - L - R), all = shown.map(s => ({ s, v: readings(s) })).sort((a, b) => a.v - b.v), put = [], base = 168;
  let b = "";
  for (const { s, v } of all) { const x = X(Math.max(10, v)); let k = 0; while (put.some(p => p.k === k && Math.abs(p.x - x) < 14)) k++; put.push({ x, k, s, v }); }
  for (let e = lo; e <= hi; e++) b += `<text class="ax" x="${X(10 ** e)}" y="${base + 32}" text-anchor="${e === lo ? "start" : "middle"}">${e < 4 ? num(10 ** e) : big(10 ** e)}</text>`;
  b += `<line x1="${L}" x2="${X(all.at(-1).v)}" y1="${base + 12}" y2="${base + 12}" stroke="var(--ink)"/><line class="dash" x1="${X(all.at(-1).v)}" x2="${W - R}" y1="${base + 12}" y2="${base + 12}"/>`;
  for (const { x, k, s, v } of put.sort((a, b) => kind(a.s) - kind(b.s))) b += dot(x.toFixed(1), base - k * 14, s, `${s.short}: ${big(v)} values per person${s.group === "example" ? ", made up" : ahead(s) ? ", planned" : ""}`);
  b += `<line class="dash" x1="${X(mid)}" x2="${X(mid)}" y1="22" y2="${base + 12}"/><text x="${X(mid) - 8}" y="30" text-anchor="end">Middle example</text><text class="ax" x="${X(mid) - 8}" y="48" text-anchor="end">${big(mid)}</text>`;
  b += `<circle class="empty" cx="${X(goal)}" cy="${base - 4}" r="13"/><line class="dash" x1="${X(goal)}" x2="${X(goal)}" y1="66" y2="${base - 22}"/><text x="${X(goal) + 8}" y="30" text-anchor="end">A million times more</text><text class="ax" x="${X(goal) + 8}" y="48" text-anchor="end">${big(goal)}</text>`;
  return `<svg class="chart" viewBox="0 0 ${W} 212" role="img" aria-label="Values read per person in each example study, from about ${big(all[0].v)} to about ${big(all.at(-1).v)}. The middle example reads ${big(mid)}.">${b}</svg>`;
}

export function gapChart(ranked, planned) {
  const shown = [...ranked, ...planned];
  const W = 1000, H = 470, L = 44, R = 96, T = 26, B = 46, X = v => L + Math.log10(v / 10) / 5 * (W - L - R), Y = v => T + (1 - v / .7) * (H - T - B), front = new Set([...frontier(ranked), ...planned]);
  let b = "";
  for (const v of [0, .2, .4, .6]) b += `<line x1="${L}" x2="${W - R}" y1="${Y(v)}" y2="${Y(v)}" stroke="var(--${v ? "line" : "ink"})"/><text class="ax" x="${L - 8}" y="${Y(v) + 5}" text-anchor="end">${100 * v}%</text>`;
  for (let e = 1; e <= 6; e++) b += `<text class="ax" x="${X(10 ** e)}" y="${H - 20}" text-anchor="middle">${e === 6 ? "1 million" : num(10 ** e)}</text>`;
  b += `<text class="ax" x="${W - R}" y="${H - 2}" text-anchor="end">People</text><rect class="empty" x="${X(3000)}" y="${Y(.66)}" width="${X(1e6) - X(3000)}" height="${Y(.4) - Y(.66)}" rx="14"/><text x="${(X(3000) + X(1e6)) / 2}" y="${Y(.53) - 4}" text-anchor="middle">Deep and large</text><text class="ax" x="${(X(3000) + X(1e6)) / 2}" y="${Y(.53) + 17}" text-anchor="middle">None of these is here</text>`;
  const names = [];                                        // a planned study without room for its name keeps the dot and its tooltip
  for (const s of [...shown].sort((a, b) => kind(a) - kind(b) || front.has(b) - front.has(a))) {
    const x = X(s.n), y = Y(s.person_depth);
    b += dot(x.toFixed(1), y.toFixed(1), s, `${s.short}: ${pc(s.person_depth, 0)}% of the body, ${people(s.n)}${s.group === "example" ? ", made up" : ahead(s) ? ", planned" : ""}`, front.has(s) ? 7 : 5);
    if (front.has(s)) {                                    // the first place where the name covers no other study
      const w = 7.6 * s.short.length, clear = ([p, q]) => !shown.some(o => o !== s && X(o.n) > x + p - 7 && X(o.n) < x + p + w + 7 && Y(o.person_depth) > y + q - 18 && Y(o.person_depth) < y + q + 8);
      const [p, q] = [[12, 5], [-w / 2, -14], [-w - 10, 5], [-w - 10, -3], [-w / 2, 26], [-w / 2, -30], [-w / 2, 42]].find(at => clear(at) && !names.some(([l, r, h]) => x + at[0] < r + 6 && x + at[0] + w > l - 6 && Math.abs(y + at[1] - h) < 17)) ?? (ranked.includes(s) || s.group === "example" ? [12, 5] : []);
      if (p === undefined) continue;
      names.push([x + p, x + p + w, y + q]);
      b += `<text x="${(p === -w / 2 ? x : p < 0 ? x - 12 : x + p).toFixed(1)}" y="${(y + q).toFixed(1)}"${p === -w / 2 ? ' text-anchor="middle"' : p < 0 ? ' text-anchor="end"' : ""}>${esc(s.short)}</text>`;
    }
  }
  return `<svg class="chart" viewBox="0 0 ${W} ${H}" role="img" aria-label="Depth per person against number of people for ${shown.length} example studies. No study is both deep and large.">${b}</svg>`;
}
