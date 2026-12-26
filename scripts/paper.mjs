// Build everything that quotes a number: the README table, the paper, its figures and the web version.
//   node scripts/paper.mjs           write
//   node scripts/paper.mjs --check   fail if a committed file is out of date
import { results } from "./results.mjs";
import { readFileSync, writeFileSync, existsSync } from "node:fs";
import { execFileSync } from "node:child_process";
import { questions, score, credit, spare, OBSERVE, INTERVENE } from "../site/engine.mjs";
import { improve, resize, road } from "../site/plan.mjs";
import { ahead, standard } from "../site/studies.mjs";
import { big, gapChart, middle, num, readingsChart } from "../site/charts.mjs";
import { ADDS, add, compare, median } from "../site/story.mjs";

const root = new URL("..", import.meta.url).pathname, read = p => readFileSync(root + p, "utf8"), check = process.argv.includes("--check"), stale = [];
const write = (p, t) => { if (!check) writeFileSync(root + p, t); else if (!existsSync(root + p) || read(p) !== t) stale.push(p); };
const data = JSON.parse(read("site/data.json")), { reference: ref, constants: con, studies, validation: val } = data, byId = Object.fromEntries(studies.map(s => [s.id, s]));
const pc = (x, d = x > 0 && x < .00995 ? 2 : 1) => x == null ? "not a trial" : (100 * x).toFixed(d), real = standard;

const ranked = studies.filter(real), planned = studies.filter(ahead), trials = ranked.filter(s => s.levels[0].intervene != null);
const DESIGN = ["finals-example", ["fmri"]], look = (share, keys = DESIGN[1]) => compare(byId[DESIGN[0]], keys, share, ref, con);     // the worked example in the paper
const best = {};                                             // the best single change to every ranked trial, by kind
for (const s of trials) { const c = improve(s, ref, con)[0].change, k = c.startsWith("Add ") ? "systems" : c.startsWith("Double") ? "people" : "design"; best[k] = (best[k] ?? 0) + 1; }

