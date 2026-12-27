import { questions, score, visitDays, OBSERVE, INTERVENE } from "./engine.mjs";
import { plan, improve, draft, mainSchedule, resize, road } from "./plan.mjs";
import { ADDS, add } from "./story.mjs";
import { ahead, begun, check, fromCsv, standard, MIN_PEOPLE } from "./studies.mjs";

const $ = q => document.querySelector(q);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
const pc = (x, d = 2) => x == null ? "n/a" : (100 * x).toFixed(d);      // small scores need a second decimal
const num = n => n == null ? "?" : Number(n).toLocaleString("en-US");
const data = await fetch("data.json").then(r => r.json());
import { editUnits, indicators, proposals, planPath } from "./calculator.mjs";
const { reference: ref, constants: con, studies } = data;
const byId = Object.assign(Object.create(null), Object.fromEntries(studies.map(s => [s.id, s]))), mine = [], everyone = () => [...mine, ...studies], sys = Object.fromEntries(ref.systems.map(s => [s.id, s]));
const FAMILY = { within: "Within systems", between: "Between systems", change: "Change over time", response: "Average response", together: "Response together", personal: "Who responds" };
const ASKED = questions(ref), total = list => list.reduce((s, k) => s + ASKED[k], 0);
// What a score is made of: the points each family adds. They sum to the Observe and the Intervene score.
function parts(f, trial) {
  const rows = [OBSERVE, ...(trial ? [INTERVENE] : [])].flatMap(list => list.map(k => ({ k, act: list === INTERVENE, v: ASKED[k] * f[k] / total(list), of: total(list) }))), max = Math.max(...rows.map(r => r.v)) || 1;
  return rows.map(({ k, act, v, of }) => `<dt data-tip="${ASKED[k]} of the ${of} questions on this bench. Estimated reduction in uncertainty for this family is ${pc(f[k])}%.">${FAMILY[k]}</dt><dd class="t${act ? " act" : ""}"><i style="width:${(100 * v / max).toFixed(1)}%"></i></dd><dd class="v">${pc(v)}</dd>`).join("");
}
const GRADE = { paper: "in the paper", abstract: "in the abstract", web: "public statement", team: "from the study team", estimate: "our estimate" };
const group = (label, list, id) => list.length ? `<optgroup label="${label}">${[...list].sort((a, b) => a.name.localeCompare(b.name)).map(s => `<option value="${esc(s.id)}"${s.id === id ? " selected" : ""}>${esc(s.name)}</option>`).join("")}</optgroup>` : "";
const lists = id => group("Your studies", mine, id) + group("Finished and running", studies.filter(s => standard(s)), id) + group("Self-run, pilots and very small studies", studies.filter(s => begun(s) && !standard(s)), id) + group("Planned or hypothetical", studies.filter(ahead), id);
const leaders = bench => studies.filter(s => standard(s) && s.levels[0][bench] != null).sort((a, b) => b.levels[0][bench] - a.levels[0][bench]);

// ---------- tooltip
const tip = $("#tip");
document.addEventListener("pointermove", e => {
  const t = e.target.closest?.("[data-tip]");
  if (!t) { tip.hidden = true; return; }
  tip.textContent = t.dataset.tip; tip.hidden = false;
  tip.style.left = Math.min(e.clientX + 14, innerWidth - tip.offsetWidth - 8) + "px";
  tip.style.top = (e.clientY + 18 + tip.offsetHeight > innerHeight ? e.clientY - tip.offsetHeight - 12 : e.clientY + 18) + "px";
});

// ---------- the map: every pair of body systems
const TOP = { within: 1, between: 0, change: 0 };
for (const s of studies.filter(s => s.status !== "hypothetical")) for (const c of Object.values(score(s, ref, con).cells)) if (typeof c === "object") { TOP.between = Math.max(TOP.between, c.between); TOP.change = Math.max(TOP.change, c.change); }
function map(study, labels = false) {
  const x = score(study, ref, con), n = ref.systems.length, shade = (v, top) => v > 0 ? Math.max(.07, Math.min(1, Math.sqrt(v / top))) : 0;
  let r = "";
  ref.systems.forEach((a, i) => ref.systems.forEach((b, j) => {
    let v, kind, t;
    if (i === j) { v = x.cells[a.id] ?? 0; kind = "self"; t = v ? `${a.name}: ${pc(v)}% within-system credit` : `${a.name}: zero within-system credit`; }
    else {
      const c = x.cells[i < j ? `${a.id}~${b.id}` : `${b.id}~${a.id}`], over = j > i;
      v = c ? (over ? c.change : c.between) : 0; kind = "on";
      t = `${a.name} and ${b.name}, ${over ? "moving together over time" : "compared across people"}: ${v ? pc(v, v < .001 ? 3 : 1) + "%" : "cannot be answered"}`;
    }
    const o = i === j ? shade(v, TOP.within) : shade(v, j > i ? TOP.change : TOP.between);
    r += `<rect x="${j + .06}" y="${i + .06}" width=".88" height=".88" data-tip="${esc(t)}"/>` + (o ? `<rect class="${kind}" x="${j + .06}" y="${i + .06}" width=".88" height=".88" opacity="${o.toFixed(2)}" pointer-events="none"/>` : "");
  }));
  const names = labels ? ref.systems.map((s, i) => `<text x="-.25" y="${i + .7}" text-anchor="end"${x.cells[s.id] ? ' class="has"' : ""}>${esc(s.name)}</text>`).join("") : "", left = labels ? 9 : 0;
  return `<svg class="map" viewBox="${-left} 0 ${n + left} ${n}" role="img" aria-label="Map of ${n} body systems. Observe score ${pc(x.observe)}.">${names}${r}</svg>`;
}
const duel = [leaders("observe")[0].id, leaders("intervene")[0].id];      // no study is chosen by hand
function drawDuel() {
  $("#duel").innerHTML = duel.map((id, k) => {
    const s = byId[id], x = s.levels[0];
    return `<div class="versus"><select data-k="${k}" aria-label="Study ${k + 1}">${lists(id)}</select><p>${esc(s.summary)}</p>
      <dl class="nums"><div><dt>Observe</dt><dd class="big">${pc(x.observe)}</dd></div><div><dt>Intervene</dt><dd class="big ${x.intervene == null ? "na" : ""}">${x.intervene == null ? "Not a trial" : pc(x.intervene)}</dd></div><div><dt>People</dt><dd class="mid">${num(s.n)}</dd></div><div><dt data-tip="Width as a share of effective reference capacity across 16 systems">One-day coverage</dt><dd class="mid">${pc(s.person_depth, 0)}%</dd></div></dl>${indicators(score(s, ref, con), s, con)}${map(s, true)}</div>`;
  }).join("");
}
$("#duel").addEventListener("change", e => { duel[e.target.dataset.k] = e.target.value; drawDuel(); $(`#duel [data-k="${e.target.dataset.k}"]`).focus(); });
$("#mapnote").textContent = "Each square is a question about two of the 16 body systems. Black diagonal: within one system. Below it: do two systems go together across people? Above it: do they move together over time? The two halves have separate colour scales, because change is far harder to learn. Most squares are pairs of systems. Each pair is weighted by the product of the two system weights.";

