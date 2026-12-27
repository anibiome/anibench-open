import { resources } from "./plan.mjs";
import { esc, num } from "./charts.mjs";

const rate = v => v == null ? "—" : (100 * v).toPrecision(3);
const dollars = x => "$" + x.toLocaleString("en-US", { maximumFractionDigits: 2 });
const fixed = x => x.toFixed(2);
export function indicators(x, card, con) {
  const [cost, minutes] = resources(card, con.assay_units);
  const values = [["Effective W", fixed(x.width)], ["Depth D", fixed(x.depth)], ["W × D", fixed(x.wxd)], ["Fiedler λ₂", x.lambda2.toFixed(3)],
    ["Bridge", x.bridge.toFixed(3)], ["Coherence", x.coherence.toFixed(3)], ["Coordinated W × D", fixed(x.coordinated_wxd)],
    ["Assay cost", dollars(cost)], ["Participant-hours", num(+(minutes / 60).toFixed(1))]];
  const flags = x.calendar_reversals ? `<p class="err">${x.calendar_reversals} calendar reversals discounted. Check the submitted day sequence.</p>` : "";
  return `<dl class="indices">${values.map(([label, v]) => `<div><dt>${label}</dt><dd>${v}</dd></div>`).join("")}</dl>${flags}
    <p class="note">Repeat support in ${x.supported_pairs} of ${Object.keys(x.pair_support).length} changing pairs. ${esc(x.bridge_reason || "All changing systems connected")}.</p>
    <details><summary>Connected components and pair support</summary><p>${esc(x.components.map(a=>a.join(", ")).join(" · "))}</p>
    ${Object.entries(x.pair_support).map(([pair,b])=>`<div>${esc(pair)} · ${b.toFixed(4)}</div>`).join("")}</details>`;
}
export function proposals(items) {
  if (!items.length) return "<p>No positive changes at this resolution.</p>";
  return `<h3>What would add most?</h3><p class="note">Select a change to apply it. Rates are Whole Human percentage points per $1,000 and per participant-hour. Dashes indicate unpriced changes.</p>
    <button type="button" data-plan>What would add most in sequence?</button><div data-path></div>
    <div class="scroll" tabindex="0" role="region" aria-label="Proposed changes"><table class="proposals"><thead><tr><th>Change</th><th>Δ points</th><th>Δ cost</th><th>Δ hr</th><th>Δ / $1k</th><th>Δ / hr</th></tr></thead>
    <tbody>${items.map((x, i) => `<tr><td><button type="button" data-i="${i}">${esc(x.change)}</button></td>
    <td>+${rate(x.gain)}</td><td>${x.cost_usd ? dollars(x.cost_usd) : "—"}</td><td>${x.participant_hours ? num(+x.participant_hours.toFixed(2)) : "—"}</td>
    <td>${rate(x.voi_per_1k)}</td><td>${rate(x.voi_per_hour)}</td></tr>`).join("")}</tbody></table></div>`;
}

export function editUnits(element, ref, con, update) {
  const units = con.assay_units, base = structuredClone(units);
  element.innerHTML = `<summary>Assay costs and active minutes</summary><p class="note">${esc(con.assay_units_note)}</p>
  <table><thead><tr><th>Per participant-day</th><th>USD</th><th>Minutes</th></tr></thead><tbody>
  ${ref.systems.map(s => `<tr><td>${esc(s.name)}</td>${["usd","minutes"].map(key =>
    `<td><input type="number" step="any" min="0" data-unit="${s.id}" data-key="${key}" aria-label="${esc(s.name)} ${key}" value="${units[s.id][key]}"></td>`).join("")}</tr>`).join("")}</tbody></table>
  <button type="button">Restore default units</button>`;
  element.onchange = ({ target: t }) => {
    const { unit, key } = t.dataset;
    if (t.valueAsNumber >= 0 && t.valueAsNumber <= Number.MAX_SAFE_INTEGER && t.validity.valid) units[unit][key] = t.valueAsNumber;
    else { t.value = units[unit][key]; return; }
    update();
  };
  element.querySelector("button").onclick = () => {
    for (const t of element.querySelectorAll("input")) {
      const { unit, key } = t.dataset; t.value = units[unit][key] = base[unit][key];
    }
    update();
  };
}

export function planPath(box, result) {
  const { path, together, alone } = result;
  const points = x => (100 * x).toFixed(3);
  const target = box.querySelector("[data-path]");
  target.innerHTML = path.length ? `<ol class="road">${path.map(p =>
    `<li><span>${points(p.score)}</span>${esc(p.change)}</li>`).join("")}</ol>
    <p>Whole Human after each step, in points. Together these add ${points(together)} points. Applied separately to the original design, the gains sum to ${points(alone)} points.</p>
    <button type="button" data-road>Apply all ${path.length}</button>` : "<p>No change clears 0.005 points.</p>";
  target.querySelector("button")?.focus({ preventScroll: true });
}
