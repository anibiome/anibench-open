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
  const arms = s.design?.arms ?? [];
  if (Array.isArray(arms)) s.layers.forEach((x, i) => {
    if (x.arms !== undefined && !(Array.isArray(x.arms) && x.arms.length && x.arms.every(a => Number.isInteger(a) && a >= 1 && a <= arms.length) && new Set(x.arms).size === x.arms.length && !s.design.crossover))
      out.push(`layer ${i + 1} (${x.assay ?? "?"}): 'arms' lists the arms that had this assay, counted from 1, each once. Not for a crossover`);
    else if (x.arms && good(x.n ?? s.n) && x.arms.every(a => good(arms[a - 1]?.n)) && (x.n ?? s.n) > x.arms.reduce((t, a) => t + arms[a - 1].n, 0) * 1.02)
      out.push(`layer ${i + 1} (${x.assay ?? "?"}): more people had the assay than there are in its arms`);
  });
  const inert = Array.isArray(arms) ? [...new Set(arms.flatMap(a => Array.isArray(a?.gives) ? a.gives : []).filter(g => INERT.test(g)))].sort() : [];
  if (inert.length) out.push(`${inert.join(", ")}: leave 'gives' empty for people who got no active treatment`);
  if (!Array.isArray(arms)) out.push("'arms' must be a list");
  else if (!arms.every(a => good(a?.n) && a.n >= 0)) out.push("every arm needs a number of people");
  else if (!arms.every(a => Array.isArray(a.gives) && a.gives.every(g => typeof g === "string"))) out.push("every arm needs 'gives', a list of names");
  else if (arms.length && !s.design.crossover && arms.reduce((t, a) => t + a.n, 0) > s.n * 1.02) out.push("the arms add up to more people than the study");
  return out;
}

// A spreadsheet saved as CSV: system, assay, features, people, days. Days look like "0 28 56" or "daily 56".
export function fromCsv(text, ref) {
  const lines = text.replace(/^\uFEFF/, "").split(/\r?\n/).filter(l => l.trim()), mark = [";", "\t", ","].find(c => lines[0]?.includes(c)) ?? ",";
  const cells = line => { const out = [""]; let quoted = false; for (const c of line) { if (c === '"') quoted = !quoted; else if (c === mark && !quoted) out.push(""); else out[out.length - 1] += c; } return out.map(x => x.trim()); };
  const head = cells(lines[0] ?? "").map(x => x.toLowerCase()), missing = ["system", "features", "people"].filter(k => !head.includes(k));
  if (missing.length) throw new Error(`The first line must name the columns. Missing: ${missing.join(", ")}.`);
  const find = v => ref.systems.find(s => s.id === v.toLowerCase() || s.name.toLowerCase() === v.toLowerCase());
  const layers = lines.slice(1).map((line, i) => {
    const row = Object.fromEntries(cells(line).map((v, k) => [head[k], v])), s = find(row.system ?? ""), day = (row.days || "0").toLowerCase(), every = day.match(/^(daily|weekly)\s+(\d+)$/), number = k => Number((row[k] ?? "").replace(/[ _']/g, ""));
    if (!s) throw new Error(`Line ${i + 2}: "${row.system}" is not one of the ${ref.systems.length} systems (${ref.systems.map(x => x.id).join(", ")}).`);
    return { system: s.id, assay: row.assay || s.standard.assay, features: number("features"), n: number("people"), evidence: "estimate",
      days: every ? { every: every[1] === "daily" ? 1 : 7, for: +every[2], from: 0 } : day.split(/[\s|/]+/).filter(Boolean).map(Number) };
  });
  return { id: "my-study", name: "My study", short: "My study", status: "draft", group: "draft", organism: "human", n: Math.max(0, ...layers.map(l => l.n)), url: "", summary: "", layers };
}
