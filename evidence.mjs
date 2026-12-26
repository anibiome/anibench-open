// Enhance the pre-rendered publication tables. All primary text also works offline.
export const data = await fetch("data.json").then(r => r.json());
const section = document.querySelector("#empirical");
const fmt = v => v.toFixed(5);
const labels = { mean: "fold_mean", ridge: "RidgeCV", extra_trees: "ExtraTrees", best_single: "Best Single Clock", flat_ridgecv: "Flat RidgeCV", who: "WHO IC proxy", no_axes: "No-Axes" };
const metric = m => m.mse == null ? m.brier : m.mse;
function detail(x) {
  const external = !!x.r2, intervals = external ? x.paired_delta_r2 : x.paired_bootstrap_ci;
  const label = external ? "R²" : x.metrics.candidate.mse == null ? "Brier" : "MSE";
  const rows = Object.entries(intervals).map(([name, ci]) => {
    const v = external ? x.r2[name] : metric(x.metrics[name]);
    return `<tr><th scope="row">${labels[name] ?? name}</th><td>${fmt(v)}</td><td>${fmt(ci.point_estimate)}</td>
      <td>[${fmt(ci.lower_95)}, ${fmt(ci.upper_95)}]</td><td>${ci.lower_95 > 0 ? "Positive" : "Unresolved"}</td></tr>`;
  }).join("");
  const note = external ? "Positive ΔR² favors the factory. Required comparators are WHO IC proxy, Best Single Clock and Flat RidgeCV."
    : "Positive loss reductions favor the candidate. The paired gate weights people equally, while the headline losses pool rows.";
  return `<p>${note}</p><table><thead><tr><th>Comparator</th><th>${label}</th><th>Δ${label}</th><th>Paired 95% CI</th><th>Lower bound</th></tr></thead><tbody>${rows}</tbody></table>`;
}
function enhance(v) {
  const trackCases = Object.values(v.tracks).flatMap(t => [t.cases[t.primary], ...Object.entries(t.cases).filter(([k]) => k !== t.primary).map(([, c]) => c)]);
  const transfers = Object.values(v.external_replication.cohorts).flatMap(t => Object.values(t.masks));
  const groups = [trackCases, transfers], tables = [...section.querySelectorAll(".scroll > table")], records = [];
  const controls = document.createElement("div");
  controls.className = "gate-controls";
  controls.innerHTML = '<label>Show <select aria-label="Filter results"><option value="">All gates</option><option>PASS</option><option>FAIL</option></select></label><button type="button">Expand intervals</button><span aria-live="polite"></span>';
  tables[0].parentElement.before(controls);
  tables.forEach((table, i) => {
    [...table.tBodies[0].rows].forEach((row, j) => {
      const x = groups[i][j], button = document.createElement("button");
      button.type = "button"; button.className = "gate-task"; button.textContent = row.cells[0].textContent;
      row.cells[0].replaceChildren(button);
      const extra = document.createElement("tr");
      extra.className = "intervals"; extra.id = "intervals-" + i + "-" + j;
      extra.innerHTML = `<td colspan="${row.cells.length}">${detail(x)}</td>`;
      row.after(extra);
      button.setAttribute("aria-controls", extra.id);
      const set = open => { button.setAttribute("aria-expanded", String(open)); extra.hidden = !open || row.hidden; };
      set(false);
      button.onclick = () => set(extra.hidden);
      records.push({ row, x, set });
    });
  });
  let open = false;
  const filter = controls.querySelector("select"), toggle = controls.querySelector("button");
  function render() {
    let showing = 0;
    for (const { row, x, set } of records) {
      row.hidden = !!filter.value && x.status !== filter.value;
      if (!row.hidden) showing++;
      set(open);
    }
    controls.querySelector("span").textContent = showing + " of " + records.length + " cases";
    toggle.textContent = open ? "Collapse intervals" : "Expand intervals";
  }
  filter.onchange = render;
  toggle.onclick = () => { open = !open; render(); };
  render();
}
if (section) enhance(data.validation.empirical_v4);
