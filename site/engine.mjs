// The AniBench study engine in JavaScript (v4.0). Same formulas as src/anibench/engine.py;
// tests/test_parity.py checks that both give the same numbers.
import { calendar, capacity, dimensions, elapsed, geometry } from "./geometry.mjs";
export { effectiveDimension, fiedler, weakestBridge } from "./geometry.mjs";
export const OBSERVE = ["within", "between", "change"], INTERVENE = ["response", "together", "personal"];
const CONTRASTS = ["first", "second", "interaction", "policy"], PERSONAL = "*personal plan*";
const DOSE = /\s*@.*$|\s+\d[\d.,]*\s*(mcg|µg|ug|mg|g|kg|iu|ml|units?)\b.*$/i, REPEATS = [1, 3, 6, 10];
const HORIZONS = [1, 28, 180, 365], LINK = 365, SYNC_TAU = 90, DRIFT_SCALE = 2.5;

export const credit = (m, tau) => { const x = m * tau * tau; return x < Infinity ? x / (1 + x) : 1; };
export const spare = m => Math.max(0, m - 2);   // a correlation first pays for the averages and the spreads
export function knownShare(features, full, panel) {
  if (features <= 0) return 0;
  const seen = Math.min(1, features / full), halfEff = Math.max(panel.half, 0.25 * Math.sqrt(full));
  return seen + (1 - seen) * panel.ceiling * features / (features + halfEff);
}
export const reliability = (icc, visits) => visits ? visits * icc / (1 + (visits - 1) * icc) : 0;
export function visitDays(layer) {
  const d = layer.days ?? [0];
  if (!Array.isArray(d)) {
    const ratio = d.for / d.every, n = Math.trunc(ratio + 2 ** (Math.floor(Math.log2(ratio)) - 52));
    if (n > 100000) throw new RangeError("Schedule exceeds 100,001 visits");
    return [...new Set(Array.from({ length: n + 1 }, (_, i) => (d.from ?? 0) + i * d.every))];
  }
  return [...new Set(d)].sort((a, b) => a - b);
}
// Samples taken on one day are one visit.
export const wholeDays = days => [...new Set(days.map(d => (d > 0 ? Math.ceil(d) : Math.floor(d)) + 0))].sort((a, b) => a - b);
function minGap(a, b) {
  let i = 0, j = 0, best = Infinity;
  while (i < a.length && j < b.length) {
    const gap = Math.abs(a[i] - b[j]);
    if (gap < best) best = gap;
    if (a[i] < b[j]) i++; else j++;
  }
  return best;
}
function syncWeight(a, b, fixedAny = false) {
  if (fixedAny) return 1;
  if (!a.length || !b.length) return 0;
  const dt = minGap(a, b);
  return dt > LINK ? 0 : Math.exp(-dt / SYNC_TAU);
}
function pairedDays(a, b, tol) {
  let i = 0, j = 0; const out = [];
  while (i < a.length && j < b.length) {
    if (Math.abs(a[i] - b[j]) <= tol) { out.push(0.5 * (a[i] + b[j])); i++; j++; }
    else if (a[i] < b[j]) i++; else j++;
  }
  return out;
}
// People differ, so one person followed forever is still one person.
const shared = (seen, people, spread) => people ? seen / (1 + spread * spread * seen / people) : 0;
// Share of one system read in an average participant on at least k different days. Static traits count once (k === 1).
function kth(xs, k, people) {
  if (xs[0].fixed) return k === 1 ? Math.max(...xs.map(x => x.q * x.n / people)) : 0;
  const best = new Map();
  for (const x of xs) if (k === 1 || x.quality) for (const d of wholeDays(x.days)) best.set(d, Math.max(best.get(d) ?? 0, x.q * x.n / people));
  return [...best.values()].sort((a, b) => b - a)[k - 1] ?? 0;
}
export function steps(days, low, high) {
  let count = 0, at = 0;
  for (let j = 1; j < days.length; j++) {
    while (at < j && days[j] - days[at] >= high) at++;
    const gap = days[j] - days[at];
    if (low <= gap && gap < high) { count++; at = j; }
  }
  return count;
}
// Visits before treatment, and visits at or after `horizon` days in each period.
export function samples(days, periods, horizon = 1) {
  const before = new Set(), after = new Set();
  for (const x of days) {
    if (x <= 0) before.add(Math.floor(x));
    if (x >= horizon) after.add(Math.ceil(x));
  }
  return [before.size, Math.floor(after.size / periods)];
}
export function precision(icc, before, after, crossover) {
  if (!after) return Infinity;
  if (crossover) return (1 - icc) / after;
  return (1 + (after - 1) * icc) / after - (before ? before * icc * icc / (1 + (before - 1) * icc) : 0);
}
const order = (a, b) => a < b ? -1 : a > b ? 1 : 0;

