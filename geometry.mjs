// Numerical counterparts of src/anibench/geometry.py, including the Jacobi stopping rule.
import { canonicalName } from "./canonical.mjs";
const sum = xs => xs.reduce((a, b) => a + b, 0);
export function effectiveDimension(spectrum) {
  if (!spectrum.length || spectrum.some(v => !Number.isFinite(v) || v < 0)) throw new RangeError("Expected non-negative finite eigenvalues");
  const scale = spectrum.reduce((a, b) => Math.max(a, b), 0);
  if (!scale) return 0;
  const values = spectrum.map(x => x / scale), total = sum(values), p = values.map(x => x / total).filter(Boolean);
  return Math.min(1 / sum(p.map(x => x * x)), Math.exp(-sum(p.map(x => x * Math.log(x)))));
}

export const capacity = (system, f = system.reference_features) => f / (1 + (f - 1) * system.rms_correlation ** 2);
export function dimensions(system, layer, panel, knownShare) {
  const cap = capacity(system);
  if (layer.eigenvalues?.every(v => v === 0)) return 0;
  if (layer.kind === "questionnaire" || system.id === "mood") return 1;
  const f = layer.analytes ? new Set(layer.analytes.map(canonicalName)).size : layer.features;
  if (layer.eigenvalues) return Math.min(cap, f, effectiveDimension(layer.eigenvalues));
  return Math.min(capacity(system, f), cap * knownShare(f, system.reference_features, panel));
}

export function calendar(layer) {
  const days = layer.days ?? [0];
  const reversals = Array.isArray(days) ? days.reduce((r, b, i) => r + Number(i > 0 && days[i - 1] > b), 0) : 0;
  return { reversals, quality: layer.linked === false ? 0 : 1 / (1 + reversals) };
}

export function elapsed(days) {
  let time = 0;
  for (let i = 1; i < days.length; i++) {
    const gap = days[i] - days[i - 1];
    if (gap > 0) time += Math.min(1, gap, 365 / gap);
  }
  return time;
}

export function fiedler(edges) {
  const n = edges.length, degree = edges.map(sum);
  if (n < 2 || degree.includes(0)) return 0;
  const a = edges.map((row, i) => row.map((v, j) => i === j ? 1 : -v / Math.sqrt(degree[i] * degree[j])));
  for (let sweep = 0; sweep < 64; sweep++) {
    let done = true;
    for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) {
      const x = a[i][j];
      if (Math.abs(x) <= 1e-14) continue;
      done = false;
      const r = (a[j][j] - a[i][i]) / (2 * x);
      const t = (r >= 0 ? 1 : -1) / (Math.abs(r) + Math.sqrt(1 + r * r));
      const c = 1 / Math.sqrt(1 + t * t), s = t * c;
      a[i][i] -= t * x; a[j][j] += t * x; a[i][j] = a[j][i] = 0;
      for (let k = 0; k < n; k++) if (k !== i && k !== j) {
        const u = a[k][i], v = a[k][j];
        a[k][i] = a[i][k] = c * u - s * v;
        a[k][j] = a[j][k] = s * u + c * v;
      }
    }
    if (done) break;
  }
  const value = a.map((row, i) => row[i]).sort((x, y) => x - y)[1];
  return value < 1e-12 ? 0 : value;
}

export function weakestBridge(edges, nodes) {
  if (nodes.length < 2) return 0;
  const reached = [nodes[0]], left = new Set(nodes.slice(1));
  let low = 1;
  while (left.size) {
    let best = 0, next;
    for (const i of reached) for (const j of left) if (edges[i][j] > best) { best = edges[i][j]; next = j; }
    if (!best) return 0;
    low = Math.min(low, best); reached.push(next); left.delete(next);
  }
  return low;
}

export function geometry(have, links, people) {
  const n = have.length, matrix = () => have.map(() => Array(n).fill(0)), graph = matrix(), longitudinal = matrix();
  const dims = {}, edges = {}, moving = [], reversals = new Map();
  let repeats = 0;
  have.forEach(({ id, rows, changes }, i) => {
    dims[id] = Math.max(...rows.map(x => x.dim * x.n / people));
    if (changes) {
      moving.push(i);
      repeats += Math.max(...rows.map(x => x.dim * x.n / people * x.quality * elapsed(x.days)));
    }
    for (const x of rows) if (x.reversals) reversals.set(JSON.stringify([id, x.days, x.reversals]), x.reversals);
    for (let j = 0; j < i; j++) {
      const key = have[j].id + "~" + id, pairs = links[key];
      if (!pairs?.length) continue;
      const g = Math.max(...pairs.map(x => x.kw * x.n / people * (1 + x.time) / (2 + x.time)));
      const b = Math.max(...pairs.map(x => x.n / people * x.time / (1 + x.time)));
      graph[i][j] = graph[j][i] = g;
      longitudinal[i][j] = longitudinal[j][i] = b;
      edges[key] = { weight: g, bridge: b };
    }
  });
  const width = sum(Object.values(dims)), depth = width ? 1 + repeats / width : 0;
  const lambda2 = fiedler(graph), bridge = weakestBridge(longitudinal, moving);
  const coherence = n ? bridge * Math.min(1, lambda2 * (n - 1) / n) : 0;
  const remaining = new Set(moving), components = [], pair_support = {};
  while (remaining.size) {
    const group = new Set([Math.min(...remaining)]);
    for (const i of group) {
      remaining.delete(i);
      for (const j of remaining) if (longitudinal[i][j] > 0) group.add(j);
    }
    components.push([...group].sort((a,b)=>a-b).map(i=>have[i].id));
  }
  for (const i of moving) for (const j of moving) if (i < j) pair_support[have[i].id+"~"+have[j].id] = longitudinal[i][j];
  const bridge_reason = moving.length < 2 ? "fewer than two changing systems" : !bridge ? "disconnected repeat sampling" : null;
  return { components, pair_support, bridge_reason, supported_pairs:Object.values(pair_support).filter(x=>x>0).length, width, depth, wxd: width * depth, effective_dimensions: dims, edges, lambda2, bridge, coherence,
    coordinated_wxd: width * depth * coherence, calendar_reversals: sum([...reversals.values()]) };
}
