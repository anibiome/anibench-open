// Study planning in JavaScript. Mirrors src/anibench/plan.py; tests/test_parity.py compares them.
import { canonicalize } from "./canonical.mjs";
import { score, visitDays, wholeDays } from "./engine.mjs";
import { calendar } from "./geometry.mjs";
import { INERT } from "./studies.mjs";

export function mainSchedule(study) {
  const clinic = (study.layers ?? []).map(visitDays).filter(d => d.length <= 24);
  return clinic.reduce((a, b) => b.length > a.length ? b : a, clinic[0] ?? [0]);
}
export function options(study, ref) {
  const n = study.n, days = mainSchedule(study), out = [], layers = study.layers ?? [], have = new Set(layers.map(x => x.system));
  const changed = extra => { const s = { ...structuredClone(study), ...extra }; if ("design" in extra) for (const x of s.layers ?? []) delete x.arms; return s; }, last = days[days.length - 1];
  for (const s of ref.systems) if (!have.has(s.id)) {
    if (["daily", "appearance"].includes(s.id) && last >= 100001) continue;
    const when = !s.changes ? [0] : ["daily", "appearance"].includes(s.id) ? { every: 1, for: Math.max(7, last) } : days;
    out.push([`Add ${s.standard.assay}`, changed({ layers: [...layers, { system: s.id, assay: s.standard.assay, features: s.standard.features, n, days: when }] })]);
  }
  const twice = changed({ n: 2 * n });
  for (const x of twice.layers ?? []) x.n = 2 * (x.n ?? n);
  for (const e of twice.episodes ?? []) e.n *= 2;
  for (const a of twice.design?.arms ?? []) a.n *= 2;
  if (Number.isSafeInteger(2 * n)) out.push(["Double the number of people", twice]);
  if (days.length === 1) {
    const follow = changed({});
    for (const x of follow.layers ?? []) if (x.system !== "genome" && visitDays(x).length === 1)
      x.days = [...new Set([...visitDays(x), days[0] + 28])].sort((a, b) => a - b);
    out.push(["Repeat dynamic panels together after 28 days", follow]);
  }
  if (days.length < 13) {
    const monthly = changed({}), moving = new Set(ref.systems.filter(s => s.changes).map(s => s.id));
    for (const x of monthly.layers ?? []) if (moving.has(x.system) && visitDays(x).length < 13 && !calendar(x).reversals) x.days = [...new Set([...visitDays(x), ...Array.from({ length: 13 }, (_, i) => 30 * i)])].sort((a, b) => a - b);
    out.push(["Add monthly visits for a year", monthly]);
  }
  const arms = study.design?.arms ?? [];
  if (!arms.length && n >= 2) out.push(["Randomise half to one intervention", changed({ design: { randomised: true, arms: [{ n: Math.ceil(n / 2), gives: ["A"] }, { n: Math.floor(n / 2), gives: [] }] } })]);
  if (n >= 4) {
    const size = (i, k) => Math.floor(n / k) + Number(i < n % k);
    const cells = [[], ["A"], ["B"], ["A", "B"]];
    out.push(["Test two interventions in a factorial", changed({ design: { randomised: true, arms: cells.map((g,i) => ({ n: size(i, 4), gives: g })) } })]);
    if (n >= 5 && !arms.some(a => a.adaptive)) out.push(["Factorial plus a personalised group", changed({ design: { randomised: true, arms: [...cells.map((g,i) => ({ n: size(i, 5), gives: g })), { n: size(4, 5), gives: ["A", "B"], adaptive: true }] } })]);
  }
  return out;
}
export function resources(study, units) {
  let usd = 0, minutes = 0;
  const seen = new Map();
  for (const x of canonicalize(study).layers) {
    const days = wholeDays(visitDays(x)), n = x.n ?? study.n;
    const key = JSON.stringify([x.system, x.assay ?? "", x.cohort ?? "", [...(x.arms ?? [])].sort((a,b) => a-b), n, x.period_id, x.analytes ?? []]);
    const prior = seen.get(key) ?? new Set(), before = prior.size;
    for (const d of days) prior.add(d);
    seen.set(key, prior);
    const unit = units[x.system], count = n * (prior.size - before);
    usd += count * unit.usd; minutes += count * unit.minutes;
  }
  return [usd, minutes];
}
export function improve(study, ref, constants, level = null) {
  const now = score(study, ref, constants, level);
  const [baseCost, baseMinutes] = resources(study, constants.assay_units);
  return options(study, ref).map(([change, s]) => {
    const x = score(s, ref, constants, level), gain = x.whole - now.whole;
    const [usd, minutes] = resources(s, constants.assay_units);
    const cost = usd - baseCost, hours = (minutes - baseMinutes) / 60;
    const cash = cost > 0 ? gain * 1000 / cost : null, time = hours > 0 ? gain / hours : null;
    const efficiency = gain > 0 && cash && time ? Math.sqrt(cash * time) : 0;
    return { change, study: s, whole: x.whole, gain, observe: x.observe, intervene: x.intervene,
      wxd: x.wxd, coherence: x.coherence, cost_usd: cost, participant_hours: hours,
      voi_per_1k: cash, voi_per_hour: time, efficiency };
  }).sort((a, b) => b.efficiency - a.efficiency || b.gain - a.gain || (a.change < b.change ? -1 : 1));
}
const UNIT = { day: 1, week: 7, month: 30.4, year: 365 }, round1 = x => Math.round(x * 10) / 10;
// The best change, then the next best, and so on. If together is larger than alone, the changes compound.
export function road(study, ref, constants, steps = 5, level = null) {
  const whole = s => score(s, ref, constants, level).whole, path = [];
  let now = study;
  for (let i = 0; i < steps; i++) {
    const best = improve(now, ref, constants, level).find(o => o.gain > 5e-5 && !path.some(p => p.change === o.change));
    if (!best || best.gain <= 5e-5) break;
    now = best.study; path.push({ change: best.change, gain: best.gain, score: best.whole });
  }
  const single = Object.fromEntries(improve(study, ref, constants, level).map(o => [o.change, o.gain]));
  return { path, study: now, alone: path.reduce((s, p) => s + (single[p.change] ?? 0), 0), together: whole(now) - whole(study) };
}
// Whole people per group, in proportion. One more person never takes anyone out of a group.
export function shareOut(total, sizes) {
  const everyone = sizes.reduce((s, x) => s + x, 0);
  if (!everyone) return sizes.map(() => 0);
  const out = sizes.map(x => Math.max(0, Math.floor(total * x / everyone) - sizes.length));
  for (let left = total - out.reduce((s, x) => s + x, 0); left > 0; left--) {
    let i = 0;                                       // the next person goes to the group furthest below its share
    sizes.forEach((x, j) => { if (x / (2 * out[j] + 1) > sizes[i] / (2 * out[i] + 1)) i = j; });
    out[i]++;
  }
  return out;
}
// The same study with n different people, each measured the same way.
export function resize(study, n, compare = null) {
  const s = structuredClone(study), k = n / study.n, whole = x => Math.floor(x * k + .5);
  for (const x of s.layers ?? []) x.n = Math.min(n, whole(x.n ?? study.n));
  for (const e of s.episodes ?? []) e.n = whole(e.n);
  const arms = s.design?.arms ?? [], was = arms.map(a => a.n), sum = was.reduce((t, x) => t + x, 0);
  const now = s.design?.crossover ? was.map(whole) : shareOut(whole(sum), was);
  arms.forEach((a, i) => { a.n = now[i]; });
  if (!compare) for (const layer of s.layers ?? []) if (layer.arms)
    layer.n = Math.min(layer.n, layer.arms.reduce((t, i) => t + arms[i-1].n, 0));
  s.n = n;
  if (compare) {                                     // keep every treatment group, and add people who change nothing
    for (const x of s.layers ?? []) delete x.arms;
    let treated = structuredClone(study.design?.arms ?? []).filter(a => a.gives.length || a.adaptive);
    if (!treated.length) treated = [{ n: 1, gives: ["A"] }];
    const sizes = compare === "half" ? shareOut(n, [...treated.map(a => a.n), treated.reduce((t, a) => t + a.n, 0)]) : Array(treated.length + 1).fill(n);
    s.design = { randomised: true, arms: [...treated, { gives: [] }].map((a, i) => ({ ...a, n: sizes[i] })), ...(compare === "switch" ? { crossover: true } : {}) };
    if (compare === "switch") {                      // every treatment gets its own period, as long as the study was
      const periods = s.design.arms.length, span = Math.max(0, ...(s.layers ?? []).map(x => visitDays(x).at(-1)));
      for (const x of s.layers ?? []) {
        const d = x.days ?? [0], more = Array.isArray(d) ? d.filter(v => v > 0) : [];
        x.days = Array.isArray(d) ? [...new Set([...d, ...Array.from({ length: periods }, (_, j) => more.map(v => span * j + v)).flat()])].sort((a, b) => a - b) : { ...d, for: d.for * periods };
      }
    }
  }
  return s;
}
function groupSizes(record, labels, n) {
  const flow = record.resultsSection?.participantFlowModule ?? {}, titles = Object.fromEntries((flow.groups ?? []).map(g => [g.id, (g.title ?? "").trim().toLowerCase()]));
  let started = {};
  for (const m of flow.periods?.[0]?.milestones ?? []) if (m.type === "STARTED")
    started = Object.fromEntries((m.achievements ?? []).filter(a => /^\d+$/.test(a.numSubjects ?? "")).map(a => [titles[a.groupId] ?? "", +a.numSubjects]));
  const found = labels.map(x => started[x.trim().toLowerCase()] ?? null);
  if (n && found.length && !found.includes(null) && new Set(labels).size === labels.length && found.reduce((s, x) => s + x, 0) <= n) return [found, true];
  return [labels.map((_, i) => n ? Math.floor(n / labels.length) + (i < n % labels.length ? 1 : 0) : null), false];
}
export function draft(record, ref) {
  const p = record.protocolSection, design = p.designModule ?? {}, n = design.enrollmentInfo?.count || null;
  const outcomes = ["primaryOutcomes", "secondaryOutcomes", "otherOutcomes"].flatMap(k => p.outcomesModule?.[k] ?? []);
  const when = found => {
    const days = new Set([0]);
    for (const o of found) {
      const t = (o.timeFrame ?? "").toLowerCase();
      for (const [, a, u] of t.matchAll(/(\d+(?:\.\d+)?)[ -]*(day|week|month|year)/g)) days.add(round1(a * UNIT[u]));
      for (const [, u, a] of t.matchAll(/(day|week|month|year)s? (\d+(?:\.\d+)?)/g)) days.add(round1(a * UNIT[u]));
    }
    return [...days].sort((a, b) => a - b);
  };
  const layers = [];
  for (const s of ref.systems) {                     // a system gets the visits of its own outcomes, not everyone's
    const found = outcomes.filter(o => new RegExp(s.registry.terms).test(`${o.measure ?? ""} ${o.description ?? ""}`.toLowerCase()));
    if (found.length) layers.push({ system: s.id, assay: "Named in the registry outcomes", features: s.registry.features, n, days: s.changes ? when(found) : [0], evidence: "estimate" });
  }
  const groups = p.armsInterventionsModule?.armGroups ?? [], id = p.identificationModule.nctId;
  const [sizes, reported] = groupSizes(record, groups.map(g => g.label ?? ""), n);
  const arms = groups.map((g, i) => {
    const names = (g.interventionNames ?? []).map(x => (x.includes(": ") ? x.slice(x.indexOf(": ") + 2) : x).trim().toLowerCase());
    const inert = ["PLACEBO_COMPARATOR", "SHAM_COMPARATOR", "NO_INTERVENTION"].includes(g.type);
    return { n: sizes[i], gives: inert ? [] : [...new Set(names.filter(x => !INERT.test(x)))].sort() };
  });
  const card = { id: id.toLowerCase(), name: p.identificationModule.briefTitle, short: id, status: "draft", group: "draft", organism: "human", n,
    url: `https://clinicaltrials.gov/study/${id}`, summary: "Drafted from the registry. Check every line before using the score.", layers };
  if (design.studyType === "INTERVENTIONAL" && arms.length) card.design = { randomised: design.designInfo?.allocation === "RANDOMIZED", arms, ...(design.designInfo?.interventionModel === "CROSSOVER" ? { crossover: true } : {}) };
  if (card.design && n && arms.length > 1 && !reported) card.notes = "The registry does not give group sizes. Equal groups are assumed. Correct them if the split was different.";
  return card;
}

