const data = await fetch("data.json").then(r => r.json());
import { score } from "./engine.mjs";
import { standard, ahead } from "./studies.mjs";
import { improve, resize } from "./plan.mjs";
import { indicators, editUnits, proposals } from "./calculator.mjs";
import { esc, num, pc } from "./charts.mjs";

const $ = q => document.querySelector(q);
const { reference: ref, constants: con, studies } = data;
const eligible = studies.filter(standard);
const examples = [...eligible, ...studies.filter(ahead)].filter(s => s.n && s.layers.length);
const leaders = [...eligible].sort((a, b) => b.levels[0].intervene - a.levels[0].intervene);
const options = list => list.map(s => `<option value="${esc(s.id)}">${esc(s.short)}${ahead(s) ? " · " + s.status : ""}</option>`).join("");
const system = Object.fromEntries(ref.systems.map(s => [s.id, s.name]));

// Draw actual co-sampling edges for the selected design. Weight controls stroke, never layout.
function network(x, study) {
  const ids = Object.keys(x.effective_dimensions), xy = {};
  const points = ids.map((id, i) => {
    const a = 2 * Math.PI * i / ids.length - Math.PI / 2;
    const u = 240 + Math.cos(a) * 141, v = 193 + Math.sin(a) * 141;
    xy[id] = [u, v];
    const r = 4 + Math.sqrt(x.effective_dimensions[id]) * 2, label = system[id].split(" and ")[0];
    const align = u < 220 ? "end" : u > 260 ? "start" : "middle";
    return `<g><title>${esc(system[id])} · ${x.effective_dimensions[id].toFixed(2)} dimensions</title><circle cx="${u}" cy="${v}" r="${r}"/>
      <text x="${240 + Math.cos(a) * 161}" y="${197 + Math.sin(a) * 163}" text-anchor="${align}">${esc(label)}</text></g>`;
  });
  const lines = Object.entries(x.edges).map(([key, edge]) => {
    const [a, b] = key.split("~"), [u, v] = xy[a], [w, z] = xy[b];
    return `<line x1="${u}" y1="${v}" x2="${w}" y2="${z}" stroke-width="${.4 + 2.4 * edge.weight}" opacity="${.14 + .58 * edge.weight}" class="${edge.bridge ? "joined" : ""}"><title>${esc(system[a])} / ${esc(system[b])} · ${edge.weight.toFixed(3)}</title></line>`;
  });
  $("#field").innerHTML = `<svg viewBox="-35 0 550 385" role="img" aria-label="Sampling graph for ${esc(study.name)}">${lines.join("")}${points.join("")}</svg>`;
  $("#fieldnote").textContent = `${ids.length} systems · ${lines.length} pairs · λ₂ ${x.lambda2.toFixed(3)} · Bridge ${x.bridge.toFixed(3)}`;
}

let card, next;
function draw() {
  const x = score(card, ref, con);
  network(x, card);
  next = improve(card, ref, con).filter(o => o.gain > 0);
  $("#aout").innerHTML = indicators(x, card, con) +
    `<p>Whole Human <b>${pc(x.whole)}%</b> · Observe ${pc(x.observe)}% · Intervene ${x.intervene == null ? "n/a" : pc(x.intervene) + "%"}</p>` + proposals(next);
  $("#an").value = card.n;
  $("#graph-study").textContent = card.short + " · " + num(card.n) + " participants";
}
function reset() {
  card = structuredClone(examples.find(s => s.id === $("#astudy").value));
  $("#schedule").value = "keep"; $("#changes").textContent = "";
  draw();
}
$("#astudy").innerHTML = options(examples);
$("#astudy").value = leaders[0].id;
$("#astudy").onchange = reset;
$("#an").onchange = e => {
  const n = e.target.valueAsNumber;
  if (n > 0 && e.target.validity.valid) card = resize(card, n);
  draw();
};
$("#schedule").onchange = e => {
  const value = e.target.value;
  if (value === "keep") return reset();
  for (const row of card.layers) if (ref.systems.find(s => s.id === row.system).changes) row.days = value.split(",").map(Number);
  delete card.episodes;
  draw();
};
$("#reset").onclick = reset;
$("#aout").onclick = e => {
  const b = e.target.closest("[data-i]");
  if (!b) return;
  const x = next[b.dataset.i];
  card = x.study; $("#changes").textContent += x.change + ". "; draw();
};
editUnits($("#units"), ref, con, draw);
reset();
$("#tops").innerHTML = ["observe", "intervene", "wxd"].map((key, j) => {
  const at = s => j === 2 ? s.wxd : s.levels[0][key];
  const rows = [...eligible].sort((a,b) => at(b) - at(a)).slice(0,5);
  return `<div><h3>${["Observe", "Intervene", "Estimated W × D"][j]}</h3><ol>${rows.map(s =>
    `<li><span>${esc(s.short)}</span><b>${j === 2 ? at(s).toFixed(1) : pc(at(s)) + "%"}</b></li>`).join("")}</ol></div>`;
}).join("");