// Whether a column says something the basis does not. If so, it joins the basis.
function isNew(column, basis) {
  let rest = [...column];
  for (const b of basis) { const along = rest.reduce((s, x, i) => s + x * b[i], 0); rest = rest.map((x, i) => x - along * b[i]); }
  const size = Math.sqrt(rest.reduce((s, x) => s + x * x, 0));
  if (size > 1e-9) basis.push(rest.map(x => x / size));
  return size > 1e-9;
}

// The group the others are compared with: untreated, or else sharing least with the others, or else the largest.
function reference(arms, sizes) {
  const own = arms.map(g => g.gives.filter(x => !arms.every(y => y.gives.includes(x))));
  const rank = i => [+(own[i].length > 0), +own[i].includes(PERSONAL), arms.filter((_, j) => j !== i && own[i].some(x => own[j].includes(x))).length, -sizes[i], i];
  return arms.map((_, i) => i).sort((a, b) => { const x = rank(a), y = rank(b), k = x.findIndex((v, i) => v !== y[i]); return k < 0 ? 0 : x[k] - y[k]; })[0];
}

// A trial with K groups can answer K - 1 comparisons, whatever its groups are called.
// `people` is the number measured in each arm; an arm where nobody was measured is not part of the comparison.
export function armModel(design, people = null) {
  const sharedPlan = (design?.arms?.length ?? 0) > 1 && design.arms.every(a => a.adaptive);    // personal care for every group is background
  const grouped = name => {
    const groups = new Map();
    (design?.arms ?? []).forEach((a, i) => {         // arms that give the same things are one group
      const n = people ? people[i] : a.n;
      if (!(n > 0)) return;
      const gives = [...new Set([...(a.gives ?? []).map(name), ...(a.adaptive && !sharedPlan ? [PERSONAL] : [])])].sort(order), k = gives.join("\u0001");
      const g = groups.get(k) ?? { gives, k, n: 0 };
      g.n += n; groups.set(k, g);
    });
    return groups;
  };
  let groups = grouped(g => g.replace(DOSE, ""));    // doses of one drug are one treatment, unless the dose is all that differs
  if (groups.size === 1) groups = grouped(g => g);
  const arms = [...groups.values()].sort((x, y) => order(x.k, y.k));
  if (!arms.length) return null;
  const sizes = arms.map(g => design.crossover ? Math.max(...arms.map(x => x.n)) : g.n);
  const pattern = new Map();                         // things always given together are one treatment
  for (const drug of [...new Set(arms.flatMap(g => g.gives))].sort(order)) {
    const u = arms.map(g => +g.gives.includes(drug)), k = u.join("");
    pattern.set(k, { k, u, people: sizes.reduce((t, n, i) => t + n * u[i], 0), personal: (pattern.get(k)?.personal ?? false) || drug === PERSONAL });
  }
  const byK = (x, y) => order(x.k, y.k), all = [...pattern.values()].sort(byK), basis = [], everyone = arms.map(() => 1);
  isNew(everyone, basis);                            // what the groups can tell apart, starting from time passing
  const kinds = [], unknowns = [], put = (kind, u) => { kinds.push(kind); unknowns.push(u); };
  for (const x of all.filter(x => x.personal)) if (isNew(x.u, basis) || arms.length === 1) put("policy", x.u);    // personal care for every group is part of the background
  const single = all.filter(x => !x.personal).sort((x, y) => x.people - y.people || byK(x, y));
  if (arms.length === 1) single.forEach(x => put("main", x.u));
  else {                                             // what the reference group got comes last: it is what the others are compared with
    const plain = reference(arms, sizes);
    for (const some of [single.filter(x => !x.u[plain]), single]) {
      const add = (kind, few) => { const both = arms.map((_, i) => +few.every(x => x.u[i])); if (isNew(both, basis)) put(kind, both); };
      some.forEach(x => add("main", [x]));
      some.forEach((x, i) => some.slice(i + 1).forEach(y => add("pair", [x, y])));
      some.forEach((x, i) => some.slice(i + 1).forEach((y, j) => some.slice(i + j + 2).forEach(z => add("triple", [x, y, z]))));
    }
  }
  const drift = design.randomised ? [everyone] : arms.map((_, j) => arms.map((_, i) => +(i === j)));    // randomised groups share what would have happened anyway
  return { kinds: [...kinds, ...drift.map(() => "drift")], unknowns: [...unknowns, ...drift], n: sizes };
}