// {{geef.observe}}  {{geef.observe@2}}  {{geef.family.within}}  {{geef.range.observe}}  {{geef.first.observe}}  {{geef.depth}}  {{geef.n}}  {{tau_within}}
function value(key) {
  if (key in con && con[key].value) return con[key].value.toFixed(3);
  if (key.startsWith("leader.")) { const [, b, k] = key.split("."), s = board(b, +k)[k - 1]; return `${s.short} (${pc(at(s, b))}%)`; }
  if (key.startsWith("top.")) return pc(at(board(key.slice(4), 1)[0], key.slice(4)));
  if (key.startsWith("place.")) { const [, id, b] = key.split("."); return String(board(b, 999).findIndex(s => s.id === id) + 1); }
  if (key === "trials") return String(trials.length);
  if (key.startsWith("lookback.")) return String(best[key.slice(9)] ?? 0);
  if (key === "median.readings") return big(middle(ranked));
  if (key === "median.n") return num(Math.round(median(ranked.map(s => s.n)))); if (key === "median.depth") return pc(median(ranked.map(s => s.person_depth)), 0);
  if (key.startsWith("design.")) { const { before: a, after: z } = look(1); if (key === "design.times") return (look(1, Object.keys(ADDS)).after.whole / a.whole).toFixed(1); return key === "design.up" ? pc(z.whole / a.whole - 1, 0) : String(z[key.slice(7)] - a[key.slice(7)]); }
  if (key === "estimated" || key === "assays") return String(studies.filter(real).flatMap(s => s.layers).filter(l => key === "assays" || l.evidence === "estimate" || l.n_source === "estimate").length);
  if (key.startsWith("whatif.")) { const [, id, n, b, how] = key.split("."); return pc(score(resize(byId[id], +n, how ?? null), ref, con)[b]); }   // {{whatif.johnson.1000.observe}}
  if (key.startsWith("road.")) { const [, id, what] = key.split("."); return pc(road(id === "leader" ? board("intervene", 1)[0] : byId[id], ref, con)[what]); }
  if (key.startsWith("noscan.")) { const s = byId[key.slice(7)]; return pc(score({ ...s, layers: s.layers.filter(l => l.system !== "appearance") }, ref, con).person_depth, 0); }
  if (key.startsWith("elite20.")) { const s = byId.elite; return pc(score({ ...s, layers: s.layers.map(l => ({ ...l, n: Math.min(20, l.n ?? 20) })) }, ref, con)[key.slice(8)], key.endsWith("depth") ? 0 : 1); }
  if (key.startsWith("val.")) {
    const [, kind, field] = key.split("."), v = kind === "obs" ? val.observe : val.intervene;
    return {
      rho: v.rho.toFixed(2), n: String(v.designs_tested), range: `${v.rho_low.toFixed(2)} to ${v.rho_high.toFixed(2)}`,
      trivial: v.rho_trivial.toFixed(2), matched_rho: v.matched_between_rho?.toFixed(2),
      matched_n: v.matched_designs != null ? String(v.matched_designs) : undefined,
      linkage_gain: v.matched_linkage_gain?.toFixed(1), rct_rho: v.rho_rct?.toFixed(2),
    }[field];
  }
  if (key === "model.clinical") { const r = data.models.rows.find(r => r.task === "hidden-layer" && r.target === "clinical"); return `${r.gain}% less error (90% range ${r.lo} to ${r.hi})`; }
  if (key === "whi.n") return num(byId["whi-ep"].n + byId["whi-e-alone"].n);
  if (key.startsWith("share.")) { const k = key.slice(6), set = OBSERVE.includes(k) ? OBSERVE : INTERVENE, many = questions(ref), part = (s, f) => many[f] * s.levels[0].families[f], sum = s => set.reduce((a, f) => a + part(s, f), 0);
    return pc(median((set === OBSERVE ? ranked : trials).filter(s => sum(s) > 0).map(s => part(s, k) / sum(s))), 0); }
  if (key.startsWith("lead.")) { const b = key.slice(5), s = board(b, 1)[0], many = questions(ref), set = b === "observe" ? OBSERVE : INTERVENE, all = set.reduce((a, f) => a + many[f] * s.levels[0].families[f], 0);
    return pc(set.filter(f => ["between", "change", "together"].includes(f)).reduce((a, f) => a + many[f] * s.levels[0].families[f], 0) / all, 0); }      // share of the leader's score that comes from links
  if (key.startsWith("asked.")) return String(questions(ref)[key.slice(6)] ?? (key === "asked.observe" ? OBSERVE : INTERVENE).reduce((a, f) => a + questions(ref)[f], 0));
  if (key === "attack.phone") return pc(byId["ch-phone"].levels[0].whole);
  if (key === "attack.phonefull") return pc(score({ id: "x", n: 10000, design: { randomised: true, arms: [{ n: 5000, gives: ["app"] }, { n: 5000, gives: [] }] }, layers: ["cognition", "mood", "daily", "appearance", "body", "exposure"].map(id => ({ system: id, features: ref.systems.find(s => s.id === id).reference_features, days: [0, 30, 90, 180, 365] })) }, ref, con).whole);
  if (key === "attack.vital") return pc(score({ ...byId.vital, layers: byId.vital.layers.map(l => /frailty index/i.test(l.assay) ? { ...l, features: 36 } : l) }, ref, con).intervene);
  if (key === "attack.twenty") return pc(score({ id: "x", n: 5000, layers: ref.systems.map(s => ({ system: s.id, features: 20, days: [0] })) }, ref, con).observe);
  if (key === "studies") return String(studies.filter(s => real(s) && s.levels[0].observe != null).length);
  const [path, level = "0"] = key.split("@"), [id, what, sub] = path.split("."), s = byId[id], x = s?.levels[level];
  if (!s) throw new Error(`Unknown value ${key}`);
  const v = what === "family" ? pc(x.families[sub]) : what === "range" ? s.range[sub].map(v => pc(v)).join(" to ") : what === "first" ? pc(s.first[sub], 0) : what === "depth" ? pc(s.person_depth, 0) : what === "repeat" ? pc(s.depth_repeats[sub], 0)
    : what === "n" ? s.n.toLocaleString("en-US") : pc(x[what]);
  if (v.includes("NaN")) throw new Error(`Unknown value ${key}`);
  return v;
}
const at = (s, bench) => bench === "person_depth" ? s.person_depth : bench.startsWith("repeat") ? s.depth_repeats[bench.slice(6)] : s.levels[0][bench];
const board = (bench, k) => studies.filter(s => real(s) && at(s, bench) != null).sort((a, b) => at(b, bench) - at(a, bench)).slice(0, k);
const place = (s, bench) => { const [a, b] = s.place[bench]; return a === b ? String(a) : `${a} to ${b}`; };
const table = (bench, k) => { const deep = bench === "person_depth", d = at(board(bench, 1)[0], bench) < .02 ? 2 : 1; return (deep ? "| | Study | People | Once | 3 times | 6 times | 10 times |\n|---|---|---:|---:|---:|---:|---:|\n" : "| | Study | People | Score | 90% range | Place |\n|---|---|---:|---:|---:|---:|\n") + board(bench, k).map((s, i) => `| ${i + 1} | ${s.short} | ${s.n.toLocaleString("en-US")} | **${pc(at(s, bench), d)}** |${deep ? [3, 6, 10].map(k => ` ${pc(s.depth_repeats[k], 0)} |`).join("") : ` ${s.range[bench].map(v => pc(v, d)).join(" to ")} | ${place(s, bench)} |`}`).join("\n"); };
const designTable = () => { const all = look(1), some = look(.25), full = look(1, Object.keys(ADDS)), row = (t, f) => `| ${t} | ${f(all.before)} | ${f(some.after)} | **${f(all.after)}** | ${f(full.after)} |`;
  return ["| | By the rules | A quarter scanned | Everyone scanned | All additions |\n|---|---:|---:|---:|---:|", row("Whole Human", x => pc(x.whole)), row("Observe", x => pc(x.observe)), row("Intervene", x => pc(x.intervene)), row("Depth per person", x => pc(x.person_depth)), row("Pairs of systems read together", x => x.pairs), row("Groups of three", x => x.triples)].join("\n"); };
