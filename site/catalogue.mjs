import { esc, num, pc } from "./charts.mjs";
import { standard } from "./studies.mjs";

const normalize = v => String(v).normalize("NFKD").toLowerCase().replace(/\p{M}/gu, "").replace(/[^\p{L}\p{N}]+/gu, " ").trim();
const byName = (a, b) => a.name.localeCompare(b.name, "en") || a.id.localeCompare(b.id);
const orders = {
  name: byName, people: (a, b) => b.n - a.n, wxd: (a, b) => b.wxd - a.wxd,
  coordinated: (a,b) => b.coordinated_wxd - a.coordinated_wxd,
  observe: (a,b) => b.levels[0].observe - a.levels[0].observe,
  intervene: (a,b) => (b.levels[0].intervene ?? -1) - (a.levels[0].intervene ?? -1)
};

export function selectCards(cards, { query = "", status = "", system = "", sort = "name" } = {}) {
  const words = normalize(query).split(/\s+/);
  return cards.filter(s => {
    if (status === "ranked" ? !standard(s) : status && s.status !== status) return false;
    if (system && !s.layers.some(l => l.system === system)) return false;
    const text = normalize([s.id, s.name, s.short, s.summary, ...s.layers.flatMap(l => [l.system, l.assay])].join(" "));
    return words.every(w => text.includes(w));
  }).sort((a, b) => orders[sort](a, b) || byName(a, b));
}

export function cardRows(cards) {
  return cards.map(s => {
    const x = s.levels[0], link = "explore.html?study=" + encodeURIComponent(s.id) + "#plan";
    const kind = s.group === "challenge" ? "Hypothetical stress test" : s.status;
    const source = s.url?.startsWith("https://") ? '<a href="' + esc(s.url) + '">Source</a>' : "";
    return `<li data-card="${esc(s.id)}">
      <div><a href="${link}">${esc(s.name)}</a> <small>${esc(kind)}${standard(s) ? " · ranked" : ""}</small>
      <p>${esc(s.summary)}</p></div>
      <div>n = ${num(s.n)} · ${s.layers.length} assays · W × D ${s.wxd.toFixed(2)} · Coordinated ${s.coordinated_wxd.toFixed(2)}
      <br>Observe ${pc(x.observe, 2)}% · Intervene ${x.intervene == null ? "n/a" : pc(x.intervene, 2) + "%"}
      <div class="links"><a href="${link}" aria-label="Inspect ${esc(s.short)}">Inspect design</a>${source}</div></div>
    </li>`;
  }).join("");
}

export function mountCatalogue(root, data) {
  const { studies, reference } = data;
  root.innerHTML = `<h2>Browse the study cards</h2>
    <p>Includes plans and hypothetical stress tests. Choose Ranked to see eligible studies only.</p>
    <form role="search" class="pair">
      <label>Study or assay<input type="search" name="query" maxlength="120" placeholder="Name, system or assay"></label>
      <label>Study status<select name="status"><option value="">All cards</option><option value="ranked">Ranked</option>
      <option value="completed">Completed</option><option value="ongoing">Ongoing</option>
      <option value="planned">Planned</option><option value="hypothetical">Hypothetical</option></select></label>
      <label>System<select name="system"><option value="">All systems</option>${reference.systems.map(s => `<option value="${s.id}">${esc(s.name)}</option>`).join("")}</select></label>
      <label>Sort by<select name="sort"><option value="name">Name A–Z</option><option value="people">Largest n</option>
      <option value="observe">Highest Observe</option><option value="intervene">Highest Intervene</option>
      <option value="wxd">Highest W × D</option><option value="coordinated">Highest coordinated W × D</option></select></label>
      <button type="reset">Clear filters</button>
    </form><p role="status"></p><ul></ul>`;
  const form = root.querySelector("form");
  function draw() {
    const rows = selectCards(studies, Object.fromEntries(new FormData(form)));
    root.querySelector('[role="status"]').textContent = rows.length + " of " + studies.length + " cards" + (rows.length ? "" : " · Try a broader search.");
    root.querySelector("ul").innerHTML = cardRows(rows);
  }
  form.onsubmit = e => e.preventDefault();
  form.oninput = draw;
  form.onreset = () => queueMicrotask(draw);
  draw();
}

if (typeof document !== "undefined" && document.querySelector("#catalogue")) {
  const data = await fetch("data.json").then(r => r.json());
  mountCatalogue(document.querySelector("#catalogue"), data);
}
