// Numbers behind the home page and the paper: readings per person, pairs of systems, and what one more assay adds.
import { score, visitDays } from "./engine.mjs";

// How many values the study reads from an average participant. The genome is left out: it is read once and would hide the rest.
export const readings = s => s.layers.filter(l => l.system !== "genome").reduce((t, l) => t + l.features * visitDays(l).length * Math.min(1, (l.n ?? s.n) / s.n), 0);
export const median = v => { const s = [...v].sort((a, b) => a - b), k = s.length >> 1; return s.length % 2 ? s[k] : (s[k - 1] + s[k]) / 2; };

// Systems read in the same people, two at a time and three at a time.
export function links(s) {
  const by = new Map();
  for (const l of s.layers) if (l.linked !== false && (l.n ?? s.n) > 2) {
    for (const arm of l.arms ?? s.design?.arms?.map((_,i)=>i+1) ?? [0]) {
      const k = JSON.stringify([l.cohort_id ?? l.cohort ?? "",arm]);
      if (!by.has(k)) by.set(k,new Set());
      by.get(k).add(l.system);
    }
  }
  const sets = [...by.values()], all = [...new Set(sets.flatMap(x => [...x]))].sort(), shared = (...k) => sets.some(x => k.every(y => x.has(y)));
  let pairs = 0, triples = 0;
  all.forEach((a, i) => all.slice(i + 1).forEach((b, j) => { if (!shared(a, b)) return; pairs++; for (const c of all.slice(i + j + 2)) if (shared(a, b, c)) triples++; }));
  return { systems: all.length, pairs, triples };
}

// Assays people ask about. `days` picks visits from the study's own schedule: "ends" is first, middle and last.
export const ADDS = {
  fmri: { name: "functional MRI", system: "brain", assay: "Functional MRI, links between 100 brain regions", features: 4950, days: "ends" },
  proteins: { name: "a wide protein panel", system: "proteome", assay: "Wide protein panel", features: 5400, days: "all" },
  methylation: { name: "whole-genome methylation", system: "epigenome", assay: "Whole-genome methylation", features: 28000000, days: "all" },
  glycans: { name: "glycans", system: "glycome", assay: "Glycan panel", features: 24, days: "all" },
  immune: { name: "immune-cell profiling", system: "immune", assay: "Immune-cell profiling", features: 100, days: "all" },
  phone: { name: "a daily phone scan", system: "appearance", assay: "Daily phone scan of face, eye, tongue and voice", features: 300, days: "daily" },
  wearable: { name: "a wearable", system: "daily", assay: "Wearable", features: 20, days: "daily" },
  cognition: { name: "cognitive tests", system: "cognition", assay: "Computerised cognitive tests", features: 8, days: "all" },
};
// The visit schedule most assays in the study share.
function usualVisits(study) {
  const plans = study.layers.filter(l => visitDays(l).length <= 24).map(l => JSON.stringify(visitDays(l))), count = p => plans.filter(x => x === p).length;
  return JSON.parse(plans.reduce((a, b) => count(b) > count(a) || (count(b) === count(a) && JSON.parse(b).length > JSON.parse(a).length) ? b : a, plans[0] ?? "[0]"));
}
export function add(study, key, share = 1) {
  const a = ADDS[key], plan = usualVisits(study), last = Math.max(7, plan.at(-1)), near = plan.reduce((x, d) => Math.abs(d - last / 2) < Math.abs(x - last / 2) ? d : x, plan[0]);
  const days = a.days === "daily" ? { every: 1, for: last, from: 0 } : a.days === "all" ? plan : [...new Set([plan.filter(d => d <= 0).at(-1) ?? plan[0], near, plan.at(-1)])].sort((x, y) => x - y);
  return { ...structuredClone(study), layers: [...structuredClone(study.layers), { system: a.system, assay: a.assay, features: a.features, n: Math.max(1, Math.round(study.n * share)), days, evidence: "estimate" }] };
}
export function compare(study, keys, share, ref, con) {
  const after = keys.reduce((s, k) => add(s, k, share), study), look = s => ({ ...score(s, ref, con), ...links(s), readings: readings(s) });
  return { study: after, before: look(study), after: look(after) };
}
// Studies that nobody beats on both people and depth.
export const frontier = list => list.filter(s => !list.some(t => t !== s && t.n >= s.n && t.person_depth >= s.person_depth && (t.n > s.n || t.person_depth > s.person_depth)));