const manyTable = () => ["| People | Comparison | Observe | Intervene | Whole Human |\n|---:|---|---:|---:|---:|", ...[[1, null, "none"], [50, "half", "half are controls"], [1000, null, "none"], [1000, "half", "half are controls"]].map(([n, how, t]) => { const x = score(resize(byId.johnson, n, how), ref, con); return `| ${num(n)} | ${t} | ${pc(x.observe)} | ${pc(x.intervene)} | **${pc(x.whole)}** |`; })].join("\n");
const sizeTable = () => { const plain = byId[DESIGN[0]], full = Object.keys(ADDS).reduce((s, k) => add(s, k, 1), plain); return ["| People | By the rules | With all additions |\n|---:|---:|---:|", ...[30, 100, 300, 1000, 10000].map(n => `| ${num(n)} | ${pc(score(resize(plain, n), ref, con).whole)} | ${pc(score(resize(full, n), ref, con).whole)} |`)].join("\n"); };
const empirical = results(val.empirical_v4);
const geometryTable = () => {
  const leaders = ["observe", "intervene", "person_depth"].map(key => board(key, 1)[0]);
  leaders.push([...ranked].sort((a, b) => b.wxd - a.wxd)[0]);
  const rows = [...new Set(leaders)].map(s => [
    s.short, s.width.toFixed(2), s.depth.toFixed(2), s.wxd.toFixed(2),
    s.lambda2.toFixed(3), s.bridge.toFixed(3), s.coordinated_wxd.toFixed(2),
  ]);
  return ["| Study | W | D | W × D | λ₂ | Bridge | Coordinated W × D |",
    "|---|---:|---:|---:|---:|---:|---:|", ...rows.map(r => "| " + r.join(" | ") + " |")].join("\n");
};
const voiTable = () => {
  const s = board("intervene", 1)[0], actions = improve(s, ref, con).filter(x => x.efficiency > 0).slice(0, 4);
  return [`Leading intervention study · ${s.short} · marginal costs and gains in percentage points`, "",
    "| Change | USD | Hours | Δ points | Δ / $1k | Δ / hr |", "|---|---:|---:|---:|---:|---:|",
    ...actions.map(x => `| ${x.change} | ${num(x.cost_usd)} | ${x.participant_hours.toFixed(1)} | ${pc(x.gain, 4)} | ${(100*x.voi_per_1k).toPrecision(3)} | ${(100*x.voi_per_hour).toPrecision(3)} |`)].join("\n");
};
const fill = t => t.replace("{{empirical_v4}}", () => empirical).replace("{{table.geometry}}", geometryTable)
  .replace("{{table.voi}}", voiTable).replace("{{table.design}}", designTable)
  .replace("{{table.many}}", manyTable).replace("{{table.size}}", sizeTable)
  .replace(/\{\{table\.(\w+)\.(\d+)\}\}/g, (_, b, k) => table(b, +k))
  .replace(/\{\{([^}]+)\}\}/g, (_, k) => value(k.trim()));