export function synchronize(study,ref) {
  const moving = new Set(ref.systems.filter(x=>x.changes).map(x=>x.id)), result=structuredClone(study), groups=new Map();
  for (const x of result.layers) {
    const cal=calendar(x);
    if (!moving.has(x.system) || cal.reversals || !cal.quality) continue;
    const d=visitDays(x), key=JSON.stringify([x.cohort ?? "",d.length]);
    if (d.length > 24) continue;
    if (!groups.has(key)) groups.set(key,[]);
    groups.get(key).push({x,d});
  }
  let changed=false;
  for (const rows of groups.values()) {
    if (new Set(rows.map(({x})=>x.system)).size < 2) continue;
    const count = d => rows.filter(r=>JSON.stringify(r.d)===JSON.stringify(d)).length;
    const compare=(a,b)=>{ for(let i=0;i<a.length;i++) if(a[i]!==b[i]) return a[i]-b[i]; return 0; };
    const anchor=rows.map(r=>r.d).sort((a,b)=>count(b)-count(a)||compare(a,b))[0];
    for (const {x,d} of rows) if(compare(d,anchor) && wholeDays(d).length===wholeDays(anchor).length) { x.days=anchor; changed=true; }
  }
  return changed ? result : null;
}

export function plan(study,ref,constants,{budget_usd=null,max_hours=null,steps=1,level=null,units=constants.assay_units,arm_prices={}}={}) {
  const valid=n=>Number.isFinite(n) && n>=0;
  if (![1,2].includes(steps)) throw Error("steps must be 1 or 2");
  if ([budget_usd,max_hours].some(n=>n!==null&&!valid(n))) throw Error("Caps must be finite and nonnegative");
  const start=canonicalize(study), initial=score(start,ref,constants,level), missing=new Set(), rows=new Map();
  const ok=p=>valid(p?.usd)&&valid(p?.minutes), priced=s=>s.layers.every(x=>ok(units[x.system]));
  let base,baseTime;
  function walk(card,path,extra,minutes) {
    const choices=options(card,ref), aligned=synchronize(card,ref);
    if(aligned) choices.push(["Synchronize existing panels",aligned]);
    for(const [name,candidate] of choices) {
      if (path.includes(name)) continue;
      let add=extra, burden=minutes;
      if(JSON.stringify(candidate.design)!==JSON.stringify(card.design) && candidate.n===card.n) {
        if(card.design) continue;
        const p=arm_prices[name];
        if(!ok(p)) { missing.add(name); continue; }
        add+=p.usd; burden+=p.minutes;
      }
      if(!priced(candidate)) { missing.add(name); continue; }
      const [usd,active]=resources(candidate,units), cost=usd-base+add, hours=(active-baseTime+burden)/60;
      if(!valid(cost)||!valid(hours)||(budget_usd!==null&&cost>budget_usd)||(max_hours!==null&&hours>max_hours)) continue;
      const actions=[...path,name], result=score(candidate,ref,constants,level), gain=result.whole-initial.whole;
      const key=JSON.stringify([cost,hours,gain]);
      if(gain>0&&!rows.has(key)) rows.set(key,{actions,gain,whole:result.whole,cost_usd:cost,participant_hours:hours,
        bridge:result.bridge,supported_pairs:result.supported_pairs,voi_per_1k:cost?gain*1000/cost:null,voi_per_hour:hours?gain/hours:null});
      if(actions.length<steps) walk(candidate,actions,add,burden);
    }
  }
  if(priced(start)) { [base,baseTime]=resources(start,units); walk(start,[],0,0); }
  else missing.add("Existing panels");
  const plans=[];
  for(const row of [...rows.values()].sort((a,b)=>b.gain-a.gain||a.cost_usd-b.cost_usd||a.participant_hours-b.participant_hours))
    if(!plans.some(r=>r.cost_usd<=row.cost_usd&&r.participant_hours<=row.participant_hours)) plans.push(row);
  return {plans,unpriced:[...missing].sort(),reason:plans.length?null:"No priced positive-gain plan meets both caps."};
}
