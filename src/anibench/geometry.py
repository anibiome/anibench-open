"""Design geometry for AniBench 4.1. No observations are imputed by the graph."""
import math
from functools import lru_cache

from .canonical import canonical_name


def _total(values):
    # Match JavaScript's order of accumulation on all supported Python versions.
    result = 0
    for x in values:
        result += x
    return result


def effective_dimension(eigenvalues):
    """Participation ratio bounded by spectral effective rank, invariant to units."""
    if not eigenvalues or any(type(v) not in (float, int) or not math.isfinite(v) or v < 0 for v in eigenvalues):
        raise ValueError("Expected non-negative finite eigenvalues")
    scale = max(eigenvalues)
    if not scale:
        return 0.0
    values = [v / scale for v in eigenvalues if v]
    total = _total(values)
    p = [x / total for x in values if x / total > 0]
    return min(1 / _total(x * x for x in p), math.exp(-_total(x * math.log(x) for x in p)))


def capacity(system, count=None):
    """PR of a correlation matrix given its off-diagonal RMS. No matrix allocation."""
    f = system["reference_features"] if count is None else count
    return f / (1 + (f - 1) * system["rms_correlation"] ** 2)


def dimensions(system, layer, panel, known_share):
    cap = capacity(system)
    if "eigenvalues" in layer and not any(layer["eigenvalues"]):
        return 0.0
    if layer.get("kind") == "questionnaire" or system["id"] == "mood":
        return 1.0
    f = len({canonical_name(v) for v in layer["analytes"]}) if "analytes" in layer else layer["features"]
    if "eigenvalues" in layer:
        return min(cap, f, effective_dimension(layer["eigenvalues"]))
    return min(capacity(system, f), cap * known_share(f, system["reference_features"], panel))


def calendar(layer):
    days = layer.get("days", [0])
    reversals = 0 if isinstance(days, dict) else _total(a > b for a, b in zip(days, days[1:]))
    # New rows and copied timestamps must never dilute a reversal.
    return reversals, (1 / (1 + reversals) if layer.get("linked", True) else 0.0)


@lru_cache(maxsize=8192)
def elapsed(days):
    """Equivalent linked transitions. Discount sub-day repeats and gaps over a year."""
    return _total(min(1.0, b - a, 365 / (b - a)) for a, b in zip(days, days[1:]) if b > a)


def fiedler(edges):
    """Second eigenvalue of the normalized Laplacian via symmetric Jacobi sweeps."""
    n = len(edges)
    degree = [_total(row) for row in edges]
    if n < 2 or not all(degree):
        return 0.0
    a = [[1.0 if i == j else -v / math.sqrt(degree[i] * degree[j]) for j, v in enumerate(row)] for i, row in enumerate(edges)]
    for _ in range(64):
        done = True
        for i in range(n):
            for j in range(i + 1, n):
                x = a[i][j]
                if abs(x) <= 1e-14:
                    continue
                done = False
                r = (a[j][j] - a[i][i]) / (2 * x)
                t = (1 if r >= 0 else -1) / (abs(r) + math.sqrt(1 + r * r))
                c = 1 / math.sqrt(1 + t * t)
                s = t * c
                a[i][i] -= t * x
                a[j][j] += t * x
                a[i][j] = a[j][i] = 0.0
                for k in range(n):
                    if k != i and k != j:
                        u, v = a[k][i], a[k][j]
                        a[k][i] = a[i][k] = c * u - s * v
                        a[k][j] = a[j][k] = s * u + c * v
        if done:
            break
    value = sorted(a[i][i] for i in range(n))[1]
    return 0.0 if value < 1e-12 else value


def weakest_bridge(edges, nodes):
    """Bottleneck of a maximum spanning tree over the changing systems."""
    if len(nodes) < 2:
        return 0.0
    reached, left, low = {nodes[0]}, set(nodes[1:]), 1.0
    while left:
        weight, j = max((edges[i][j], j) for i in reached for j in left)
        if not weight:
            return 0.0
        low = min(weight, low)
        reached.add(j)
        left.remove(j)
    return low


def geometry(rows, links, people):
    names = list(rows)
    n = len(names)
    graph = [[0.0] * n for _ in names]
    longitudinal = [[0.0] * n for _ in names]
    dims, repeats, observed, moving = {}, 0.0, {}, []
    reversals = set()
    for i, name in enumerate(names):
        xs = rows[name]
        dims[name] = max(x["dim"] * x["n"] / people for x in xs)
        if not xs[0]["fixed"]:
            moving.append(i)
            repeats += max(x["dim"] * x["n"] / people * x["quality"] * elapsed(x["days"]) for x in xs)
        reversals.update((name, x["dkey"], x["reversals"]) for x in xs)
        for j in range(i):
            key = names[j] + "~" + name
            pairs = links.get(key, [])
            if not pairs:
                continue
            g = max(a["kw"] * a["n"] / people * (1 + a["time"]) / (2 + a["time"]) for a in pairs)
            b = max(a["n"] / people * a["time"] / (1 + a["time"]) for a in pairs)
            graph[i][j] = graph[j][i] = g
            longitudinal[i][j] = longitudinal[j][i] = b
            observed[key] = {"weight": g, "bridge": b}
    width = _total(dims.values())
    depth = 1 + repeats / width if width else 0.0
    connectivity, bridge = fiedler(graph), weakest_bridge(longitudinal, moving)
    coherence = bridge * min(1.0, connectivity * (n - 1) / n) if n else 0.0
    remaining, components = set(moving), []
    while remaining:
        group = {min(remaining)}
        remaining -= group
        while new := {j for i in group for j in remaining if longitudinal[i][j] > 0}:
            group.update(new)
            remaining -= new
        components.append([names[i] for i in sorted(group)])
    support = {names[i]+"~"+names[j]: longitudinal[i][j] for i in moving for j in moving if i < j}
    reason = "fewer than two changing systems" if len(moving) < 2 else "disconnected repeat sampling" if not bridge else None
    return {"components": components, "pair_support": support, "bridge_reason": reason,
            "supported_pairs": sum(v > 0 for v in support.values()), "width": width, "depth": depth, "wxd": width * depth, "effective_dimensions": dims, "edges": observed,
            "lambda2": connectivity, "bridge": bridge, "coherence": coherence, "coordinated_wxd": width * depth * coherence,
            "calendar_reversals": _total(r for _, _, r in reversals)}
