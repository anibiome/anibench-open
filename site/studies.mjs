// What is ranked, and whether a card can be scored. Mirrors src/anibench/studies.py;
// tests/test_parity.py compares them. Also reads a spreadsheet, one assay per line.
export const PUBLICATION = ["peer-reviewed", "preprint", "none"], MIN_PEOPLE = 10;
const STATUS = ["completed", "ongoing", "planned", "hypothetical", "draft"], EVIDENCE = ["paper", "abstract", "web", "team", "estimate"], N_SOURCE = ["team", "estimate"];

export const ahead = s => s.status === "planned" || s.group === "example";     // nothing measured: a plan, or a made-up trial to try things on
export const INERT = /\b(placebos?|sham|(usual|standard|routine) care|no (treatment|intervention)|untreated|wait(ing)?[- ]?list|controls?( (group|arm))?$)\b|^controls?\b/i;
export const begun = s => s.status === "completed" || s.status === "ongoing";
export const standard = s => begun(s) && s.oversight === "approved" && ["peer-reviewed", "preprint"].includes(s.publication) && s.n >= MIN_PEOPLE;

export function check(s, ref) {
  if (!s || typeof s !== "object" || Array.isArray(s)) return ["this is not a study card"];
  const out = ["id", "name", "status", "n", "layers"].filter(k => s[k] == null).map(k => `missing '${k}'`);
  if (out.length) return out;
  const systems = new Set(ref.systems.map(x => x.id)), good = x => typeof x === "number" && Number.isFinite(x);
  if (!Array.isArray(s.layers)) return ["'layers' must be a list"];
  if (!good(s.n) || s.n < 0) return ["'n' must be a number of people"];
  if (!STATUS.includes(s.status)) out.push(`status must be one of ${STATUS.join(", ")}`);
  if (begun(s)) {
    if (!String(s.url ?? "").startsWith("https://")) out.push("a real study needs a source link");
    if (!["approved", "self-run"].includes(s.oversight)) out.push("oversight must be one of approved, self-run");
    else if (s.oversight === "approved" && !s.approval) out.push("an approved study needs 'approval': the committee and, if known, the number");
    if (!PUBLICATION.includes(s.publication)) out.push(`publication must be one of ${PUBLICATION.join(", ")}`);
  }
  s.layers.forEach((x, i) => {
    if (!x || typeof x !== "object" || Array.isArray(x)) { out.push(`layer ${i + 1}: each layer must be an object`); return; }
    const at = `layer ${i + 1} (${x.assay ?? "?"})`, n = x.n ?? s.n, d = "days" in x ? x.days : [0];
    if (!systems.has(x.system)) out.push(`${at}: unknown system '${x.system}'`);
    if (!good(x.features) || x.features <= 0) out.push(`${at}: 'features' must be above 0`);
    if (!good(n) || n < 0 || n > s.n) out.push(`${at}: 'n' must lie between 0 and the study's ${s.n}`);
    if ("eigenvalues" in x && !(Array.isArray(x.eigenvalues) && x.eigenvalues.length && x.eigenvalues.every(v => good(v) && v >= 0)))
      out.push(`${at}: eigenvalues must be a non-empty list of non-negative numbers`);
    if ("analytes" in x && !(Array.isArray(x.analytes) && x.analytes.length && x.analytes.every(v => typeof v === "string" && v.trim())))
      out.push(`${at}: analytes must be a non-empty list of identifiers`);
    if ("linked" in x && typeof x.linked !== "boolean") out.push(`${at}: linked must be true or false`);
    if (Array.isArray(d) ? !(d.length && d.every(good)) : !d || typeof d !== "object") out.push(`${at}: 'days' must be a list of numbers`);
    else if (!Array.isArray(d) && !(good(d.every) && d.every > 0 && good(d.for) && d.for >= 0 && good(d.from ?? 0))) out.push(`${at}: a repeating schedule needs 'every' and 'for'`);
    if (!EVIDENCE.includes(x.evidence ?? "estimate")) out.push(`${at}: evidence must be one of ${EVIDENCE.join(", ")}`);
    if (!N_SOURCE.includes(x.n_source ?? "team")) out.push(`${at}: n_source must be one of ${N_SOURCE.join(", ")}`);
  });
  if (s.design != null && (typeof s.design !== "object" || Array.isArray(s.design))) { out.push("'design' must be an object"); return out; }
  const arms = s.design?.arms ?? [];
  if (Array.isArray(arms)) s.layers.forEach((x, i) => {
    if (!x || typeof x !== "object" || Array.isArray(x)) return;
    if (x.arms !== undefined && !(Array.isArray(x.arms) && x.arms.length && x.arms.every(a => Number.isInteger(a) && a >= 1 && a <= arms.length) && new Set(x.arms).size === x.arms.length && !s.design.crossover))
      out.push(`layer ${i + 1} (${x.assay ?? "?"}): 'arms' lists the arms that had this assay, counted from 1, each once. Not for a crossover`);
    else if (x.arms && good(x.n ?? s.n) && x.arms.every(a => good(arms[a - 1]?.n)) && (x.n ?? s.n) > x.arms.reduce((t, a) => t + arms[a - 1].n, 0) * 1.02)
      out.push(`layer ${i + 1} (${x.assay ?? "?"}): more people had the assay than there are in its arms`);
  });
  const inert = Array.isArray(arms) ? [...new Set(arms.flatMap(a => Array.isArray(a?.gives) ? a.gives : []).filter(g => typeof g === "string" && INERT.test(g)))].sort() : [];
  if (inert.length) out.push(`${inert.join(", ")}: leave 'gives' empty for people who got no active treatment`);
  if (!Array.isArray(arms)) out.push("'arms' must be a list");
  else if (!arms.every(a => a && typeof a === "object" && good(a.n) && a.n >= 0)) out.push("every arm needs a number of people");
  else if (!arms.every(a => Array.isArray(a.gives) && a.gives.every(g => typeof g === "string"))) out.push("every arm needs 'gives', a list of names");
  else if (arms.length && !s.design.crossover && arms.reduce((t, a) => t + a.n, 0) > s.n * 1.02) out.push("the arms add up to more people than the study");
  return out;
}