// ---------- leaderboard
const BENCH = {
  observe: ["Observe", "What you can learn by measuring people: how each system is organised, how systems fit together, and how they change. Systems are weighted by their resolution. Pairs use the product of their weights. Cohorts and trials compete here on equal terms."],
  intervene: ["Intervene", "What you can learn by changing something: average effects, linked effects and who responds. Each is asked from day 1, 28, 180 and 365, so longer trials can answer more. Only studies that assign an intervention appear."],
  whole: ["Whole Human", "The average of both benches. A study that only watches, or only treats, can reach 50 at most."],
  wxd: ["W × D", "Estimated effective dimensions and linked repeats per person. This index is in dimension-visits."],
  coordinated_wxd: ["Coordinated W × D", "W × D scaled by graph connectivity and the weakest longitudinal bridge."],
  depth: ["Repeat coverage", "How much of one participant’s body the study reads, weighted by resolution across 16 systems and averaged over participants. The number of people does not matter here. Some studies read a lot once, others read less again and again."],
};
const FIRST = 15;
let bench = "observe", level = 0, everything = false, often = 1;
const HOW_OFTEN = { 1: "At least once", 3: "At least 3 times", 6: "At least 6 times", 10: "At least 10 times" };
const PEOPLE = [1, 10, 30, 100, 300, 1000, 10000], PRESET = { standard: { min: MIN_PEOPLE, pub: ["peer-reviewed", "preprint"], eth: ["approved"] }, biohacking: { min: 1, pub: ["peer-reviewed", "preprint", "none"], eth: ["approved", "self-run"] } };
let filter = structuredClone(PRESET.standard);
const passes = s => begun(s) && s.n >= filter.min && filter.pub.includes(s.publication) && filter.eth.includes(s.oversight), same = p => JSON.stringify(filter) === JSON.stringify(PRESET[p]);
$("#bench").innerHTML = Object.entries(BENCH).map(([k, [n]]) => `<button type="button" data-b="${k}">${n}</button>`).join("");
$("#level").innerHTML = `<option value="0">All: the average</option>` + ref.levels.map(l => `<option value="${l.id}">${l.id}: ${esc(l.meaning)}</option>`).join("");
const span = s => { const d = s.layers.reduce((m,l) => Math.max(m, visitDays(l).at(-1)), 0); return d < 1 ? "" : `, over ${d < 60 ? `${num(Math.round(d))} days` : d < 700 ? `${Math.round(d / 30.4)} months` : `${Math.round(d / 365)} years`}`; };
const tags = s => [mine.includes(s) && "yours", s.status === "ongoing" && "running", begun(s) && s.oversight !== "approved" && "self-run / pilot", s.publication === "preprint" && "preprint", s.publication === "none" && "no paper", s.group === "ani" && "run by ANI", s.group === "example" && "made up"].filter(Boolean).map(t => `, ${t}`).join("");
function rowsFor(list, ranked) {
  const index = bench.endsWith("wxd"), deep = bench === "depth", at = s => index ? s[bench] ?? s.levels[0][bench] : deep ? s.depth_repeats[often] : s.levels[level][bench];
  list = list.filter(s => at(s) != null).sort((a, b) => at(b) - at(a));
  const top = Math.max(...everyone().filter(s => s.status !== "hypothetical" || ahead(s)).flatMap(s => [at(s) ?? 0, level ? 0 : s.range?.[bench]?.[1] ?? 0])) || 1, d = bench === "intervene" || top < .02 ? 2 : 1, w = v => (100 * v / top).toFixed(2) + "%";
  let place = 0;
  return list.map(s => {
    const v = at(s), g = level ? null : s.range?.[bench], display = index ? v.toFixed(2) : pc(v, d);
    const t = `${s.name}: ${display}` + (g ? `, 90% range ${pc(g[0], d)} to ${pc(g[1], d)}` : "") + (!deep && !level && s.place?.[bench] ? `, place ${[...new Set(s.place[bench])].join(" to ")} in 90% of runs` : "");
    return `<li><button class="row" type="button" aria-expanded="false" data-id="${esc(s.id)}"><span class="rank">${ranked && standard(s) ? ++place : ""}</span><span><span class="name">${esc(s.short)}</span><span class="meta">${num(s.n)} ${s.n === 1 ? "person" : "people"}${bench === "intervene" ? span(s) : ""}${tags(s)}</span></span>
      <span class="plot${mine.includes(s) ? " own" : ""}" data-tip="${esc(t)}"><i style="width:${w(v)}"></i>${g ? `<b style="left:${w(g[0])};width:${w(g[1] - g[0])}"></b>` : ""}</span><span class="val">${display}</span><span class="plus" aria-hidden="true">+</span></button><div class="more" hidden></div></li>`;
  }).join("");
}
function drawBoard() {
  for (const b of $("#bench").children) b.setAttribute("aria-pressed", b.dataset.b === bench);
  $("#often").hidden = bench !== "depth"; for (const b of $("#often").children) b.setAttribute("aria-pressed", +b.dataset.k === often);
  const list = studies.filter(passes), cohorts = bench === "depth" || bench.endsWith("wxd") ? 0 : list.filter(s => s.levels[0][bench] == null).length;
  $("#benchnote").textContent = BENCH[bench][1] + (cohorts ? ` ${cohorts} observational cohorts are not listed.` : "") + (level || bench === "depth" || bench.endsWith("wxd") ? "" : " The thin line is the 90% range. Ranges summarize sensitivity to assumptions. Overlap does not establish a tie.") + (list.some(s => !standard(s)) ? ` A place in the ranking needs independent ethics review, a public paper and at least ${MIN_PEOPLE} people. Other studies are scored the same way and shown without a place.` : "");
  $("#rows").innerHTML = rowsFor([...mine, ...list], true) || "<li><p>No study matches these filters.</p></li>";
  const rows = [...$("#rows").children], extra = everything ? [] : rows.slice(FIRST).filter(r => !r.querySelector(".own"));
  for (const r of extra) r.hidden = true;                    // your own studies always show
  $("#all").hidden = rows.length <= FIRST; $("#all").textContent = everything ? "Show fewer" : `Show all ${rows.length}`;
  const f = $("#panel"), all = studies.filter(begun).length;
  for (const b of $("#preset").children) b.setAttribute("aria-pressed", same(b.dataset.p));
  for (const k of ["pub", "eth"]) for (const x of f.elements[k]) x.checked = filter[k].includes(x.value);
  $("#min").value = PEOPLE.indexOf(filter.min); $("#minout").textContent = filter.min > 1 ? `${num(filter.min)} or more` : "any number";
  $("#min").setAttribute("aria-valuetext", $("#minout").textContent); $("#shown").textContent = `Showing ${list.length - cohorts} of ${all} started studies${mine.length ? " · personal drafts listed separately" : ""}`;
  const changed = ["min", "pub", "eth"].filter(k => JSON.stringify(filter[k]) !== JSON.stringify(PRESET.standard[k])).length + !!level;
  $("#count").hidden = !changed; $("#count").textContent = changed;
  $("#planned").innerHTML = rowsFor(studies.filter(ahead), false);
}
function detail(s) {
  const days = l => { const d = visitDays(l); return d.length > 24 && !Array.isArray(l.days) ? (l.days.every === 1 ? "daily" : `every ${num(l.days.every)} days`) : d.length === 1 ? "once" : `${d.length} times`; };
  return `<div><p>${esc(s.summary)}</p>${s.notes ? `<p class="note">${esc(s.notes)}</p>` : ""}${begun(s) && s.approval ? `<p class="note">Ethics review: ${esc(s.approval)}</p>` : ""}${s.group === "ani" ? `<p class="note">ANI runs this study and built AniBench. It follows the same rules as every other study. <a href="about.html#conflicts-of-interest">Our interests</a></p>` : ""}${s.url?.startsWith("https://") ? `<p><a href="${esc(s.url)}">Source</a></p>` : ""}<div class="links"><button type="button" data-start="${esc(s.id)}">Change this design</button>${mine.includes(s) ? `<button type="button" data-drop="${esc(s.id)}">Remove</button>` : ""}</div></div>
    <dl class="fam">${parts(s.levels[level].families, !!s.design)}</dl>
    <div class="scroll"><table><tr><th>Measured</th><th class="r">Panel</th><th class="r">People</th><th>When</th><th>Source</th></tr>${s.layers.map(l => `<tr><td>${esc(l.assay)}</td><td class="r">${num(l.features)}</td><td class="r">${num(l.n ?? s.n)}</td><td class="one">${days(l)}</td><td class="grade ${l.evidence ?? "estimate"}">${GRADE[l.evidence] ?? "our estimate"}${l.n_source ? `; people ${l.n_source === "team" ? "from the team" : "estimated"}` : ""}</td></tr>`).join("")}</table></div>`;
}
$("#bench").addEventListener("click", e => { if (e.target.dataset.b) { bench = e.target.dataset.b; drawBoard(); } });
$("#often").innerHTML = Object.entries(HOW_OFTEN).map(([k, t]) => `<button type="button" data-k="${k}">${t}</button>`).join("");
$("#often").addEventListener("click", e => { if (e.target.dataset.k) { often = +e.target.dataset.k; drawBoard(); } });
$("#all").addEventListener("click", () => { everything = !everything; drawBoard(); });
$("#level").addEventListener("change", e => { level = +e.target.value; drawBoard(); });
$("#min").max = PEOPLE.length - 1;
$("#open").addEventListener("click", () => { const p = $("#panel"); p.hidden = !p.hidden; $("#open").setAttribute("aria-expanded", !p.hidden); });
$("#preset").addEventListener("click", e => { const p = PRESET[e.target.dataset.p]; if (p) { filter = structuredClone(p); drawBoard(); } });
$("#min").addEventListener("input", e => { filter.min = PEOPLE[+e.target.value]; drawBoard(); });
$("#panel").addEventListener("change", e => { const k = e.target.name; if (filter[k]) { filter[k] = [...$("#panel").elements[k]].filter(x => x.checked).map(x => x.value); drawBoard(); } });
$("#panel").addEventListener("submit", e => e.preventDefault());
$("#board").addEventListener("click", e => {
  const drop = e.target.closest("[data-drop]");
  if (drop) { remove(drop.dataset.drop); return; }
  const go = e.target.closest("[data-start]");
  if (go) { start(byId[go.dataset.start]); $("#plan").scrollIntoView(); return; }
  const b = e.target.closest(".row"); if (!b) return;
  const open = b.getAttribute("aria-expanded") !== "true", box = b.nextElementSibling;
  b.setAttribute("aria-expanded", open); box.hidden = !open;
  if (open) box.innerHTML = detail(byId[b.dataset.id]);
});