// People with this assay in each arm: spread evenly, unless the card says only some arms had it.
function measured(design, only, n, people) {
  if (design.crossover) return design.arms.map(a => Math.min(n, a.n));    // everyone in the crossover passes through every period
  if (!only?.length) return design.arms.map(a => a.n * (n / people));
  const had = design.arms.map((a, i) => only.includes(i + 1) ? a.n : 0), sum = had.reduce((t, x) => t + x, 0);
  return had.map(x => x ? Math.min(x, n * x / sum) : 0);
}

// `drift` is the typical size of what would have happened anyway, in units of tau.
export function designCredit(model, tau, noise, correlation = false, drift = 1) {
  const out = Object.fromEntries(CONTRASTS.map(c => [c, 0]));
  if (!model || !(noise < Infinity)) return out;
  const n = model.n.map(x => correlation ? spare(x) : x), use = n.map((_, i) => i).filter(i => n[i] > 0);
  if (!use.length) return out;
  const cols = model.unknowns.map((u, c) => use.map(i => u[i] * (model.kinds[c] === "drift" ? drift : 1))), low = [], found = { main: [], pair: [], policy: [] };
  for (let i = 0; i < use.length; i++) {
    low.push([]);
    for (let j = 0; j <= i; j++) {
      let s = cols.reduce((t, c) => t + c[i] * c[j], 0) + (i === j ? noise / (n[use[i]] * tau * tau) : 0);
      for (let k = 0; k < j; k++) s -= low[i][k] * low[j][k];
      low[i].push(j < i ? s / low[j][j] : Math.sqrt(s));
    }
  }
  model.kinds.forEach((kind, c) => {
    if (!found[kind]) return;
    const z = [];
    for (let i = 0; i < use.length; i++) z.push((cols[c][i] - z.reduce((s, x, k) => s + low[i][k] * x, 0)) / low[i][i]);
    found[kind].push(z.reduce((s, x) => s + x * x, 0));
  });
  const best = found.main.sort((x, y) => y - x);
  return { first: best[0] ?? 0, second: best[1] ?? 0, interaction: Math.max(0, ...found.pair), policy: Math.max(0, ...found.policy) };
}

const average = xs => {
  const x = xs[0];
  if (x === null || typeof x === "string") return x;
  if (typeof x === "number") return xs.reduce((s, v) => s + v, 0) / xs.length;
  return Object.fromEntries(Object.keys(x).map(k => [k, average(xs.map(y => y[k]))]));
};

export const systemWeight = s => capacity(s);
const pairWeightSum = list => { let t = 0; for (let i = 0; i < list.length; i++) for (let j = i + 1; j < list.length; j++) t += systemWeight(list[i]) * systemWeight(list[j]); return t; };

// How many questions each family holds: one for each system, or one for each pair of systems. Within each family we weight by capacity.
export function questions(ref) {
  const all = ref.systems.length, moving = ref.systems.filter(s => s.changes).length, responding = ref.systems.filter(s => s.responds ?? s.changes).length, pairs = n => n * (n - 1) / 2;
  return { within: all, between: pairs(all), change: pairs(moving), response: responding, together: pairs(responding), personal: responding };
}
const perQuestion = (families, bench, ref) => { const count = questions(ref); return bench.reduce((s, f) => s + count[f] * families[f], 0) / bench.reduce((s, f) => s + count[f], 0); };