// ---------- figures (light only, so they print)
const INK = "#12293b", SOFT = "#4b6170", LINE = "#d6e0e2", CELL = "#e4ebec", ACCENT = "#087d74", esc = s => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;");
const svg = (w, h, title, body) => `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${w} ${h}" role="img" font-family="Helvetica Neue, Helvetica, Arial, sans-serif" font-size="13" fill="${INK}"><title>AniBench 4.0 · ${title}</title><rect width="${w}" height="${h}" fill="#fff"/>${body}</svg>\n`;
const text = (x, y, t, o = "") => `<text x="${x.toFixed(1)}" y="${y.toFixed(1)}" ${o}>${esc(t)}</text>`;
{
  const top = { between: 0, change: 0 }, scored = id => score(byId[id], ref, con), S = 17, L = 172;
  for (const s of studies) if (s.status !== "hypothetical") for (const c of Object.values(scored(s.id).cells)) if (typeof c === "object") { top.between = Math.max(top.between, c.between); top.change = Math.max(top.change, c.change); }
  const draw = (id, x0) => { const x = scored(id), s = byId[id]; let r = text(x0, 22, s.short, 'font-size="18" font-weight="500"') + text(x0, 42, `Observe ${pc(x.observe)}, Intervene ${x.intervene == null ? "not a trial" : pc(x.intervene)}`, `fill="${SOFT}"`);
    ref.systems.forEach((a, i) => ref.systems.forEach((b, j) => { const c = x.cells[i < j ? `${a.id}~${b.id}` : `${b.id}~${a.id}`], v = i === j ? x.cells[a.id] ?? 0 : c ? (j > i ? c.change / top.change : c.between / top.between) : 0, o = v ? Math.max(.07, Math.sqrt(v)) : 0;
      r += `<rect x="${x0 + j * S}" y="${58 + i * S}" width="${S - 2}" height="${S - 2}" fill="${CELL}"/>` + (o ? `<rect x="${x0 + j * S}" y="${58 + i * S}" width="${S - 2}" height="${S - 2}" fill="${i === j ? INK : ACCENT}" opacity="${o.toFixed(2)}"/>` : ""); })); return r; };
  write("paper/figures/map.svg", svg(760, 340, "What the leading cohort and the leading trial can tell us, system by system", ref.systems.map((s, i) => text(L - 8, 58 + i * S + 12, s.name, `text-anchor="end" font-size="12" fill="${SOFT}"`)).join("") + draw(board("observe", 1)[0].id, L) + draw(board("intervene", 1)[0].id, L + 306)));
}
// The two charts from the home page, with their styles written into the file.
const STYLE = `<style>svg{--ink:${INK};--soft:${SOFT};--line:${LINE};--bg:#fff;--accent:${ACCENT};background:#fff;font:15px "Helvetica Neue",Helvetica,Arial,sans-serif}text{fill:${INK}}.ax{fill:${SOFT};font-size:14px}.pt{fill:${INK};stroke:#fff;stroke-width:2}.pt.ani{fill:${ACCENT}}.pt.ring{fill:#fff;stroke:${INK}}.pt.ani.ring{stroke:${ACCENT};stroke-width:3}.empty,.dash{fill:none;stroke:${SOFT};stroke-width:1.5;stroke-dasharray:1 6;stroke-linecap:round}</style>`;
const file = s => s.replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" ').replace(/>/, ">" + STYLE).replace(/<g class="hit" data-tip="([^"]*)">/g, "<g><title>$1</title>") + "\n";
write("paper/figures/readings.svg", file(readingsChart(ranked, planned)));
write("paper/figures/gap.svg", file(gapChart(ranked, planned)));
{
  const maxObs = Math.ceil(Math.max(...ranked.map(s => s.levels[0].observe * 100)) / 10) * 10;
  const maxInt = Math.ceil(Math.max(...trials.map(s => s.levels[0].intervene * 100)) * 5) / 5;
  const W = 760, H = 470, X = v => 60 + v * 100 / maxObs * (W - 90), Y = v => 380 - v * 100 / maxInt * 340, pts = [...ranked].sort((a, b) => b.levels[0].whole - a.levels[0].whole), taken = [], free = (x, y, w) => !taken.some(([a, b, c, d]) => x < a + c && x + w > a && y - 11 < b + d && y + 2 > b);
  const xTicks = Array.from({ length: 6 }, (_, i) => +(maxObs * i / 5).toFixed(2));
  const yTicks = Array.from({ length: 6 }, (_, i) => +(maxInt * i / 5).toFixed(2));
  let b = xTicks.map(v => `<line x1="${X(v / 100)}" x2="${X(v / 100)}" y1="30" y2="380" stroke="${LINE}"/>` + text(X(v / 100), 456, v, `text-anchor="middle" fill="${SOFT}"`)).join("") + yTicks.map(v => `<line x1="60" x2="${W - 30}" y1="${Y(v / 100)}" y2="${Y(v / 100)}" stroke="${v ? LINE : INK}"/>` + text(48, Y(v / 100) + 4, v, `text-anchor="end" fill="${SOFT}"`)).join("");
  b += text(60, 18, "Intervene, %", `fill="${SOFT}"`) + text(W - 30, 440, "Observe, %", `text-anchor="end" fill="${SOFT}"`) + text(60, 440, "Cohorts without an intervention", `fill="${SOFT}"`);
  const at2 = s => { const x = s.levels[0]; return [X(x.observe), x.intervene == null ? 405 : Y(x.intervene)]; };
  for (const s of pts) {
    const [x, y] = at2(s), cohort = s.levels[0].intervene == null;
    taken.push([x - 7, y - 7, 14, 14]);
    b += `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="5" fill="${cohort ? "#fff" : ACCENT}" stroke="${cohort ? INK : "#fff"}" stroke-width="2"><title>${esc(s.short)}</title></circle>`;
  }
  // Label the leaders where space permits, retaining every point in dense regions.
  for (const s of new Set([...board("observe", 5), ...board("intervene", 5)])) {
    const [x, y] = at2(s), w = 8.6 * s.short.length;
    const spot = [[16, 4], [-w / 2, -14], [-w / 2, 23], [-w - 16, 4]].find(([p, q]) =>
      x + p > 62 && x + p + w < W - 6 && y + q < 416 && free(x + p - 7, y + q, w + 14));
    if (!spot) continue;
    b += text(x + spot[0], y + spot[1], s.short, 'font-size="13" font-weight="500"');
    taken.push([x + spot[0] - 4, y + spot[1] - 14, w + 8, 19]);
  }
  write("paper/figures/benches.svg", svg(W, H, "Observe and Intervene scores of all ranked studies", b));
}
{
  const panel = (v, title, sub, x0, xm, step, xLabel) => {
    const W = 310, H = 250, ym = Math.ceil(Math.max(...v.designs.map(d => d.recovered)) * 1.15 / 5) * 5 || 15;
    const X = a => x0 + 58 + a / xm * (W - 68), Y = a => 52 + (1 - a / ym) * (H - 42);
    let r = text(x0 + 58, 22, title, 'font-size="15" font-weight="500"') + text(x0 + 58, 40, sub, `font-size="11.5" fill="${SOFT}"`);
    for (let a = 0; a <= xm + 1e-9; a += step) r += `<line x1="${X(a).toFixed(1)}" x2="${X(a).toFixed(1)}" y1="52" y2="${Y(0)}" stroke="${LINE}"/>` + text(X(a), Y(0) + 18, String(+a.toFixed(2)), `text-anchor="middle" font-size="11" fill="${SOFT}"`);
    for (let a = 0; a <= ym; a += Math.max(5, Math.round(ym / 4 / 5) * 5)) r += `<line x1="${X(0)}" x2="${X(xm)}" y1="${Y(a)}" y2="${Y(a)}" stroke="${a ? LINE : INK}"/>` + text(X(0) - 8, Y(a) + 4, String(a), `text-anchor="end" font-size="11" fill="${SOFT}"`);
    r += text(x0 + 58 + (W - 68) / 2, Y(0) + 38, xLabel, `text-anchor="middle" font-size="12" fill="${SOFT}"`);
    for (const d of v.designs) { const open = d.linked === false || d.controlled === false;
      r += `<circle cx="${X(d.score).toFixed(1)}" cy="${Y(d.recovered).toFixed(1)}" r="4.8" fill="${open ? "#fff" : ACCENT}" stroke="${open ? INK : "#fff"}" stroke-width="1.8"/>`; }
    return r;
  };
  const oMax = Math.ceil(Math.max(...val.observe.designs.map(d => d.score)) * 1.1 / .25) * .25 || 1;
  const iMax = Math.ceil(Math.max(...val.intervene.designs.map(d => d.score)) * 1.1 / .03) * .03 || .12;
  const body = panel(val.observe, `iPOP cohort, ${val.observe.designs_tested} split-half studies`, `Matched n=${val.observe.matched_designs}: ρ = ${val.observe.matched_between_rho.toFixed(2)} vs 0.00 (${val.observe.matched_linkage_gain.toFixed(1)}×); all ${val.observe.rho.toFixed(2)} vs ${val.observe.rho_trivial.toFixed(2)}`, 0, oMax, +(oMax / 4).toFixed(3), "Score for links within and between systems, %")
    + panel(val.intervene, `Plasma exchange, ${val.intervene.designs_tested} split-half trials`, `All ρ = ${val.intervene.rho.toFixed(2)} vs baseline ${val.intervene.rho_trivial.toFixed(2)}; RCTs ρ = ${val.intervene.rho_rct.toFixed(2)}`, 385, iMax, +(iMax / 4).toFixed(3), "Score for average response, %")
    + text(15, 160, "Split-half pattern recovered, %", `transform="rotate(-90 15 160)" text-anchor="middle" font-size="12" fill="${SOFT}"`)
    + `<circle cx="63" cy="322" r="4.5" fill="${ACCENT}"/>` + text(74, 326, "Same people in every layer, or control group (τ from same 2 datasets)", 'font-size="11.5"')
    + `<circle cx="485" cy="322" r="4.5" fill="#fff" stroke="${INK}" stroke-width="1.6"/>` + text(496, 326, "Unlinked layers or no control group", 'font-size="11.5"');
  write("paper/figures/validation.svg", svg(760, 340, "Within-dataset split-half empirical recovery of small real studies against AniBench score", body));
}
{
  let seed = 7; const rnd = () => { seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  const gauss = () => Math.sqrt(-2 * Math.log(1 - rnd())) * Math.cos(2 * Math.PI * rnd()), tau = con.tau_within.value;
  const learned = (n, runs) => { let a = 0, b = 0, aa = 0, bb = 0, ab = 0; for (let k = 0; k < runs; k++) { let rho; do rho = tau * gauss(); while (Math.abs(rho) > .97); let sx = 0, sy = 0, xx = 0, yy = 0, xy = 0; for (let i = 0; i < n; i++) { const x = gauss(), y = rho * x + Math.sqrt(1 - rho * rho) * gauss(); sx += x; sy += y; xx += x * x; yy += y * y; xy += x * y; }
    const r = (xy - sx * sy / n) / Math.sqrt((xx - sx * sx / n) * (yy - sy * sy / n)); a += rho; b += r; aa += rho * rho; bb += r * r; ab += rho * r; } return (ab / runs - a * b / runs ** 2) ** 2 / ((aa / runs - (a / runs) ** 2) * (bb / runs - (b / runs) ** 2)); };
  const W = 760, H = 380, X = n => 60 + Math.log(n / 2) / Math.log(100) * (W - 230), Y = v => 330 - v * 300, ns = [2, 3, 5, 8, 12, 20, 50, 100, 200], sim = ns.map(n => learned(n, n < 50 ? 20000 : 4000));
  const line = f => { let d = ""; for (let n = 2; n <= 200; n *= 1.03) d += `${d ? "L" : "M"}${X(n).toFixed(1)} ${Y(f(n)).toFixed(1)}`; return d; };
  let b = [0, .25, .5, .75, 1].map(v => `<line x1="60" x2="${W - 170}" y1="${Y(v)}" y2="${Y(v)}" stroke="${v ? LINE : INK}"/>` + text(50, Y(v) + 4, 100 * v + "%", `text-anchor="end" fill="${SOFT}"`)).join("") + [2, 5, 10, 20, 50, 100, 200].map(n => text(X(n), 350, n, `text-anchor="middle" fill="${SOFT}"`)).join("") + text(60, 372, "People measured (log scale)", `fill="${SOFT}"`);
  b += `<path d="${line(n => credit(n, tau))}" fill="none" stroke="${SOFT}" stroke-width="2" stroke-dasharray="4 4"/><path d="${line(n => credit(spare(n), tau))}" fill="none" stroke="${ACCENT}" stroke-width="2"/>` + ns.map((n, i) => `<circle cx="${X(n).toFixed(1)}" cy="${Y(sim[i]).toFixed(1)}" r="5" fill="${INK}" stroke="#fff" stroke-width="2"/>`).join("");
  b += `<circle cx="615" cy="66" r="5"/>` + text(628, 70, "Simulated studies") + `<path d="M604 92h20" stroke="${ACCENT}" stroke-width="2"/>` + text(628, 96, "Formula, now") + `<path d="M604 118h20" stroke="${SOFT}" stroke-width="2" stroke-dasharray="4 4"/>` + text(628, 122, "Before the fix");
  write("paper/figures/simulation.svg", svg(W, H, "Uncertainty removed by simulated studies, and by the formula", b));
}

// ---------- text
const REPO = "https://github.com/anibiome/anibench-open/blob/main";
const inject = (text, content) => {
  const tag = /<!-- results -->[\s\S]*?<!-- end -->/;
  if (!tag.test(text)) throw new Error("Missing publication markers");
  return text.replace(tag, () => "<!-- results -->\n\n" + content + "\n\n<!-- end -->");
};
const method = inject(read("docs/METHOD.md"), empirical);
write("docs/METHOD.md", method);
const readme = inject(read("README.md"), empirical); write("README.md", readme.replace(/(<!-- board:(\w+) -->\n)[\s\S]*?(\n<!-- end -->)/g, (_, a, b, c) => a + "\n" + table(b, 5) + "\n" + c));
const paper = fill(read("paper/paper.template.md")); write("paper/paper.md", paper);
const why = fill(read("docs/WHY.template.md")); write("docs/WHY.md", why);
const PAGES = { "METHOD.md": "method.html", "STUDY_CARDS.md": "cards.html", "CONTRIBUTING.md": "contribute.html", "TERMS.md": "terms.html", "PRIVACY.md": "privacy.html", "ABOUT.md": "about.html", "SEARCH.md": "search.html", "WHY.md": "why.html", "paper.md": "paper.html" };
const TITLES = { "METHOD.md": "the method", "STUDY_CARDS.md": "study cards", "CONTRIBUTING.md": "contribute", "TERMS.md": "terms of use", "PRIVACY.md": "privacy", "ABOUT.md": "about", "SEARCH.md": "how we look for studies" };
let pandoc = true; try { execFileSync("pandoc", ["--version"], { stdio: "ignore" }); } catch { pandoc = false; }
if (!pandoc && !check) throw new Error("Pandoc is required to rebuild the site");
if (pandoc) {
  const home = read("site/index.html"), mark = home.match(/<a class="mark"[\s\S]*?<\/a>/)[0], nav = home.match(/<nav aria-label="Pages">[\s\S]*?<\/nav>/)[0], foot = home.match(/<footer[\s\S]*?<\/footer>/)[0];
  execFileSync("mkdir", ["-p", root + "site/figures"]);
  const render = md => execFileSync("pandoc", ["-f", "gfm", "-t", "html5", "--wrap=none"], { input: md, encoding: "utf8" })
      .replace(/href="\.\.\/site\/(\w+\.mjs)"/g, `href="${REPO}/site/$1"`)
      .replaceAll('src="../paper/figures/', 'src="figures/').replaceAll('"../site/', '"')
      .replace(/href="([^":#]+\.\w+)(#[^"]*)?"/g, (_, f, at = "") => { const file = f.split("/").pop(); return `href="${PAGES[file] ?? (existsSync(root + "site/" + file) ? file : `${REPO}/${f.replace(/^(\.\.\/)+/, "").replace(/^(?!CHANGELOG)(?=[A-Z_]+\.md$)/, "docs/")}`)}${at}"`; }).replaceAll("<table>", '<div class="scroll"><table>').replaceAll("</table>", "</table></div>");
  const publication = render(empirical)
    .replace(/<h3 id="sha-256-provenance">/, '<div class="provenance"><h3 id="sha-256-provenance">')
    .replace(/<strong>(PASS|FAIL)<\/strong>/g, '<strong class="badge $1">$1</strong>') + "</div>";
  const block = compact => {
    const body = compact ? publication.replace(/<h3 id="comparator-and-calendar-audit">[^<]*<\/h3>([\s\S]*?)(?=<div class="provenance">)/, '<details class="audit"><summary>Comparator and calendar audit</summary>$1</details>') : publication;
    return '<section class="evidence" id="empirical">' + body + '</section>';
  };
  for (const file of ["site/index.html", "site/explore.html"]) write(file, inject(read(file), block(true)));
  const page = (name, title, md, pdf) => {
    const hasResults = md.includes(empirical);
    const body = render(md.replace(empirical, '<div id="results-placeholder"></div>'))
      .replace('<div id="results-placeholder"></div>', () => block(false)).replace("</h1>", pdf ? `</h1>\n<p class="get"><a href="${pdf}">Download as PDF</a></p>` : "</h1>");
    write("site/" + name, `<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width,initial-scale=1">\n<title>AniBench 4.0 · ${title}</title>\n<link rel="icon" href="icon.svg" type="image/svg+xml">\n<link rel="stylesheet" href="style.css">\n</head>\n<body>\n<header class="bar">${mark}${nav}</header>\n<main class="article">\n${body}</main>\n${foot}\n${hasResults ? '<script type="module" src="evidence.mjs"></script>' : ""}\n</body>\n</html>\n`);
  };
  for (const [file, name] of Object.entries(PAGES)) if (!["paper.md", "WHY.md"].includes(file)) page(name, TITLES[file], file === "METHOD.md" ? method : read((file === "CONTRIBUTING.md" ? "" : "docs/") + file));

  page("paper.html", "Research paper", paper, "anibench.pdf");
  page("why.html", "Two-minute overview", why, "anibench-explainer.pdf");
  for (const f of ["map", "benches", "simulation", "readings", "gap", "validation"]) write(`site/figures/${f}.svg`, read(`paper/figures/${f}.svg`));
}
if (stale.length) { console.error(`Out of date: ${stale.join(", ")}. Run node scripts/paper.mjs`); process.exit(1); }
console.log(check ? "paper and README are current" : "wrote README table, paper, figures and web version");