// ---------- what if more people did it?
const STEPS = [1, 2, 3, 5, 10, 20, 30, 50, 100, 200, 300, 500, 1000, 2000, 3000, 5000, 10000, 20000, 50000, 100000, 200000, 500000, 1000000];
const COMPARE = { "": ["As done", ""], half: ["With a control group", "A random half changes nothing, so the difference shows what the programme does."], switch: ["On and off", "Each person goes through every treatment and through a period without one, in random order. This scenario extends the schedule for each additional period."] };
const what = { id: duel[1], n: byId[duel[1]].n, compare: "" }, spaced = b => { const l = leaders(b); return [l[0], l[Math.floor(l.length / 3)], l[Math.floor(2 * l.length / 3)]]; };   // first, and one and two thirds down
const MARKS = { observe: spaced("observe"), intervene: spaced("intervene") };
let grid, curve;
const asked = (n = what.n) => resize(byId[what.id], n, n > 1 || what.compare === "switch" ? what.compare || null : null);
function drawCurve(kind) {
  const W = 420, H = 190, L = 34, T = 12, B = 34, refs = MARKS[kind].filter(s => s.id !== what.id), R = Math.max(78, 14 + 6.6 * Math.max(...refs.map(s => s.short.length))), pts = curve.map(c => c[kind] ?? 0), here = pts[grid.indexOf(what.n)];
  const top = Math.max(...pts, ...refs.map(s => s.levels[0][kind])) * 1.08, X = n => L + Math.log(n) / Math.log(grid.at(-1)) * (W - L - R), Y = v => T + (1 - v / top) * (H - T - B), step = [.005, .01, .02, .05, .1, .2].find(t => top / t <= 5) ?? .25;
  let b = ""; for (let v = 0; v <= top; v += step) b += `<line x1="${L}" x2="${W - R}" y1="${Y(v)}" y2="${Y(v)}" stroke="var(--${v ? "line" : "ink"})"/><text class="ax" x="${L - 6}" y="${Y(v) + 4}" text-anchor="end">${+(100 * v).toFixed(1)}</text>`;
  for (let n = 1; n <= grid.at(-1); n *= 10) b += `<text class="ax" x="${X(n)}" y="${H - 12}" text-anchor="middle">${n >= 1e6 ? "1M" : n >= 1000 ? n / 1000 + "k" : n}</text>`;
  let last = -99;                                          // names stay readable when two lines are close
  for (const s of [...refs].sort((a, b) => b.levels[0][kind] - a.levels[0][kind])) { const y = Y(s.levels[0][kind]); last = Math.max(y + 4, last + 13); b += `<line x1="${L}" x2="${W - R}" y1="${y}" y2="${y}" stroke="var(--soft)" stroke-dasharray="3 4"/><text x="${W - R + 6}" y="${last}">${esc(s.short)}</text>`; }
  const c = `var(--${kind === "observe" ? "accent" : "act"})`;
  b += `<path d="${grid.map((n, i) => `${i ? "L" : "M"}${X(n).toFixed(1)} ${Y(pts[i]).toFixed(1)}`).join("")}" fill="none" stroke="${c}" stroke-width="2"/><circle cx="${X(what.n)}" cy="${Y(here)}" r="6" fill="${c}" stroke="var(--bg)" stroke-width="2"/>`;
  b += grid.map((n, i) => `<rect x="${X(n) - 9}" y="${T}" width="18" height="${H - T - B}" fill="transparent" data-tip="${num(n)} ${n === 1 ? "person" : "people"}: ${pc(pts[i])}"/>`).join("");
  return `<figure><figcaption>${BENCH[kind][0]}, % by number of people</figcaption><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${BENCH[kind][0]} score against number of people. Now ${pc(here)}% at ${num(what.n)}.">${b}</svg></figure>`;
}
function drawWhat(fresh = true) {
  const s = byId[what.id];
  if (fresh) {
    $("#wlink").hidden = mine.includes(s);
    const periods = 1 + Math.max(1, (s.design?.arms ?? []).filter(a => a.gives.length || a.adaptive).length);
    const tooLong = s.layers.some(l => l.days && !Array.isArray(l.days) && l.days.for * periods / l.days.every >= 100001);
    $('#wcomp [data-c="switch"]').disabled = tooLong;
    if (tooLong && what.compare === "switch") what.compare = "";
    const least = what.compare || s.design?.crossover ? 1 : Math.max(1, s.design?.arms?.length ?? 1);    // a trial needs a person in every group
    grid = [...new Set([...STEPS, s.n, what.n])].filter(n => n >= least).sort((a, b) => a - b);
    if (!grid.includes(what.n)) what.n = grid.reduce((a, b) => Math.abs(b - what.n) < Math.abs(a - what.n) ? b : a);
    curve = grid.map(n => score(asked(n), ref, con));
    $("#wn").max = grid.length - 1;
    $("#wjump").innerHTML = [...new Set([1, 30, 50, 1000, s.n])].filter(n => n >= least).sort((a, b) => a - b).map(n => `<button type="button" data-n="${n}">${num(n)}${n === s.n && n > 1 ? " (actual)" : ""}</button>`).join("");
    for (const b of $("#wcomp").children) b.setAttribute("aria-pressed", b.dataset.c === what.compare);
  }
  const i = grid.indexOf(what.n), x = curve[i], list = leaders("observe").filter(t => t.id !== s.id).map(t => ({ t, v: t.levels[0].observe })).sort((a, b) => b.v - a.v), place = list.filter(o => o.v > x.observe).length, below = list[place];
  $("#wn").value = i; $("#wn").setAttribute("aria-valuetext", `${num(what.n)} people`); $("#wout").textContent = num(what.n);
  $("#wnote").textContent = what.n < 2 && what.compare === "half" ? "One person cannot be split in two. Add people to compare." : COMPARE[what.compare][1] || (s.design && !s.design.randomised ? "The original groups are retained without random assignment." : s.design ? "The groups stay as they were." : "Nobody is assigned a treatment.");
  $("#wnums").innerHTML = `<dl class="trio"><div><dt>Whole Human</dt><dd class="big">${pc(x.whole)}</dd></div><div><dt>Observe</dt><dd class="big">${pc(x.observe)}</dd></div><div><dt>Intervene</dt><dd class="big ${x.intervene == null ? "na" : ""}">${x.intervene == null ? "Not a trial" : pc(x.intervene)}</dd></div></dl>`;
  const pass = id => {                                   // the exact crossing, rounded to two figures
      const want = byId[id].levels[0].observe, k = curve.findIndex(c => c.observe >= want); if (k < 1) return k ? null : grid[0];
      let lo = grid[k - 1], hi = grid[k]; while (hi - lo > 1) { const mid = lo + Math.floor((hi - lo) / 2); if (score(asked(mid), ref, con).observe >= want) hi = mid; else lo = mid; }
      const unit = 10 ** Math.max(0, Math.floor(Math.log10(hi)) - 1); return Math.ceil(hi / unit) * unit;
    }, goal = [...list].reverse().find(o => o.v > (s.levels[0].observe ?? 0))?.t.id, need = goal && pass(goal);
  $("#wsay").textContent = `${what.n === 1 ? "One person" : `${num(what.n)} people`} studied this way would come ${place + 1} of ${list.length + 1} on Observe${below && x.observe > .0005 ? `, just above ${below.t.short}` : ""}. ` + (!goal ? "" : need ? `It takes about ${num(need)} to pass ${byId[goal].short}, the next study above the original.` : `At the tested sizes this design does not pass ${byId[goal].short}: too little is measured in each one.`) + (what.n > 1 && s.n === 1 ? " These are different people, not copies of one person. Copies would add nothing." : "");
  $("#wcurves").innerHTML = drawCurve("observe") + (x.intervene == null ? "" : drawCurve("intervene"));
  $("#wmap").innerHTML = map(asked(), true);
}
$("#wcomp").innerHTML = Object.entries(COMPARE).map(([k, [n]]) => `<button type="button" data-c="${k}">${n}</button>`).join("");
$("#wn").addEventListener("input", e => { what.n = grid[+e.target.value]; drawWhat(false); });
$("#wjump").addEventListener("click", e => { if (e.target.dataset.n) { what.n = +e.target.dataset.n; drawWhat(false); } });
$("#wcomp").addEventListener("click", e => { if (e.target.dataset.c != null) { what.compare = e.target.dataset.c; drawWhat(); } });
$("#wstudy").addEventListener("change", e => { what.id = e.target.value; what.n = byId[what.id].n; drawWhat(); });
$("#wplan").addEventListener("click", () => { start({ ...asked(), name: `${byId[what.id].name}, ${num(what.n)} ${what.n === 1 ? "person" : "people"}` }); $("#plan").scrollIntoView(); });
$("#wlink").addEventListener("click", async e => {
  const url = `${location.origin}${location.pathname}#whatif=${what.id},${what.n}${what.compare ? "," + what.compare : ""}`;
  history.replaceState(null, "", url);
  try { await navigator.clipboard.writeText(url); e.target.textContent = "Copied"; } catch { e.target.textContent = "Link is in the address bar"; }
  setTimeout(() => { e.target.textContent = "Copy link"; }, 1800);
});
function openLink() {
  const m = location.hash.match(/^#whatif=([\w-]+),(\d+)(?:,(half|switch))?$/);
  if (!m || !byId[m[1]] || !byId[m[1]].n || +m[2] < 1) return false;
  Object.assign(what, { id: m[1], n: Math.min(1e6, +m[2]), compare: m[3] ?? "" }); return true;
}

// ---------- planner
const TIMES = { keep: ["As now", null], once: ["Once", [0]], twice: ["Before and after 8 weeks", [0, 56]], quarter: ["Every 3 months for a year", [0, 90, 180, 270, 365]], month: ["Monthly for a year", Array.from({ length: 13 }, (_, i) => 30 * i)], week: ["Weekly for 3 months", Array.from({ length: 13 }, (_, i) => 7 * i)] };
const split = (n, ...g) => ({ randomised: true, arms: g.map(x => ({ n: Math.floor(n / g.length) + Number(g.indexOf(x) < n % g.length), gives: x.filter(v => v !== "*"), ...(x.includes("*") ? { adaptive: true } : {}) })) });
const GROUPS = {
  keep: ["As now", null], none: ["Nobody is treated", () => undefined], single: ["Everyone gets the treatment", n => ({ randomised: false, arms: [{ n, gives: ["A"] }] })],
  two: ["Treatment or control", n => split(n, [], ["A"])], three: ["Two treatments and control", n => split(n, [], ["A"], ["B"])], combo: ["A combination or control", n => split(n, [], ["A", "B"])],
  factorial: ["Factorial: neither, each, both", n => split(n, [], ["A"], ["B"], ["A", "B"])], personal: ["Personalised care or control", n => split(n, [], ["A", "*"])], full: ["Factorial plus personalised care", n => split(n, [], ["A"], ["B"], ["A", "B"], ["A", "B", "*"])],
};
let own, sizeBase;
const BLANK = { id: "my-study", name: "My study", short: "My study", status: "draft", group: "draft", organism: "human", n: 200, url: "", summary: "",
  layers: [["proteome", 2900], ["microbiome", 1000], ["clinical", 40]].map(([system, features]) => ({ system, assay: sys[system].standard.assay, features, n: 200, days: [0, 56], evidence: "estimate" })),
  design: { randomised: true, arms: [{ n: 100, gives: ["A"] }, { n: 100, gives: [] }] } };
function start(s, message = "") {
  own = structuredClone(s); own.from = s.name;
  if (!own.design) delete own.design;
  for (const k of ["levels", "range", "place", "first", "person_depth", "depth_repeats", "first_any_weights", "wxd", "coordinated_wxd", "width", "depth", "coherence", "lambda2", "bridge", "calendar_reversals"]) delete own[k];
  sizeBase = structuredClone(own);
  form(message); redraw();
}
function leadLayer(system) {
  const ls = (own.layers ?? []).filter(l => l.system === system);
  return ls.length ? ls.reduce((a, b) => (b.features > a.features ? b : a), ls[0]) : null;
}
function form(message = "") {
  const bySys = {};
  for (const l of own.layers ?? []) (bySys[l.system] ??= []).push(l);
  const opt = (o, v) => Object.entries(o).map(([k, [n]]) => `<option value="${k}"${k === v ? " selected" : ""}>${n}</option>`).join("");
  $("#form").innerHTML = `<p class="note" id="msg" tabindex="-1">${message || `Working from ${esc(own.from)}.`}</p>
    <label class="stack">Name<input name="name" maxlength="80" autocomplete="off" value="${esc(own.name)}"></label>
    <div class="pair"><label>People<input name="n" type="number" min="1" step="1" value="${own.n ?? ""}"></label><label>Dynamic visits<select name="times">${opt(TIMES, "keep")}</select></label><label>Groups<select name="groups">${opt(GROUPS, "keep")}</select></label></div>
    <p class="note" id="protocol"></p>
    <fieldset><legend>Assays and distinct outputs</legend><p class="note">A count edits the widest panel by feature count. Identified analytes and spectra stay locked.</p><div class="sys">${ref.systems.map(s => {
      const ls = bySys[s.id] ?? [], top = leadLayer(s.id);
      const badge = ls.length > 1 ? ` <em class="multi" data-tip="${esc(ls.map(l => `${l.assay} (${num(l.features)} features, ${num(l.n ?? own.n)} people)`).join("; "))}">(${ls.length})</em>` : "";
      return `<div class="assay"><label><input type="checkbox" name="s" value="${s.id}"${top ? " checked" : ""}><span data-tip="${esc(s.reads)}">${esc(s.name)}${badge}</span></label><input type="number" min="1" name="f-${s.id}" aria-label="${esc(s.name)} features" value="${top?.features ?? s.standard.features}"${top?.eigenvalues || top?.analytes ? " readonly" : top ? "" : " disabled"}></div>`;
    }).join("")}</div></fieldset>
    <div class="links"><button type="button" name="keep" class="main">Add to the leaderboard</button><button type="button" name="save">Download study card</button><a class="note" href="contribute.html">Send it to the public database</a></div>`;
}
function scale(n) {
  if (sizeBase.n) { own = { ...resize(sizeBase, n), name: own.name, short: own.short }; return; }
  own.n = n;
  for (const l of own.layers) l.n = n;
  own.design?.arms.forEach((a,i,arr) => { a.n = Math.floor(n / arr.length) + Number(i < n % arr.length); });
  sizeBase = structuredClone(own);
}
$("#form").addEventListener("submit", e => e.preventDefault());
$("#form").addEventListener("change", e => {
  const t = e.target, f = $("#form");
  if (t.name === "name") { own.name = own.short = t.value.trim() || "My study"; return; }
  if (t.name === "n") { const n = t.valueAsNumber; if (!Number.isSafeInteger(n) || n < 1) { t.value = own.n ?? ""; return; } scale(n); }
  if (t.name === "times" && TIMES[t.value][1]) { for (const l of own.layers) if (sys[l.system].changes) l.days = TIMES[t.value][1]; delete own.episodes; }
  if (t.name === "groups" && GROUPS[t.value][1]) {
    const design = GROUPS[t.value][1](own.n);
    if (design && (!own.n || design.arms.length > own.n)) {
      $("#msg").textContent = "Enter at least one participant per group first."; t.value = "keep"; return;
    }
    for (const l of own.layers) delete l.arms;
    if (design) own.design = design; else delete own.design;
  }
  if (t.name === "s") {
    const box = f.elements[`f-${t.value}`]; box.disabled = !t.checked;
    if (!t.checked) {
      box.readOnly = false;
      for (const e of own.episodes ?? []) e.systems = e.systems.filter(id => id !== t.value);
    }
    own.layers = own.layers.filter(l => l.system !== t.value);
    if (t.checked) own.layers.push({ system: t.value, assay: sys[t.value].standard.assay, features: +box.value, n: own.n, days: sys[t.value].changes ? mainSchedule(own) : [0], evidence: "estimate" });
  }
  if (t.name?.startsWith("f-")) {
    const l = leadLayer(t.name.slice(2));
    if (l && !t.readOnly && Number.isSafeInteger(+t.value) && +t.value > 0) l.features = +t.value;
    if (l) t.value = l.features;
  }
  if (t.name !== "n") sizeBase = structuredClone(own);
  if (t.name === "s") { form(); $("#form [name=s][value=" + t.value + "]").focus({ preventScroll: true }); }
  if (t.name === "times" || t.name === "groups") t.value = "keep";
  redraw();
});
$("#form").addEventListener("click", async e => {
  if (e.target.name === "save") {
    const errors = check(card(), ref);
    if (errors.length) { $("#msg").textContent = errors[0]; return; }
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([JSON.stringify(card(), null, 1)], { type: "application/json" }));
    a.download = `${card().id}.json`; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  }
  if (e.target.name === "keep") {
    const s = card(), bad = check(s, ref);
    if (bad.length) { $("#msg").innerHTML = `<span class="err">${esc(bad[0])}.</span>`; return; }
    keep(s); store(); bench = s.design ? "intervene" : "observe"; refresh(); $("#board").scrollIntoView();
  }
});