// level null: the average over all four effect sizes. Levels 1 to 4: one size.
export function score(study, ref, constants, level = null) {
  if ((study.organism ?? "human") !== "human") study = { n: 0, layers: [] };
  const { systems } = ref;
  const people = study.n, rows = {}, pick = (t, id) => t[id] ?? t.default;
  const nested = constants.overlap ?? 1, group = study.design;
  const sharedN = (a, b, n) => n ? (a * b / n) + nested * (Math.min(a, b) - a * b / n) : 0;
  for (const layer of study.layers ?? []) {
    const s = systems.find(x => x.id === layer.system), dim = dimensions(s, layer, pick(constants.panel, s.id), knownShare);
    const q = dim / capacity(s), icc = s.changes ? pick(constants.stability, s.id) : 1;
    const n = Math.min(people, layer.n ?? people), days = visitDays(layer), { reversals, quality } = calendar(layer);
    if (n > 0 && dim > 0 && days.length) (rows[s.id] ??= []).push({ q, dim, n, days, icc, quality, reversals,
      rel: reliability(icc, 1 + (wholeDays(days).length - 1) * quality), fixed: !s.changes, cohort: layer.cohort ?? "", arms: layer.arms });
  }
  const have = systems.filter(s => rows[s.id]).map(s => ({ id: s.id, w: systemWeight(s), changes: s.changes, responds: s.responds ?? s.changes, rows: rows[s.id] }));
  const links = {};
  have.forEach((s, i) => have.slice(i + 1).forEach(t => {
    const both = links[s.id + "~" + t.id] = [];
    for (const a of s.rows) for (const b of t.rows) {
      const quality = Math.min(a.quality, b.quality);
      if (a.cohort !== b.cohort || !quality) continue;
      const fixed = a.fixed || b.fixed, kw = syncWeight(a.days, b.days, fixed);
      let n = sharedN(a.n, b.n, people);
      if (group && (a.arms || b.arms)) {
        const [left, right] = [a, b].map(x => measured(group, x.arms, x.n, people));
        n = Math.min(n, left.reduce((sum, p, j) => sum + sharedN(p, right[j], group.arms[j].n), 0));
      }
      if (kw && n) both.push({ a, b, n, q: a.q * b.q, kw, quality, time: fixed ? 0 : quality * elapsed(pairedDays(a.days, b.days, .5)) });
    }
  }));
  const at = k => scoreLevel(study, ref, constants, k, have, links, sharedN);
  return { ...(level === null ? average(ref.levels.map(l => at(l.id))) : at(level)), ...geometry(have, links, people) };
}

