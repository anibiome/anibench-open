import { score } from "./engine.mjs";
import { ahead, standard } from "./studies.mjs";
import { ADDS, compare } from "./story.mjs";
import { esc, gapChart, pc, people, readingsChart } from "./charts.mjs";

const $ = q => document.querySelector(q);
const { reference: ref, constants: con, studies } = await fetch("data.json").then(r => r.json()), byId = Object.fromEntries(studies.map(s => [s.id, s]));
const ranked = studies.filter(standard), planned = studies.filter(ahead);
const board = (b, k) => ranked.filter(s => s.levels[0][b] != null || b === "depth").sort((x, y) => b === "depth" ? y.person_depth - x.person_depth : y.levels[0][b] - x.levels[0][b]).slice(0, k);
const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;

const tip = $("#tip");
document.addEventListener("pointermove", e => {
  const t = e.target.closest?.("[data-tip]"); tip.hidden = !t; if (!t) return;
  tip.textContent = t.dataset.tip;
  tip.style.left = Math.min(e.clientX + 14, innerWidth - tip.offsetWidth - 8) + "px"; tip.style.top = (e.clientY + 18 + tip.offsetHeight > innerHeight ? e.clientY - tip.offsetHeight - 12 : e.clientY + 18) + "px";
});

// ---------- the cover: 256 questions as dots, filled by one example at a time
const n = ref.systems.length, cells = Object.fromEntries(ranked.map(s => [s.id, score(s, ref, con).cells])), TOP = { between: 0, change: 0 };
for (const c of Object.values(cells)) for (const v of Object.values(c)) if (typeof v === "object") for (const k in TOP) TOP[k] = Math.max(TOP[k], v[k]);
$("#field").innerHTML = `<svg viewBox="0 0 ${n} ${n}" role="img" aria-label="A grid of dots. Each dot is a question about one or two body systems.">${ref.systems.map((_, i) => ref.systems.map((_, j) => `<circle class="bed" cx="${j + .5}" cy="${i + .5}" r=".07"/><circle class="${j > i ? "moves" : "rests"}" cx="${j + .5}" cy="${i + .5}" r="0"/>`).join("")).join("")}</svg>`;
const dots = [...document.querySelectorAll("#field circle:not(.bed)")], cast = [...new Set([...board("observe", 2), ...board("intervene", 2), ...board("depth", 2)])];
function play(s) {
  ref.systems.forEach((a, i) => ref.systems.forEach((b, j) => {
    const c = i === j ? cells[s.id][a.id] ?? 0 : cells[s.id][i < j ? `${a.id}~${b.id}` : `${b.id}~${a.id}`], v = i === j ? c : c ? (j > i ? c.change / TOP.change : c.between / TOP.between) : 0;
    dots[i * n + j].style.r = v ? (.09 + .35 * Math.min(1, Math.sqrt(v))).toFixed(3) : 0;
  }));
  $("#fieldnote").innerHTML = `<b>${esc(s.short)}</b>, ${people(s.n)}. Each dot is a question about the body, and it grows with how well this study can answer it. Orange: how systems move together over time.`;
}
let turn = 0; play(cast[0]);
if (!calm) setInterval(() => { if (!document.hidden) play(cast[++turn % cast.length]); }, 4500);

// ---------- charts
$("#readings").innerHTML = readingsChart(ranked, planned);
$("#readnote").textContent = "Assay features multiplied by visits, without the genome. More values do not always mean more knowledge: many of them repeat each other. That is why the score counts questions answered, not values. The deepest examples get most of their values from methylation.";
$("#gap").innerHTML = gapChart(ranked, planned);
$("#gapnote").textContent = "Depth is the share of 16 body systems the study reads in an average participant. We name the studies that no other example beats on both people and depth, and the planned or made-up ones where there is room.";
$("#exlead").textContent = `ClinicalTrials.gov alone lists more than 470,000 trials. These ${ranked.length} studies are examples, so you can see how the bench works. The place that matters is the one for your trial.`;
$("#tops").innerHTML = [["observe", "Observe"], ["intervene", "Intervene"], ["depth", "Depth per person"]].map(([b, t]) => `<div><h3>${t}</h3><ol>${board(b, 5).map(s => `<li><span>${esc(s.short)}</span><b>${pc(b === "depth" ? s.person_depth : s.levels[0][b])}</b></li>`).join("")}</ol></div>`).join("");

