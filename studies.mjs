// What is ranked, and whether a card can be scored. Mirrors src/anibench/studies.py;
// tests/test_parity.py compares them. Also reads a spreadsheet, one assay per line.
export const PUBLICATION = ["peer-reviewed", "preprint", "none"], MIN_PEOPLE = 10;
const STATUS = ["completed", "ongoing", "planned", "hypothetical", "draft"], EVIDENCE = ["paper", "abstract", "web", "team", "estimate"], N_SOURCE = ["team", "estimate"];

export const ahead = s => s.status === "planned" || s.group === "example";     // nothing measured: a plan, or a made-up trial to try things on
import { canonicalize } from "./canonical.mjs";
export const INERT = /\b(placebos?|sham|(usual|standard|routine) care|no (treatment|intervention)|untreated|wait(ing)?[- ]?list|controls?( (group|arm))?$)\b|^controls?\b/i;
export const begun = s => s.status === "completed" || s.status === "ongoing";
export const standard = s => begun(s) && s.oversight === "approved" && ["peer-reviewed", "preprint"].includes(s.publication) && s.n >= MIN_PEOPLE;

export function check(s, ref) {
  if (!s || typeof s !== "object" || Array.isArray(s)) return ["this is not a study card"];
  const out = ["id", "name", "status", "n", "layers"].filter(k => s[k] == null).map(k => `missing '${k}'`);
  if (out.length) return out;
  const systems = new Set(ref.systems.map(x => x.id)), good = x => typeof x === "number" && Number.isFinite(x);
  const object = x => x && typeof x === "object" && !Array.isArray(x);
  const count = x => Number.isSafeInteger(x) && x >= 0;
  const daysOK = d => Array.isArray(d) && d.length && d.length <= 100001 && d.every(x => good(x) && Math.abs(x) <= Number.MAX_SAFE_INTEGER);
  if (!Array.isArray(s.layers) || !s.layers.every(object)) return ["'layers' must be a list of assays"];
  const design = "design" in s ? s.design : {};
  if (!object(design) || ("arms" in design && (!Array.isArray(design.arms) || !design.arms.every(object)))) return ["'design' must describe a list of arms"];
  const arms = design.arms ?? [];
  if ("design" in s && !arms.length) out.push("provide treatment arms or omit design");
  for (const k of ["id", "name", "short", "organism"]) if (k in s && !(typeof s[k] === "string" && s[k].trim())) out.push(`'${k}' must be text`);
  if (["randomised", "crossover"].some(k => k in design && typeof design[k] !== "boolean")) out.push("randomised and crossover must be true or false");
  if (!count(s.n) || !s.n) return [...out, "'n' must be a positive whole number of people"];
  if (!STATUS.includes(s.status)) out.push(`status must be one of ${STATUS.join(", ")}`);
  if (begun(s)) {
    if (!String(s.url ?? "").startsWith("https://")) out.push("a real study needs a source link");
    if (!["approved", "self-run"].includes(s.oversight)) out.push("oversight must be one of approved, self-run");
    else if (s.oversight === "approved" && !s.approval) out.push("an approved study needs 'approval': the committee and, if known, the number");
    if (!PUBLICATION.includes(s.publication)) out.push(`publication must be one of ${PUBLICATION.join(", ")}`);
  }
  s.layers.forEach((x, i) => {
    const at = `layer ${i + 1} (${x.assay ?? "?"})`, n = "n" in x ? x.n : s.n, d = "days" in x ? x.days : [0];
    for (const key of ["assay", "cohort", "kind"]) if (key in x && typeof x[key] !== "string") out.push(at + ": " + key + " must be text");
    if (!systems.has(x.system)) out.push(`${at}: unknown system '${x.system}'`);
    if (!count(x.features) || !x.features) out.push(`${at}: 'features' must be a positive integer`);
    if (!count(n) || n > s.n) out.push(`${at}: 'n' must lie between 0 and the study's ${s.n}`);
    if ("eigenvalues" in x && !(Array.isArray(x.eigenvalues) && x.eigenvalues.length && x.eigenvalues.every(v => good(v) && v >= 0)))
      out.push(`${at}: eigenvalues must be a non-empty list of non-negative numbers`);
    if ("analytes" in x && !(Array.isArray(x.analytes) && x.analytes.length && x.analytes.every(v => typeof v === "string" && v.trim())))
      out.push(`${at}: analytes must be a non-empty list of identifiers`);
    if ("linked" in x && typeof x.linked !== "boolean") out.push(`${at}: linked must be true or false`);
    if (Array.isArray(d) ? !daysOK(d) : !d || typeof d !== "object") out.push(`${at}: 'days' must be a list of numbers`);
    else if (!Array.isArray(d) && !(good(d.every) && d.every > 0 && good(d.for) && d.for >= 0 && (!("from" in d) || good(d.from)) && Math.abs(d.from ?? 0) + d.for <= Number.MAX_SAFE_INTEGER && d.for / d.every < 100001)) out.push(`${at}: a repeating schedule needs positive 'every', nonnegative 'for' and at most 100,001 visits`);
    if (!EVIDENCE.includes("evidence" in x ? x.evidence : "estimate")) out.push(`${at}: evidence must be one of ${EVIDENCE.join(", ")}`);
    if (!N_SOURCE.includes("n_source" in x ? x.n_source : "team")) out.push(`${at}: n_source must be one of ${N_SOURCE.join(", ")}`);
  });
  const episodes = "episodes" in s ? s.episodes : [];
  if (!Array.isArray(episodes) || !episodes.every(e => object(e) && count(e.n) && daysOK(e.days) && Array.isArray(e.systems)
      && e.systems.every(k => systems.has(k)) && (!("linked" in e) || typeof e.linked === "boolean")))
    out.push("episodes need counts, days and a list of known systems");
  if (!arms.every(a => Array.isArray(a.gives) && a.gives.every(g => typeof g === "string" && g.trim() && !g.includes("\x01"))))
    return [...out, "every arm needs 'gives', a list of nonempty names"];
  if (arms.some(a => "adaptive" in a && typeof a.adaptive !== "boolean")) out.push("adaptive must be true or false");
  s.layers.forEach((x, i) => {
    if (x.arms !== undefined && !(Array.isArray(x.arms) && x.arms.length && x.arms.every(a => Number.isInteger(a) && a >= 1 && a <= arms.length) && new Set(x.arms).size === x.arms.length && !s.design.crossover))
      out.push(`layer ${i + 1} (${x.assay ?? "?"}): 'arms' lists the arms that had this assay, counted from 1, each once. Not for a crossover`);
    else if (x.arms && good(x.n ?? s.n) && x.arms.every(a => good(arms[a - 1]?.n)) && (x.n ?? s.n) > x.arms.reduce((t, a) => t + arms[a - 1].n, 0))
      out.push(`layer ${i + 1} (${x.assay ?? "?"}): more people had the assay than there are in its arms`);
  });
  const inert = [...new Set(arms.flatMap(a => a.gives).filter(g => INERT.test(g)))].sort();
  if (inert.length) out.push(`${inert.join(", ")}: leave 'gives' empty for people who got no active treatment`);
  if (!arms.every(a => count(a.n) && a.n <= s.n)) out.push("every arm needs a number of people");
  else if (arms.length && !arms.some(a => a.n)) out.push("at least one arm needs participants");
  else if (arms.length && !s.design.crossover && arms.reduce((t, a) => t + a.n, 0) > s.n) out.push("the arms add up to more people than the study");
  if (!out.length) try { canonicalize(s); } catch (err) { out.push(err.message); }
  return out;
}