function parseCsv(text) {
  const src = text.replace(/^\uFEFF/, ""), first = src.split(/\r?\n/, 1)[0] ?? "";
  const mark = [";", "\t", ","].find(c => first.includes(c)) ?? ",", rows = [];
  let row = [""], quoted = false, fieldStart = true;
  const pushRow = () => { if (row.length > 1 || row[0].trim()) rows.push(row.map(x => x.trim())); row = [""]; fieldStart = true; };
  for (let i = 0; i < src.length; i++) {
    const c = src[i];
    if (quoted) {
      if (c === '"') { if (src[i + 1] === '"') { row[row.length - 1] += '"'; i++; } else quoted = false; }
      else row[row.length - 1] += c;
    } else if (c === '"' && fieldStart) { quoted = true; fieldStart = false; }
    else if (c === mark) { row.push(""); fieldStart = true; }
    else if (c === "\n" || c === "\r") { if (c === "\r" && src[i + 1] === "\n") i++; pushRow(); }
    else { row[row.length - 1] += c; fieldStart = false; }
  }
  if (quoted) throw new Error("A quoted field is not closed.");
  pushRow();
  return { rows, mark };
}

function csvNumber(raw, line, field) {
  const text = String(raw ?? "").replace(/[ _,']/g, "");
  const value = Number(text);
  if (!text || !Number.isFinite(value)) throw new Error(`Line ${line}: '${field}' must be a number.`);
  return value;
}

// A spreadsheet saved as CSV: system, assay, features, people, days. Days look like "0 28 56" or "daily 56".
export function fromCsv(text, ref) {
  const { rows } = parseCsv(text), head = (rows[0] ?? []).map(x => x.toLowerCase()), missing = ["system", "features", "people"].filter(k => !head.includes(k));
  if (missing.length) throw new Error(`The first line must name the columns. Missing: ${missing.join(", ")}.`);
  if (rows.length < 2) throw new Error("The table has no assays.");
  const find = v => ref.systems.find(s => s.id === v.toLowerCase() || s.name.toLowerCase() === v.toLowerCase());
  const layers = rows.slice(1).map((cells, i) => {
    const line = i + 2;
    if (cells.length > head.length) throw new Error(`Line ${line}: too many columns. Quote any name that contains the delimiter.`);
    const row = Object.fromEntries(cells.map((v, k) => [head[k], v])), s = find(row.system ?? ""), day = (row.days || "0").toLowerCase(), every = day.match(/^(daily|weekly)\s+(\d+)$/);
    if (!s) throw new Error(`Line ${line}: "${row.system}" is not one of the ${ref.systems.length} systems (${ref.systems.map(x => x.id).join(", ")}).`);
    const days = every ? { every: every[1] === "daily" ? 1 : 7, for: +every[2], from: 0 } : day.split(/[\s|/]+/).filter(Boolean).map(Number);
    if (!every && (!days.length || days.some(v => !Number.isFinite(v)))) throw new Error(`Line ${line}: 'days' must be numbers, or daily/weekly followed by a span in days.`);
    return { system: s.id, assay: row.assay || s.standard.assay, features: csvNumber(row.features, line, "features"), n: csvNumber(row.people, line, "people"), evidence: "estimate", days };
  });
  return { id: "my-study", name: "My study", short: "My study", status: "draft", group: "draft", organism: "human", n: Math.max(0, ...layers.map(l => l.n)), url: "", summary: "", layers };
}