// ---------- what if you added an assay?
const ask = { id: $("#design").dataset.study, adds: [$("#design").dataset.add], share: 1 };
const part = (label, list) => `<optgroup label="${label}">${[...list].sort((a, b) => a.name.localeCompare(b.name)).map(s => `<option value="${esc(s.id)}"${s.id === ask.id ? " selected" : ""}>${esc(s.name)}</option>`).join("")}</optgroup>`;
$("#astudy").innerHTML = part("Planned or hypothetical", planned) + part("Finished and running", ranked);
$("#aadd").innerHTML = Object.entries(ADDS).map(([k, a]) => `<button type="button" data-k="${k}">${esc(a.name.replace(/^a /, "").replace(/^./, c => c.toUpperCase()))}</button>`).join("");
function drawAsk() {
  const s = byId[ask.id], { before: a, after: z } = compare(s, ask.adds, ask.share, ref, con), names = ask.adds.map(k => ADDS[k].name), what = names.length < 2 ? names[0] : `${names.slice(0, -1).join(", ")} and ${names.at(-1)}`;
  $("#askh").textContent = names.length ? `What if you added ${what}?` : "What would you add?";
  for (const x of $("#aadd").children) x.setAttribute("aria-pressed", ask.adds.includes(x.dataset.k));
  for (const x of $("#ashare").children) x.setAttribute("aria-pressed", +x.dataset.v === ask.share);
  const max = Math.max(...studies.filter(t => t.status !== "hypothetical").map(t => t.levels[0].whole), z.whole) * 1.02, row = (k, t) => a[k] == null ? "" : `<div><dt>${t}</dt><dd><span>${pc(a[k])}</span> <b>${pc(z[k])}</b></dd></div>`, gain = z.whole / a.whole - 1;
  $("#aout").innerHTML = `<p class="jumpup"><span>${pc(a.whole)}</span><svg viewBox="0 0 60 20" aria-hidden="true"><path class="dash" d="M2 10h48"/><circle cx="55" cy="10" r="4"/></svg><b>${pc(z.whole)}</b><small>Whole Human score${names.length ? `, ${gain < .005 ? "no real change" : `up ${pc(gain, 0)}%`}` : ""}</small></p>
    <div class="track" aria-hidden="true"><i style="width:${100 * z.whole / max}%"></i><b style="width:${100 * a.whole / max}%"></b></div>
    <dl class="pairs">${row("observe", "Observe")}${row("intervene", "Intervene")}${row("person_depth", "Depth per person")}<div><dt>Pairs of systems read together</dt><dd><span>${a.pairs}</span> <b>${z.pairs}</b></dd></div><div><dt>Groups of three</dt><dd><span>${a.triples}</span> <b>${z.triples}</b></dd></div></dl>
    <p class="note">${names.length && z.systems === a.systems ? "This trial already reads that system, so the gain is small. " : ""}${s.group === "example" ? "This trial is made up. It measures what the public finals rules ask for, and it is not any team’s plan. " : s.status === "planned" ? "This trial is planned, so both scores assume every sample is collected. " : ""}The score rates systems alone and in pairs. Groups of three are counted, and not scored yet. Cost and burden are not included.</p>`;
  $("#aopen").href = `explore.html#design=${encodeURIComponent([ask.id, ask.share, ...ask.adds].join(","))}`;
}
$("#astudy").addEventListener("change", e => { ask.id = e.target.value; drawAsk(); });
$("#aadd").addEventListener("click", e => { const k = e.target.dataset.k; if (k) { ask.adds = ask.adds.includes(k) ? ask.adds.filter(x => x !== k) : [...ask.adds, k]; drawAsk(); } });
$("#ashare").addEventListener("click", e => { if (e.target.dataset.v) { ask.share = +e.target.dataset.v; drawAsk(); } });
drawAsk();

// ---------- our own trials, by the same rules
const often = [...ranked].sort((x, y) => y.depth_repeats[3] - x.depth_repeats[3])[0], topDepth = board("depth", 2), deepest = topDepth[0], ownBest = board("depth", 999).find(s => s.group === "ani"), place = (b, s) => board(b, 999).indexOf(s) + 1;
const depthLine = ownBest && deepest.id === ownBest.id
  ? `our own trial ${ownBest.name} shares the top tier on one-visit depth with ${topDepth[1].short} (within overlapping uncertainty)`
  : `${deepest.short} reads the widest share of the body once among ranked examples; our own trial ${ownBest?.name} is number ${ownBest ? place("depth", ownBest) : ""} on depth once`;
$("#ownup").textContent = ownBest ? `Our trials follow the same rules. ${depthLine}, with ${people(ownBest.n)}${ownBest.design?.arms.every(a => a.gives.length) ? " and no untreated group" : ""}, placing number ${place("observe", ownBest)} on Observe and ${place("intervene", ownBest)} on Intervene. ${often.short} leads repeated reading at three or more visits. We want the next generation of trials to go much further, and we want yours to beat ours.` : "Our trials follow the same rules as every other study here.";