// Quoted cells may span lines or contain doubled quotes. Never shift a stray comma into another field.
function records(text) {
  const input = text.replace(/^\uFEFF/, "").replace(/\r\n?/g, "\n").replace(/^\s*?\n|\n\s*$/g, "");
  const sep = input.split("\n", 1)[0].match(/[,;\t]/)?.[0] ?? ",";
  const rows = [];
  let row = [], cell = "", quoted = false, closed = false;
  for (let i = 0; i <= input.length; i++) {
    const c = input[i] ?? "\n";
    if (quoted) {
      if (c !== '"') cell += c;
      else if (input[i + 1] === '"') { cell += c; i++; }
      else { quoted = false; closed = true; }
    } else if (c === sep || c === "\n") {
      row.push(cell.trim()); cell = ""; closed = false;
      if (c === "\n") { if (row.length > 1 || row[0]) rows.push(row); row = []; }
    } else if (c === '"' && !closed && !cell.trim()) quoted = true;
    else if (c === '"' || (closed && c.trim())) throw new Error("Unexpected character beside a CSV quote.");
    else cell += c;
  }
  if (quoted) throw new Error("Unclosed CSV quote.");
  return rows;
}

export function fromCsv(text, ref) {
  const rows = records(text), head = (rows.shift() ?? []).map(x => x.toLowerCase());
  const columns = ["system","features","people","assay","days","arm","arm_n","gives","randomised","cohort","kind","linked","analytes","eigenvalues"];
  const trial = head.some(k => ["arm","arm_n","gives","randomised"].includes(k));
  const required = ["system","features","people", ...(trial ? ["arm","arm_n","gives","randomised"] : [])];
  const missing = required.filter(k => !head.includes(k));
  if (missing.length) throw new Error("Missing CSV columns: " + missing.join(", "));
  if (new Set(head).size !== head.length) throw new Error("Duplicate CSV column.");
  const unknown = head.find(k => !columns.includes(k));
  if (unknown !== undefined) throw new Error("Unknown CSV column: " + unknown);
  if (!rows.length) throw new Error("Include at least one assay below the header.");
  const arms = new Map(), layers = [], shared = new Map();
  let randomised, n = 0;
  for (const [i, cells] of rows.entries()) {
    const fail = msg => { throw new Error("Row " + (i + 2) + ": " + msg); };
    if (cells.length !== head.length) fail("Expected " + head.length + " columns. Quote cells containing commas.");
    const row = Object.fromEntries(head.map((k, j) => [k, cells[j]]));
    const number = k => {
      const v = row[k];
      if (!/^(?:\d+|\d{1,3}([ ,_'])\d{3}(?:\1\d{3})*)$/.test(v)) fail(k + " must be a whole number.");
      const x = Number(v.replace(/[ ,_']/g, ""));
      if (!Number.isSafeInteger(x) || x < 1) fail(k + " must be positive.");
      return x;
    };
    const bool = k => {
      if (!/^(true|false)$/i.test(row[k])) fail(k + " must be true or false.");
      return row[k].toLowerCase() === "true";
    };
    const s = ref.systems.find(x => [x.id, x.name.toLowerCase()].includes(row.system.toLowerCase()));
    if (!s) fail("Unknown system: " + row.system);
    const day = row.days || "0", grid = day.match(/^(daily|weekly)\s+(\d+)$/i);
    const numeric = v => {
      if (!/^[+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?$/i.test(v)) fail("Invalid number: " + v);
      return Number(v);
    };
    const days = grid ? { every: grid[1].toLowerCase() === "daily" ? 1 : 7, for: +grid[2], from: 0 }
      : day.split(/[\s|/,;]+/).map(numeric);
    const layer = { system: s.id, assay: row.assay || s.standard.assay, features: number("features"), days, evidence: "estimate" };
    for (const k of ["cohort","kind"]) if (row[k]) layer[k] = row[k];
    if (row.linked) layer.linked = bool("linked");
    if (row.analytes) layer.analytes = row.analytes.split("|").map(v => v.trim());
    if (row.eigenvalues) layer.eigenvalues = row.eigenvalues.split(/[\s|,;]+/).map(numeric);
    const count = number("people");
    if (!trial) {
      n = Math.max(n, count);
      layers.push({ ...layer, n: count });
      continue;
    }
    if (!row.arm) fail("An arm label is required.");
    const size = number("arm_n"), gives = row.gives ? row.gives.split("|").map(v => v.trim()).sort() : [];
    if (count > size) fail("More people than in the arm.");
    const flag = bool("randomised");
    randomised ??= flag;
    if (flag !== randomised) fail("Inconsistent randomisation.");
    if (!arms.has(row.arm)) {
      arms.set(row.arm, { index: arms.size + 1, n: size, gives });
      n += size;
    }
    const arm = arms.get(row.arm);
    if (size !== arm.n || JSON.stringify(gives) !== JSON.stringify(arm.gives)) fail("Conflicting arm description.");
    // A shared panel is one assay across arms. The card format allocates its n proportionally.
    const key = JSON.stringify(layer);
    if (!shared.has(key)) {
      const entry = { ...layer, n: 0, arms: [] };
      shared.set(key, entry); layers.push(entry);
    }
    const entry = shared.get(key);
    if (entry.arms.includes(arm.index)) fail("Duplicate arm and assay.");
    if (entry.arms.length && entry.n * size !== count * entry.arms.reduce((t,j) => t + [...arms.values()][j-1].n, 0))
      fail("Unequal assay fractions across arms. Use separate assay rows with distinct names in a JSON card.");
    entry.arms.push(arm.index); entry.n += count;
  }
  const card = { id: "my-study", name: "My study", short: "My study", status: "draft", group: "draft", organism: "human", n, url: "", summary: "", layers };
  if (trial) card.design = { randomised, arms: [...arms.values()].map(({ n, gives }) => ({ n, gives })) };
  const errors = check(card, ref);
  if (errors.length) throw new Error(errors[0]);
  return card;
}
