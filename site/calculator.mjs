import { resources } from "./plan.mjs";
import { esc, num } from "./charts.mjs";

const rate = v => v == null ? "—" : (100 * v).toPrecision(3);
const dollars = x => "$" + num(Math.round(x));
const fixed = x => x.toFixed(2);
export function indicators(x, card, con) {
  const [cost, minutes] = resources(card, con.assay_units);
  const values = [["Effective W", fixed(x.width)], ["Depth D", fixed(x.depth)], ["W × D", fixed(x.wxd)], ["Fiedler λ₂", x.lambda2.toFixed(3)],
    ["Bridge", x.bridge.toFixed(3)], ["Coherence", x.coherence.toFixed(3)], ["Coordinated W × D", fixed(x.coordinated_wxd)],
    ["Assay cost", dollars(cost)], ["Participant-hours", num(+(minutes / 60).toFixed(1))]];
  const flags = x.calendar_reversals ? `<p class="err">${x.calendar_reversals} calendar reversals discounted. Check the submitted day sequence.</p>` : "";
  return `<dl class="indices">${values.map(([label, v]) => `<div><dt>${label}</dt><dd>${v}</dd></div>`).join("")}</dl>${flags}`;
}
export function proposals(items) {
  if (!items.length) return "<p>No positive changes at this resolution.</p>";
  return `<h3>Value of information</h3><p class="note">Select a change to apply it. Rates are Whole Human percentage points per $1,000 and per participant-hour. Dashes indicate unpriced changes.</p>
    <div class="scroll"><table class="proposals"><thead><tr><th>Change</th><th>Δ points</th><th>Δ cost</th><th>Δ hr</th><th>Δ / $1k</th><th>Δ / hr</th></tr></thead>
    <tbody>${items.map((x, i) => `<tr><td><button type="button" data-i="${i}">${esc(x.change)}</button></td>
    <td>+${rate(x.gain)}</td><td>${x.cost_usd ? dollars(x.cost_usd) : "—"}</td><td>${x.participant_hours ? num(+x.participant_hours.toFixed(2)) : "—"}</td>
    <td>${rate(x.voi_per_1k)}</td><td>${rate(x.voi_per_hour)}</td></tr>`).join("")}</tbody></table></div>`;
}

export function editUnits(element, ref, con, update) {
  const units = con.assay_units, base = structuredClone(units);
  element.innerHTML = `<summary>Assay costs and active minutes</summary><p class="note">${esc(con.assay_units_note)}</p>
  <table><thead><tr><th>Per participant-day</th><th>USD</th><th>Minutes</th></tr></thead><tbody>
  ${ref.systems.map(s => `<tr><td>${esc(s.name)}</td>${["usd","minutes"].map(key =>
    `<td><input type="number" step="any" min="0.01" data-unit="${s.id}" data-key="${key}" aria-label="${esc(s.name)} ${key}" value="${units[s.id][key]}"></td>`).join("")}</tr>`).join("")}</tbody></table>
  <button type="button">Restore default units</button>`;
  element.onchange = ({ target: t }) => {
    const { unit, key } = t.dataset;
    if (t.valueAsNumber > 0 && t.validity.valid) units[unit][key] = t.valueAsNumber;
    else t.value = units[unit][key];
    update();
  };
  element.querySelector("button").onclick = () => {
    for (const t of element.querySelectorAll("input")) {
      const { unit, key } = t.dataset; t.value = units[unit][key] = base[unit][key];
    }
    update();
  };
}