// ---------- find any trial: the examples first, then ClinicalTrials.gov
const REGISTRY = "https://clinicaltrials.gov/api/v2/studies", STATE = { COMPLETED: "Completed", RECRUITING: "Recruiting", ACTIVE_NOT_RECRUITING: "Running", NOT_YET_RECRUITING: "Not started", ENROLLING_BY_INVITATION: "By invitation", TERMINATED: "Stopped early", WITHDRAWN: "Withdrawn", SUSPENDED: "Paused" };
const say = html => { $("#found").innerHTML = html; };
const hit = (attr, name, line) => `<li><button type="button" ${attr}><b>${esc(name)}</b><span>${esc(line)}</span></button></li>`;
async function ask(path) {
  let r; try { r = await fetch(REGISTRY + path); } catch { throw new Error("ClinicalTrials.gov cannot be reached. Check your connection."); }
  if (!r.ok) throw new Error(r.status === 404 ? "ClinicalTrials.gov has no such trial." : "ClinicalTrials.gov did not answer. Try again.");
  return r.json();
}
let searches = 0;
async function find(q, page = "") {
  const turn = ++searches, words = q.toLowerCase().split(/\s+/), near = page ? [] : data.studies.filter(s => s.status !== "hypothetical" && words.every(w => `${s.name} ${s.short} ${s.id} ${s.summary}`.toLowerCase().includes(w))).slice(0, 6);
  const mineHtml = near.length ? `<h3>In AniBench</h3><ul class="hits">${near.map(s => hit(`data-example="${s.id}"`, s.short, `${num(s.n)} ${s.n === 1 ? "person" : "people"}. Every assay entered and scored`)).join("")}</ul>` : "";
  if (!page) say(mineHtml + '<p class="note">Searching ClinicalTrials.gov.</p>');
  try {
    const id = q.trim().toUpperCase();
    if (/^NCT\d{8}$/.test(id)) { await openTrial(id); return; }
    const r = await ask(`?query.term=${encodeURIComponent(q)}&pageSize=10&countTotal=true&fields=NCTId,BriefTitle,OverallStatus,EnrollmentCount,StudyType${page ? `&pageToken=${encodeURIComponent(page)}` : ""}`);
    if (turn !== searches) return;
    const list = (r.studies ?? []).map(({ protocolSection: p }) => { const n = p.designModule?.enrollmentInfo?.count; return hit(`data-nct="${esc(p.identificationModule.nctId)}"`, p.identificationModule.briefTitle ?? p.identificationModule.nctId, [p.identificationModule.nctId, n ? `${num(n)} people` : "number of people not given", STATE[p.statusModule?.overallStatus] ?? "Status unknown", p.designModule?.studyType === "INTERVENTIONAL" ? "Trial" : "Observational"].join(". ")); }).join("");
    if (page) { $("#more").remove(); $("#registry").insertAdjacentHTML("beforeend", list); }
    else say(mineHtml + (list ? `<h3>${num(r.totalCount ?? 0)} on ClinicalTrials.gov</h3><ul class="hits" id="registry">${list}</ul>` : `<p>ClinicalTrials.gov has nothing for “${esc(q)}”. Try fewer words, or upload the design yourself.</p>`));
    if (r.nextPageToken) { $("#found").insertAdjacentHTML("beforeend", '<button type="button" id="more">Show more</button>'); $("#more").onclick = () => find(q, r.nextPageToken); }
  } catch (x) { if (turn === searches) say(mineHtml + `<p class="err">${esc(x.message)}</p>`); }
}
async function openTrial(id) {
  if (!/^NCT\d{8}$/.test(id)) throw new Error("Invalid registry identifier.");
  const turn = searches, s = draft(await ask(`/${id}`), ref), none = !s.layers.length;
  if (turn !== searches) return;
  start(s, `First draft of ${esc(s.name)} (<a href="https://clinicaltrials.gov/study/${id}" target="_blank" rel="noopener">${id}</a>). The registry lists outcomes, not assays, so check every line against the paper. ${none ? "It names nothing we could match to a body system. Tick what was measured." : ""}${s.n ? "" : ' <span class="err">It gives no number of people. Enter one to get a score.</span>'}`);
  opened();
}
const opened = () => { searches++; say(""); $("#msg").focus({ preventScroll: true }); $("#msg").scrollIntoView({ block: "center" }); };
$("#find").addEventListener("submit", e => { e.preventDefault(); const q = $("#q").value.replace(/[^\p{L}\p{N}.' -]+/gu, " ").trim(); if (q) find(q); });    // the registry refuses other signs
$("#found").addEventListener("click", async e => {
  const b = e.target.closest("[data-example],[data-nct]"); if (!b) return;
  if (b.dataset.example) { start(byId[b.dataset.example]); opened(); return; }
  b.disabled = true; searches++;
  try { await openTrial(b.dataset.nct); } catch (x) { b.disabled = false; b.insertAdjacentHTML("beforeend", `<span class="err">${esc(x.message)}</span>`); }
});
$("#file").addEventListener("change", async e => { if (e.target.files[0]) await readFile(e.target.files[0]); e.target.value = ""; });
$("#blank").addEventListener("click", () => { start({ ...BLANK, layers: [], design: undefined }, "Add your assays and groups below."); opened(); });
$("#ask").addEventListener("click", async e => {
  const text = `Read the attached paper and describe the study as an AniBench study card. Answer with one JSON object and nothing else.

Fields: "name"; "n" (people in the study); "summary" (one plain sentence); "url" (link to the paper); "layers" (one entry per assay the paper reports); "design" (only if people were assigned to something).
Each layer: "system" (one of: ${ref.systems.map(s => s.id).join(", ")}); "assay"; "features" (distinct analytes kept after quality control, one per reported questionnaire composite); "n" (people with usable data for this assay); "days" (days from the start, day 0 and earlier count as before treatment, for example [0, 56], or {"every": 1, "for": 56} for a daily measure); "evidence" ("paper" if the paper states it, "estimate" if you had to infer any number).
Design: {"randomised": true or false, "crossover": true only for a crossover, "arms": [{"n": people, "gives": ["names of active treatments"]}]}. Leave "gives" empty for placebo, usual care or no treatment. Write dose after the name. Doses collapse unless dose alone distinguishes groups. If only some arms had an assay, add "arms" to that layer with their numbers, counted from 1.
Rules: include every assay the paper reports. Never invent a number. If the paper does not give one, use your best reading and mark the layer "estimate". List what you were unsure about in "notes".`;
  try { await navigator.clipboard.writeText(text); e.target.textContent = "Copied"; setTimeout(() => { e.target.textContent = "Copy instructions"; }, 1800); }
  catch { say(`<label class="stack">Copy these instructions<textarea rows="10" readonly>${esc(text)}</textarea></label>`); }
});

// ---------- your own studies: kept in this browser only
const card = () => { const { from, ...c } = own, name = c.name === own.from && byId[c.id] && !mine.includes(byId[c.id]) ? `${c.name}, changed` : c.name; return { ...c, id: "my-" + (name.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "") || "study").replace(/^my-/, ""), name, short: name.slice(0, 40), status: "draft", group: "draft", url: "" }; };
function keep(s) {
  const x = [null, 1, 2, 3, 4].map(l => score(s, ref, con, l)), row = { ...s, levels: x, person_depth: x[0].person_depth, depth_repeats: x[0].depth_repeats }, at = mine.findIndex(m => m.id === s.id);
  if (at < 0) mine.push(row); else mine[at] = row;
  byId[s.id] = row;
}
function store() { try { localStorage.setItem("anibench.mine", JSON.stringify(mine.map(({ levels, person_depth, depth_repeats, ...s }) => s))); } catch { /* private window: kept until the page closes */ } }
function restore() { try { for (const s of JSON.parse(localStorage.getItem("anibench.mine") ?? "[]")) if (/^my-[a-z0-9-]+$/.test(s?.id) && !check(s, ref).length) keep(s); } catch { /* nothing readable saved */ } }
function remove(id) {
  mine.splice(mine.findIndex(m => m.id === id), 1); delete byId[id]; store();
  duel.forEach((d, i) => { if (d === id) duel[i] = leaders(i ? "intervene" : "observe")[0].id; });
  if (what.id === id) { what.id = duel[1]; what.n = byId[what.id].n; }
  refresh(); form(); redraw();
}
async function readFile(file) {
  try {
    if (file.size > 2e6) throw new Error("This file is larger than 2 MB. A study card is a short description, not the data itself.");
    const turn = ++searches, text = (await file.text()).replace(/^\uFEFF/, "");
    if (turn !== searches) return;
    const s = /\.csv$/i.test(file.name) ? { ...fromCsv(text, ref), name: file.name.replace(/\.csv$/i, "") } : JSON.parse(text), bad = check({ status: "draft", id: "my-study", ...s }, ref);
    if (bad.length) throw new Error(`${file.name}: ${bad.slice(0, 3).join("; ")}.`);
    start({ ...s, id: "my-study", short: s.name.slice(0,40), status: "draft", group: "draft", url: "" }, `Loaded ${esc(file.name)}: ${s.layers.length} ${s.layers.length === 1 ? "assay" : "assays"}.${s.design ? "" : " It names no treatment groups. Choose them under Groups if this is a trial."}`); opened();
  } catch (x) { say(`<p class="err">${esc(x instanceof SyntaxError ? `${file.name} is not a readable JSON file.` : x.message)}</p>`); }
}
$("#caps").addEventListener("submit", e => {
  e.preventDefault();
  const f=e.currentTarget.elements, el=$("#feasible");
  if(!own.n) { el.textContent="Enter the number of people first."; return; }
  const result=plan(own,ref,con,{budget_usd:+f.budget.value,max_hours:+f.hours.value,steps:+f.steps.value});
  el.innerHTML=result.reason ? esc(result.reason) : result.plans.map(r=>
    `<p><b>${esc(r.actions.join(" → "))}</b> · +${pc(r.gain,4)} points · $${num(r.cost_usd)} · ${r.participant_hours.toFixed(2)} h</p>`).join("");
  if(result.unpriced.length) el.innerHTML+=`<p class="note">Unpriced changes excluded · ${esc(result.unpriced.join(", "))}</p>`;
});
function redraw() {
  $("#feasible").textContent="";
  const arms = own.design?.arms ?? [];
  const clinic = mainSchedule(own);
  $("#protocol").textContent = (arms.length ? (own.design.randomised ? "Randomised" : "Nonrandomised") + " · " + arms.map(a => (a.n ?? "?") + " " + (a.gives.join(" + ") || "control")).join(" / ") : "Observational") +
    " · " + own.layers.length + " assays · " + (own.layers.length ? (own.layers.every(l => visitDays(l).length > 24) ? "dense schedules" : clinic.join(", ") + " (main visit days)") : "no visits");
  if (!own.n) { $("#result").innerHTML = "<p>Enter the number of people to get a score.</p>"; return; }
  const x = score(own, ref, con), next = improve(own, ref, con).filter(o => o.gain > 0);
  redraw.next = next;
  $("#result").innerHTML = `<dl class="trio"><div><dt>Whole Human</dt><dd class="big">${pc(x.whole)}</dd></div><div><dt>Observe</dt><dd class="big">${pc(x.observe)}</dd></div><div><dt>Intervene</dt><dd class="big ${x.intervene == null ? "na" : ""}">${x.intervene == null ? "Not a trial" : pc(x.intervene)}</dd></div></dl>
    <dl class="fam" style="margin:0 0 1.4rem">${parts(x.families, x.intervene != null)}</dl>
    ${indicators(x, own, con)}${proposals(next)}
    <details><summary>Inspect system coverage</summary>${map(own, true)}</details>
    `;
}
$("#result").addEventListener("click", e => {
  if (e.target.closest("[data-plan]")) {
    redraw.road = road(own, ref, con);
    planPath($("#result"), redraw.road);
    return;
  }
  const b = e.target.closest("[data-i]"), all = e.target.closest("[data-road]");
  if (!b && !all) return;
  const item = all ? redraw.road : redraw.next[b.dataset.i];
  own = item.study;
  sizeBase = structuredClone(own);
  form(esc(own.from) + " · " + (all ? item.path.length + " changes applied" : esc(item.change)));
  redraw();
  $("#msg").focus({ preventScroll: true });
});

// ---------- model challenge
function dots(rows, extra) {
  const all = rows.flatMap(r => [r.lo, r.hi, ...extra.map(k => r[k])]), lo = Math.min(0, ...all) - 2, hi = Math.max(0, ...all) + 2, L = 118, W = 520, H = 34, X = v => L + (W - L - 12) * (v - lo) / (hi - lo);
  const step = hi - lo > 45 ? 20 : 10, ticks = []; for (let v = Math.ceil(lo / step) * step; v <= hi; v += step) ticks.push(v);
  return `<svg viewBox="0 0 ${W} ${rows.length * H + 26}" role="img" aria-label="Gain over the baseline for each layer">${ticks.map(v => `<line x1="${X(v)}" x2="${X(v)}" y1="0" y2="${rows.length * H}" stroke="var(--${v ? "line" : "ink"})"/><text class="ax" x="${X(v)}" y="${rows.length * H + 18}" text-anchor="middle">${v > 0 ? "+" : ""}${v}%</text>`).join("")}${rows.map((r, i) => {
    const y = i * H + H / 2, t = `${sys[r.target].name}: ${r.gain > 0 ? "+" : ""}${r.gain}%, 90% range ${r.lo} to ${r.hi}, ${r.people} people` + (extra.length ? `. Another person's data: ${r.wrong_person}%. Shuffled answers: ${r.permuted}%` : "");
    return `<g data-tip="${esc(t)}"><rect x="0" y="${y - H / 2}" width="${W}" height="${H}" fill="transparent"/><text x="0" y="${y + 4}">${esc(sys[r.target].name.replace("Metabolites and lipids", "Metabolites").replace("Clinical physiology", "Clinical labs"))}</text>${extra.map((k, j) => `<path d="M${X(r[k]) - 4} ${y - 4}l8 8m0 -8l-8 8" stroke="var(--soft)" stroke-width="1.5" opacity="${j ? .5 : 1}"/>`).join("")}<line x1="${X(r.lo)}" x2="${X(r.hi)}" y1="${y}" y2="${y}" stroke="var(--accent)" stroke-width="2"/><circle cx="${X(r.gain)}" cy="${y}" r="5" fill="var(--accent)" stroke="var(--bg)" stroke-width="2"/></g>`;
  }).join("")}</svg>`;
}
const val = data.validation;
if (val && $("#validation")) {
  const { observe: o, intervene: i } = val;
  $("#validation").innerHTML = `<figure class="valbox"><img src="figures/validation.svg" alt="Historical split-half recovery by design">
    <figcaption><b>Earlier calibration, ${val.splits} splits of the same datasets used to estimate prior scales.</b>
    For ${o.matched_designs} iPOP designs with ${o.people_tested} participants, six systems and full panels, visits and linkage varied. Between-system recovery tracked the earlier score (Spearman ρ = ${o.matched_between_rho.toFixed(2)}). The simple baseline was constant, so its ρ is undefined. The best linked design recovered ${o.matched_linkage_gain.toFixed(1)} times the unlinked design’s between-system pattern.
    Across ${o.designs_tested} iPOP designs, ρ was ${o.rho.toFixed(2)} versus ${o.rho_trivial.toFixed(2)} for the baseline. Across ${i.designs_tested} plasma-exchange designs it was ${i.rho.toFixed(2)} versus ${i.rho_trivial.toFixed(2)}. Neither comparison validates the new coordination index.</figcaption></figure>`;
}
const hid = data.models.rows.filter(r => r.task === "hidden-layer"), nxt = data.models.rows.filter(r => r.task === "next-visit"), solved = hid.filter(r => r.lo > 0).length;
$("#tasks").innerHTML = `<div><h3>Guess a hidden layer</h3><p>Hide one layer and predict it from the other five. Ridge regression reduced squared error against the training mean with a positive lower interval bound in ${solved} of ${hid.length} layers. Clinical labs are the most predictable, at +${hid[0].gain}%.</p>${dots(hid, ["wrong_person", "permuted"])}<p class="note">Dots show percentage error reduction. Negative values mean higher error. Crosses are checks: the same model given another person’s data, or shuffled answers. They should fall at or below zero, and they do.</p></div>
  <div><h3>Predict the next visit</h3><p>Beat a person’s own smoothed history. The whole-layer model had higher squared error in all ${nxt.filter(r => r.gain < 0).length} layers.</p>${dots(nxt, [])}<p class="note">Relative to the last value, using the latest value and running mean of each feature cuts squared error by ${Math.min(...nxt.map(r => Math.round(r.own_history_vs_last_value)))} to ${Math.max(...nxt.map(r => Math.round(r.own_history_vs_last_value)))}% on these tasks.</p></div>`;

// ---------- stress tests and constants
const L = id => byId[id]?.levels[0], cheats = [
  ["ch-million", "One question to a million people", "Size alone is not knowledge"], ["ch-two", "Two people, everything measured", "Two people cannot show what goes with what"],
  ["ch-five", "Five people, everything measured", "Good for large effects, blind to small ones"],
  ["ch-phone", "10,000 people, phone app only, randomised", "Strong on what a phone can see, zero on molecules"],
  ["ch-linked", "Three panels on the same 50 people", "The honest version"], ["ch-copied", "The same panels, run twice", "Exactly the same score"], ["ch-unlinked", "The same panels on different people", "No links between systems"],
  ["ch-factorial", "Two drugs, tested apart and together", "Shows what each one does"], ["ch-combo", "The same two drugs in one pill", "Cannot say which one worked"], ["ch-uncontrolled", "600 treated, no control group", "Cannot tell the treatment from everything else"],
  ["ch-mouse", "A deep mouse study", "Living people only"], ["ch-cells", "A large cell atlas", "Living people only"], ["ch-reference", "2,500 people, all systems, every month", "Even this leaves plenty to learn"]];
$("#cheats").innerHTML = `<tr><th>Study</th><th>What should happen</th><th class="r">Between systems</th><th class="r">Observe</th><th class="r">Observe, large effects only</th><th class="r">Intervene</th></tr>` + cheats.map(([id, n, w]) => `<tr><td>${n}</td><td>${w}</td><td class="r">${pc(L(id).families.between, 2)}</td><td class="r">${pc(L(id).observe, 2)}</td><td class="r">${pc(byId[id].levels[1].observe, 2)}</td><td class="r">${pc(L(id).intervene, 2)}</td></tr>`).join("");
const WORD = { tau_within: "Two features in one system", tau_between: "Two systems, across people", tau_change: "Two systems, moving in one person", tau_effect: "A treatment effect, in standard deviations", tau_together: "Two systems responding together", tau_personal: "How much people differ in response, in SD" };
$("#taus").innerHTML = `<tr><th>Typical true size (τ), measured in people</th><th class="r">Value</th><th class="r">Lowest to highest layer</th></tr>` + Object.entries(WORD).map(([k, w]) => { const m = Object.values(con[k].measured); return `<tr><td>${w}</td><td class="r">${con[k].value.toFixed(3)}</td><td class="r">${Math.min(...m).toFixed(2)} to ${Math.max(...m).toFixed(2)}</td></tr>`; }).join("");

// A design sent from the home page: #design=study,share of people,assays
function openDesign() {
  const [id, share, ...keys] = (location.hash.match(/^#design=(.+)$/)?.[1] ?? "").split("%2C").join(",").split(","), s = byId[id], k = keys.filter(k => Object.hasOwn(ADDS, k));
  if (!s || !(+share > 0 && +share <= 1)) return false;
  start({ ...k.reduce((x, key) => add(x, key, +share), s), name: k.length ? `${s.short} with ${k.map(x => ADDS[x].name.replace(/^a /, "")).join(", ")}` : s.name }); return true;
}
const linked = openLink();
function refresh() { drawDuel(); drawBoard(); $("#wstudy").innerHTML = lists(what.id) + group("The ideal study", [byId["ch-reference"]], what.id); drawWhat(); }
editUnits($("#units"), ref, con, () => { redraw(); drawDuel(); });
restore(); refresh(); start(BLANK, "This is an example. Change anything.");
const selected = studies.find(s => s.id === new URLSearchParams(location.search).get("study"));
if (selected) {
  start(selected, esc(selected.name) + (selected.status === "hypothetical" ? " · Hypothetical" : ""));
  $("#plan").scrollIntoView();
} else if (openDesign()) $("#plan").scrollIntoView(); else if (linked) $("#whatif").scrollIntoView();
else if (["#intelligence","#plan","#whatif","#compare","#board","#stress","#models","#method"].includes(location.hash)) $(location.hash).scrollIntoView();
