// Normalization shared with the study scorer and billing.
const aliases = new Map(Object.entries({
  "fi 36": "frailty index",
  "fi36": "frailty index",
  "36 item frailty index": "frailty index",
  "frailty index from yearly questionnaires": "frailty index",
  "hgb": "hemoglobin",
  "hb": "hemoglobin",
  "haemoglobin": "hemoglobin",
  "alanine aminotransferase": "alt",
  "alanine transaminase": "alt",
  "aspartate aminotransferase": "ast",
  "c reactive protein": "crp",
  "high sensitivity c reactive protein": "hscrp",
  "hs crp": "hscrp",
  "glycated hemoglobin": "hba1c",
  "hb a1c": "hba1c",
  "a1c": "hba1c",
  "complete blood count": "cbc",
  "full blood count": "cbc",
  "proteomics panel": "protein panel",
  "proteomic panel": "protein panel",
  "nmr metabolomics": "nmr metabolites",
  "interleukin 6": "il6",
  "il 6": "il6"
}));
const instrument = /(?<![\p{L}\p{N}_])(questionnaires?|survey|frailty index|composite score|phq ?\d+|[a-z]+ scale)(?![\p{L}\p{N}_])/u;
export const fold = s => s.normalize("NFKC").toLowerCase().replaceAll("ß","ss").replaceAll("ς","σ").trim().replace(/\s+/gu," ");
export function canonicalName(s) {
  const name = fold(s).replace(/[\s_‐‑‒–—−-]+/gu," ").trim();
  return aliases.get(name) ?? name;
}
const numeric = (a,b) => a-b, key = JSON.stringify;
const cmp = (a,b) => a < b ? -1 : a > b ? 1 : 0;
function layer(row, people) {
  const x = {...row, n:row.n ?? people};
  for (const k of ["assay_id","cohort_id","period_id","output_id"]) if (k in x) {
    if (typeof x[k] !== "string" || !fold(x[k])) throw Error("Invalid " + k);
    x[k] = fold(x[k]);
  }
  x.assay = canonicalName(x.assay_id ?? x.assay ?? "");
  x.cohort = fold(x.cohort_id ?? x.cohort ?? "");
  x.kind = fold(x.kind ?? "");
  if (instrument.test(x.assay) || x.system === "mood") x.kind = "questionnaire";
  if (x.analytes) {
    x.analytes = [...new Set(x.analytes.map(canonicalName))].sort();
    if (x.analytes.includes("")) throw Error("Empty output identifier");
    x.features = x.analytes.length;
  }
  if (x.kind === "questionnaire") x.features = 1;
  if (x.eigenvalues) x.eigenvalues = [...x.eigenvalues].sort((a,b) => b-a);
  if (x.arms) x.arms = [...x.arms].sort(numeric);
  return x;
}
export function visitDays(layer) {
  const d = layer.days ?? [0];
  if (!Array.isArray(d)) {
    const ratio = d.for / d.every, n = Math.trunc(ratio + 2 ** (Math.floor(Math.log2(ratio)) - 52));
    if (n > 100000) throw new RangeError("Schedule exceeds 100,001 visits");
    return [...new Set(Array.from({ length: n + 1 }, (_, i) => (d.from ?? 0) + i * d.every))];
  }
  return [...new Set(d)].sort(numeric);
}
export function canonicalize(study) {
  const seen = new Set(), merged = new Map(), episodes = [], arms = study.design?.arms ?? [];
  for (const e of study.episodes ?? []) {
    const label = fold(e.event_id ?? e.what ?? ""), systems = [...new Set(e.systems)].sort(), fp = key([systems,visitDays(e),e.n]);
    if (seen.has(label || fp)) throw Error("Duplicate episode");
    seen.add(label || fp); episodes.push({...e,systems});
  }
  for (const raw of study.layers ?? []) {
    const x = layer(raw,study.n), id = x.assay || key([x.analytes,x.features,x.n]);
    const base = [x.system,id,x.cohort,x.period_id ?? ""], k = key([...base,x.arms ?? []]), prior = merged.get(k);
    if (!prior) { merged.set(k,{base,x}); continue; }
    const old = prior.x;
    if (["features","kind","n","analytes","eigenvalues","output_id"].some(f => key(x[f]) !== key(old[f])) ||
      (x.linked ?? true) !== (old.linked ?? true)) throw Error("Contradictory assay descriptions");
    if (key(old.days ?? [0]) !== key(x.days ?? [0])) {
      for (const y of [old,x]) if (Array.isArray(y.days) && y.days.some((d,i) => i && d < y.days[i-1])) throw Error("Ambiguous visit order across duplicate rows");
      old.days = [...new Set([...visitDays(old),...visitDays(x)])].sort(numeric);
    }
  }
  const layers = [], groups = new Map();
  const compare = (a,b) => {
    for (let i=0;i<a.base.length;i++) if (a.base[i] !== b.base[i]) return cmp(a.base[i],b.base[i]);
    const x=a.x.arms ?? [], y=b.x.arms ?? [];
    for (let i=0;i<Math.min(x.length,y.length);i++) if (x[i]!==y[i]) return x[i]-y[i];
    return x.length-y.length;
  };
  for (const {base,x} of [...merged.values()].sort(compare)) {
    if (!x.arms) { layers.push(x); continue; }
    const n = x.arms.reduce((s,i)=>s+arms[i-1].n,0);
    if (!n || n !== x.n) { layers.push(x); continue; }
    const group = key([...base,x.days,x.features,x.kind,x.analytes,x.eigenvalues,x.output_id,x.linked ?? true]), prev=groups.get(group);
    if (prev) {
      if (x.arms.some(i=>prev.arms.includes(i))) throw Error("Overlapping assay arm rows");
      prev.n += n; prev.arms = [...prev.arms,...x.arms].sort(numeric);
    } else { groups.set(group,x); layers.push(x); }
  }
  for (const x of groups.values()) if (x.arms.length===arms.length && x.n===study.n) delete x.arms;
  const stable = e=>key(e,Object.keys(e).sort());
  return {...study,layers,...(episodes.length ? {episodes:episodes.sort((a,b)=>cmp(stable(a),stable(b)))} : {})};
}