function scoreLevel(study, ref, constants, level, have, links, sharedN) {
  const shrink = 2 ** (level - 1), tau = {};
  for (const k in constants) if (k.startsWith("tau_")) tau[k.slice(4)] = (constants[k].value ?? constants[k]) / shrink;
  const spread = tau.personal * shrink, linkSpread = tau.between * shrink, systems = ref.systems;
  const zero = ids => Object.fromEntries(ids.map(i => [i, 0]));
  const out = { observe: 0, intervene: null, whole: 0, families: zero([...OBSERVE, ...INTERVENE]), systems: zero(systems.map(s => s.id)),
    contrasts: {}, lags: zero(ref.lags.map(g => g.id)), person_depth: 0, depth_repeats: zero(REPEATS), cells: {} };
  const people = study.n, top = xs => xs.reduce((m, x) => Math.max(m, x), 0);
  const worth = x => x.q * credit(x.n, tau.within);
  for (const s of have) out.systems[s.id] = s.rows.reduce((o, x) => worth(x) > worth(o) || (worth(x) === worth(o) && x.days.length > o.days.length) ? x : o).q;
  const wAll = systems.reduce((t, s) => t + systemWeight(s), 0), wPairs = pairWeightSum(systems), wMovingPairs = pairWeightSum(systems.filter(s => s.changes));
  const families = zero([...OBSERVE, ...INTERVENE]), episodes = study.episodes ?? [];
  for (const s of have) { const v = top(s.rows.map(x => x.q * credit(spare(x.n) * x.rel, tau.within))); out.cells[s.id] = v; families.within += s.w * v / wAll; }
  have.forEach((s, i) => have.slice(i + 1).forEach(t => {
    const pw = s.w * t.w, both = links[s.id + "~" + t.id];
    if (!both.length) return;
    const cell = { between: top(both.map(({ a, b, n, q, kw }) => q * credit(spare(n) * a.rel * b.rel * kw * kw, tau.between))), change: 0 };
    families.between += pw * cell.between / wPairs;
    if (s.changes && t.changes) for (const g of ref.lags) {
      const tol = Math.min(30, Math.max(0.5, 0.25 * g.from));
      let extra = 0;
      for (const e of episodes) if (e.systems.includes(s.id) && e.systems.includes(t.id)) extra += e.n * steps(visitDays(e), g.from, g.to) * calendar(e).quality;
      const v = top(both.map(({ a, b, n, q, quality }) => q * credit(spare(shared((n * steps(pairedDays(a.days, b.days, tol), g.from, g.to) + extra) * quality, n, linkSpread)), tau.change)));
      out.lags[g.id] += pw * v / wMovingPairs; cell.change += v / ref.lags.length;
    }
    out.cells[s.id + "~" + t.id] = cell;
  }));
  families.change = Object.values(out.lags).reduce((s, v) => s + v, 0) / ref.lags.length;

  const design = study.design, trial = !!design?.arms?.length, swap = !!design?.crossover;
  const respSys = systems.filter(s => s.responds ?? s.changes), wResp = respSys.reduce((t, s) => t + systemWeight(s), 0), wRespPairs = pairWeightSum(respSys);
  const driftMult = DRIFT_SCALE * shrink;
  for (const c of CONTRASTS) out.contrasts[c] = zero(INTERVENE);
  if (trial) for (const h of HORIZONS) {
    const live = have.filter(s => s.responds).map(s => ({ w: s.w, rows: s.rows.map(x => {
      const [before, after] = samples(x.days, swap ? design.arms.length : 1, h);
      if (!x.quality) return null;
      const v = precision(x.icc, before, after, swap) / x.quality;
      if (!(v < Infinity)) return null;
      const postDays = x.days.filter(d => d >= h);
      const own = spread ** 2 / (spread ** 2 + v), own11 = spread ** 2 / (spread ** 2 + precision(x.icc, 1, 1, false));
      return { ...x, before, after, v: v + spread ** 2, postDays, own, ownRel: own / own11, people: measured(design, x.arms, x.n, people) };
    }).filter(Boolean) })).filter(s => s.rows.length);
    live.forEach(({ w: ws, rows: xs }, i) => {
      const got = xs.map(x => {
        const model = armModel(design, x.people);
        return { q: x.q, response: designCredit(model, tau.effect, x.v, false, driftMult),
          personal: x.before > 0 ? designCredit(model, tau.between, 1 / x.own, true, driftMult) : zero(CONTRASTS) };
      });
      for (const c of CONTRASTS) for (const f of ["response", "personal"]) out.contrasts[c][f] += ws * top(got.map(g => g.q * g[f][c])) / (wResp * HORIZONS.length);
      for (const { w: wt, rows: ys } of live.slice(i + 1)) {
        const pw = ws * wt, topT = zero(CONTRASTS);
        for (const x of xs) for (const y of ys) {
          if (x.cohort !== y.cohort) continue;
          const kw = syncWeight(x.postDays, y.postDays, false);
          if (kw <= 0) continue;
          const both = x.people.map((n, k) => sharedN(n, y.people[k], design.arms[k].n)), relXY = x.ownRel * y.ownRel * kw * kw;
          const g = designCredit(armModel(design, both), tau.together, 1 / relXY, true, driftMult);
          for (const c of CONTRASTS) topT[c] = Math.max(topT[c], x.q * y.q * g[c]);
        }
        for (const c of CONTRASTS) out.contrasts[c].together += pw * topT[c] / (wRespPairs * HORIZONS.length);
      }
    });
  }
  for (const f of INTERVENE) families[f] = CONTRASTS.reduce((s, c) => s + out.contrasts[c][f], 0) / CONTRASTS.length;
  Object.assign(out.families, families);
  out.observe = perQuestion(out.families, OBSERVE, ref);
  out.intervene = trial ? perQuestion(out.families, INTERVENE, ref) : null;
  out.whole = (out.observe + (out.intervene ?? 0)) / 2;
  for (const k of REPEATS) out.depth_repeats[k] = have.reduce((t, s) => t + s.w * kth(s.rows, k, people), 0) / wAll;
  out.person_depth = out.depth_repeats[1];
  return out;
}
