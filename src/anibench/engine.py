"""AniBench 4.1. Expected uncertainty reduction, effective width and graph geometry."""
from __future__ import annotations

import itertools
import json
import math
import re
from functools import lru_cache
from importlib.resources import files

from .canonical import canonicalize
from .geometry import calendar, capacity, dimensions, elapsed, geometry

OBSERVE = ("within", "between", "change")
INTERVENE = ("response", "together", "personal")
CONTRASTS = ("first", "second", "interaction", "policy")
PERSONAL = "*personal plan*"
DOSE = re.compile(r"\s*@.*$|\s+\d[\d.,]*\s*(mcg|µg|ug|mg|g|kg|iu|ml|units?)\b.*$", re.I)
REPEATS = (1, 3, 6, 10)
HORIZONS = (1, 28, 180, 365)    # acute, remodeling, durable, long-term intervention horizons (days)
LINK = 365                      # hard cutoff for cross-system linkage (days)
SYNC_TAU = 90.0                 # Ornstein-Uhlenbeck state-coherence decay scale (days)
DRIFT_SCALE = 2.5               # background/placebo/confounding prior SD in units of Level-1 tau_effect


@lru_cache
def _read(name: str) -> str:
    return files("anibench").joinpath("data", name).read_text()


def reference() -> dict:
    return json.loads(_read("reference.json"))


def constants() -> dict:
    """Expose the v4 planner contract while keeping the calibration export intact."""
    measured = json.loads(_read("constants.json"))
    planning = reference()["planning"]
    return {**measured, "schema": "anibench.constants.v4",
            "assay_units": planning["assay_units"], "assay_units_note": planning["assay_units_note"]}


def flat_constants(raw: dict | None = None) -> dict:
    """The numbers the engine uses, without their provenance."""
    raw = raw or constants()
    return {**{k: v["value"] for k, v in raw.items() if k.startswith("tau_")}, "stability": raw["stability"], "panel": raw["panel"]}


def system_weight(system: dict) -> float:
    return capacity(system)


def questions(ref: dict | None = None) -> dict:
    """How many questions each family holds: one for each system, or one for each pair of systems."""
    systems = (ref or reference())["systems"]
    pairs = lambda n: n * (n - 1) // 2                                              # noqa: E731
    moving, responding = sum(s["changes"] for s in systems), sum(s.get("responds", s["changes"]) for s in systems)
    return {"within": len(systems), "between": pairs(len(systems)), "change": pairs(moving),
            "response": responding, "together": pairs(responding), "personal": responding}


def per_question(fam: dict, bench: tuple, ref: dict) -> float:
    """The average over all questions of a bench. Family weights are question counts. Within families we weight by capacity."""
    count = questions(ref)
    return sum(count[f] * fam[f] for f in bench) / sum(count[f] for f in bench)


def credit(m: float, tau: float) -> float:
    x = m * tau * tau
    return x / (1 + x) if x < math.inf else 1.0


def shared(steps_seen: float, people: float, spread: float) -> float:
    """Information from many changes in few people. People differ, so one person followed forever is still one person."""
    return steps_seen / (1 + spread * spread * steps_seen / people) if people else 0.0


def spare(m: float) -> float:
    """What is left for a correlation once two observations have paid for the averages and the spreads."""
    return max(0.0, m - 2)


def known_share(features: float, full: float, panel: dict) -> float:
    """Share of a system that is known: read directly, plus inferred from what was read.

    Half-saturation scales at least as 0.25 * sqrt(full) so tiny panels cannot extrapolate
    across vastly larger multi-compartment reference universes (e.g. 28M CpGs or 600k cell-type genes).
    """
    if features <= 0:
        return 0.0
    seen = min(1.0, features / full)
    half_eff = max(panel["half"], 0.25 * math.sqrt(full))
    return seen + (1 - seen) * panel["ceiling"] * features / (features + half_eff)


def reliability(icc: float, visits: int) -> float:
    return visits * icc / (1 + (visits - 1) * icc) if visits else 0.0


def _days_key(layer: dict) -> tuple:
    d = layer.get("days", [0])
    if isinstance(d, dict):
        return ("grid", d["every"], d["for"], d.get("from", 0))
    return tuple(sorted(set(d)))


@lru_cache(maxsize=4096)
def _visit_days_cached(key: tuple) -> tuple[float, ...]:
    if key and key[0] == "grid":
        _, every, span, start = key
        ratio = math.nextafter(span / every, math.inf)
        if ratio >= 100_001:
            raise ValueError("Schedule exceeds 100,001 visits")
        return tuple(dict.fromkeys(start + i * every for i in range(int(ratio) + 1)))
    return key


@lru_cache(maxsize=4096)
def _whole_days_cached(key: tuple) -> tuple[int, ...]:
    return tuple(sorted({math.ceil(d) if d > 0 else math.floor(d) for d in _visit_days_cached(key)}))


def visit_days(layer: dict) -> list[float]:
    return list(_visit_days_cached(_days_key(layer)))


def whole_days(days: list[float]) -> list[int]:
    """Samples taken on one day are one visit. Anything after day 0 started counts as after it."""
    return sorted({math.ceil(d) if d > 0 else math.floor(d) for d in days})


def had_both(a: float, b: float, people: float, nested: float = 1.0) -> float:
    """People with both assays. Papers rarely print it. 1: the smaller group had both. 0: only as many as chance gives."""
    if not people:
        return 0.0
    chance = a * b / people
    return chance + nested * (min(a, b) - chance)


def min_gap(a: list[float], b: list[float]) -> float:
    """Smallest time gap in days between any visit in ``a`` and any visit in ``b``."""
    i = j = 0
    best = math.inf
    while i < len(a) and j < len(b):
        gap = abs(a[i] - b[j])
        if gap < best:
            best = gap
        if a[i] < b[j]:
            i += 1
        else:
            j += 1
    return best


def sync_weight(a: list[float], b: list[float], fixed_any: bool = False) -> float:
    """Simultaneity kernel K(dt) = exp(-dt / SYNC_TAU) for dt <= LINK, else 0. Fixed traits (genome) always link."""
    if fixed_any:
        return 1.0
    if not a or not b:
        return 0.0
    dt = min_gap(a, b)
    return 0.0 if dt > LINK else math.exp(-dt / SYNC_TAU)


def paired_days(a: list[float], b: list[float], tol: float) -> list[float]:
    """Symmetric 1-to-1 co-timed midpoints where both assays were measured within ``tol`` days."""
    i = j = 0
    out: list[float] = []
    while i < len(a) and j < len(b):
        if abs(a[i] - b[j]) <= tol:
            out.append(0.5 * (a[i] + b[j]))
            i += 1
            j += 1
        elif a[i] < b[j]:
            i += 1
        else:
            j += 1
    return out


def steps(days: list[float], low: float, high: float) -> int:
    """Non-overlapping changes whose gap falls in [low, high)."""
    count, at = 0, 0
    for j in range(1, len(days)):
        gap = days[j] - days[at]
        if gap >= high:                     # move the start forward until the gap could fit
            while at < j and days[j] - days[at] >= high:
                at += 1
            gap = days[j] - days[at]
        if low <= gap < high:
            count, at = count + 1, j
    return count


@lru_cache(maxsize=16384)
def _sync_weight_cached(ka: tuple, kb: tuple, fixed_any: bool) -> float:
    return sync_weight(_visit_days_cached(ka), _visit_days_cached(kb), fixed_any)


@lru_cache(maxsize=16384)
def _post_sync_weight_cached(ka: tuple, kb: tuple, horizon: int) -> float:
    da = [d for d in _visit_days_cached(ka) if d >= horizon]
    db = [d for d in _visit_days_cached(kb) if d >= horizon]
    return sync_weight(da, db, False)


@lru_cache(maxsize=32768)
def _lag_steps_cached(ka: tuple, kb: tuple, tol: float, low: float, high: float) -> int:
    return steps(paired_days(_visit_days_cached(ka), _visit_days_cached(kb), tol), low, high)


@lru_cache(maxsize=8192)
def _samples_cached(key: tuple, periods: int, horizon: int) -> tuple[int, int]:
    return samples(_visit_days_cached(key), periods, horizon)


def samples(days: list[float], periods: int, horizon: int = 1) -> tuple[int, int]:
    """Visits before treatment, and visits at or after ``horizon`` days in each period."""
    # Test elapsed time before bucketing. Hour-one samples cannot satisfy day one.
    return len({math.floor(x) for x in days if x <= 0}), len({math.ceil(x) for x in days if x >= horizon}) // periods


def precision(icc: float, before: int, after: int, crossover: bool) -> float:
    """Variance of one person's estimated change, in units of the between-person variance (ANCOVA)."""
    if not after:
        return math.inf
    if crossover:
        return (1 - icc) / after
    v = (1 + (after - 1) * icc) / after
    return v - (before * icc * icc / (1 + (before - 1) * icc) if before else 0.0)


def _is_new(column: list[float], basis: list[list[float]]) -> bool:
    """Whether a column says something the basis does not. If so, it joins the basis."""
    rest = list(column)
    for b in basis:
        along = sum(x * y for x, y in zip(rest, b))
        rest = [x - along * y for x, y in zip(rest, b)]
    size = math.sqrt(sum(x * x for x in rest))
    if size > 1e-9:
        basis.append([x / size for x in rest])
    return size > 1e-9


def _reference(arms: list[frozenset], sizes: list[float]) -> int:
    """The group the others are compared with: untreated, or else sharing least with the others, or else the largest."""
    shared = frozenset.intersection(*arms)
    own = [a - shared for a in arms]
    return min(range(len(arms)), key=lambda i: (bool(own[i]), PERSONAL in own[i], sum(bool(own[i] & x) for j, x in enumerate(own) if j != i), -sizes[i], i))


def arm_model(design: dict | None, people: tuple | None = None) -> dict | None:
    """What each group of a trial went through, as a table of unknowns.

    `people` is the number measured in each arm; an arm where nobody was measured is not part of the comparison.
    Every group's change is the sum of the treatments it got, their interactions, and what would have happened anyway
    (time, expectation, regression to the mean, and anything every group received).
    A trial with K groups can answer K - 1 comparisons, whatever its groups are called.
    """
    arms = (design or {}).get("arms", [])
    shared_plan = len(arms) > 1 and all(a.get("adaptive") for a in arms)    # personal care for every group is background
    given = tuple((frozenset(a.get("gives", [])) | ({PERSONAL} if a.get("adaptive") and not shared_plan else set()), n)
                  for a, n in zip(arms, people or [a["n"] for a in arms]) if n > 0)
    drugs = tuple((frozenset(DOSE.sub("", g) for g in gives), n) for gives, n in given)
    if len({g for g, _ in drugs}) > 1:               # doses of one drug are one treatment, unless the dose is all that differs
        given = drugs
    return _arm_model(given, bool(design.get("randomised")), bool(design.get("crossover"))) if given else None


@lru_cache(maxsize=4096)
def _arm_model(given: tuple, randomised: bool, crossover: bool) -> dict:
    groups: dict[frozenset, float] = {}
    for gives, n in given:                           # arms that give the same things are one group
        groups[gives] = groups.get(gives, 0) + n
    arms = sorted(groups, key=sorted)
    sizes = [max(groups.values()) if crossover else groups[g] for g in arms]    # in a crossover everyone passes through every group
    pattern: dict[tuple, bool] = {}                  # things always given together are one treatment
    for drug in sorted(frozenset().union(*arms)):
        k = tuple(drug in g for g in arms)
        pattern[k] = pattern.get(k, False) or drug == PERSONAL
    everyone = [1.0] * len(arms)
    basis: list[list[float]] = []                    # what the groups can tell apart, starting from time passing
    _is_new(everyone, basis)
    found = [("policy", k) for k, personal in sorted(pattern.items())      # personal care for every group is part of the background
             if personal and (_is_new([float(x) for x in k], basis) or len(arms) == 1)]
    single = sorted((k for k, personal in pattern.items() if not personal), key=lambda k: (sum(n for n, x in zip(sizes, k) if x), k))
    if len(arms) == 1:
        found += [("main", k) for k in single]
    else:                                            # what the reference group got comes last: it is what the others are compared with
        plain = _reference(arms, sizes)
        for some in ([k for k in single if not k[plain]], single):
            for size, kind in ((1, "main"), (2, "pair"), (3, "triple")):
                for few in itertools.combinations(some, size):
                    both = tuple(all(k[i] for k in few) for i in range(len(arms)))
                    if _is_new([float(x) for x in both], basis):
                        found.append((kind, both))
    # randomised groups share what would have happened anyway; without randomisation each group has its own
    drift = [everyone] if randomised else [[float(i == j) for i in range(len(arms))] for j in range(len(arms))]
    return {"kinds": [kind for kind, _ in found] + ["drift"] * len(drift), "unknowns": [[float(x) for x in k] for _, k in found] + drift, "n": sizes}


def measured(design: dict, layer: dict, n: float, people: float) -> tuple:
    """People with this assay in each arm: spread evenly, unless the card says only some arms had it."""
    arms, only = design["arms"], layer.get("arms")
    if design.get("crossover"):                      # everyone in the crossover passes through every period
        return tuple(min(n, a["n"]) for a in arms)
    if not only:
        return tuple(a["n"] * (n / people) for a in arms)
    had = [a["n"] if i in only else 0 for i, a in enumerate(arms, 1)]
    return tuple(min(x, n * x / sum(had)) if x else 0.0 for x in had)


def design_credit(model: dict | None, tau: float, noise: float, correlation: bool = False, drift: float = 1.0) -> dict:
    """Share of uncertainty removed about each treatment question. Exact for normal priors and normal noise.

    `noise` is the variance one person contributes. `drift` is the typical size of what would have happened anyway, in units of `tau`.
    """
    out = dict.fromkeys(CONTRASTS, 0.0)
    if not model or not noise < math.inf:
        return out
    n = [spare(x) if correlation else x for x in model["n"]]
    use = [j for j, x in enumerate(n) if x > 0]
    if not use:
        return out
    cols = [[u[j] * (drift if kind == "drift" else 1.0) for j in use] for kind, u in zip(model["kinds"], model["unknowns"])]
    low: list[list[float]] = []                      # Cholesky factor of the covariance of the groups' results
    for i in range(len(use)):
        row = []
        for j in range(i + 1):
            s = sum(c[i] * c[j] for c in cols) - sum(row[k] * low[j][k] for k in range(j)) if j < i else \
                sum(c[i] * c[i] for c in cols) + noise / (n[use[i]] * tau * tau) - sum(x * x for x in row)
            row.append(s / low[j][j] if j < i else math.sqrt(s))
        low.append(row)
    found: dict[str, list[float]] = {}
    for kind, c in zip(model["kinds"], cols):
        if kind in ("main", "pair", "policy"):
            z: list[float] = []
            for i in range(len(use)):
                z.append((c[i] - sum(low[i][k] * z[k] for k in range(i))) / low[i][i])
            found.setdefault(kind, []).append(sum(x * x for x in z))
    best = sorted(found.get("main", []), reverse=True) + [0.0, 0.0]
    return {"first": best[0], "second": best[1], "interaction": max(found.get("pair", [0.0])), "policy": max(found.get("policy", [0.0]))}


def kth(xs: list[dict], k: int, people: float) -> float:
    """Share of one system read in an average participant on at least k different days.

    Static traits (genome) count once (k == 1) and do not inflate repeated-visit depth (k > 1).
    """
    if xs[0]["fixed"]:
        return max(x["q"] * x["n"] / people for x in xs) if k == 1 else 0.0
    best: dict[int, float] = {}
    for x in xs:
        if k > 1 and not x["quality"]:
            continue
        for d in _whole_days_cached(x["dkey"]):
            best[d] = max(best.get(d, 0.0), x["q"] * x["n"] / people)
    return sorted(best.values(), reverse=True)[k - 1] if len(best) >= k else 0.0


def average(xs: list):
    if isinstance(xs[0], dict):
        return {k: average([x[k] for x in xs]) for k in xs[0]}
    return xs[0] if xs[0] is None or isinstance(xs[0], str) else sum(xs) / len(xs)


@lru_cache(maxsize=16384)
def _paired_time(ka, kb):
    return elapsed(tuple(paired_days(_visit_days_cached(ka), _visit_days_cached(kb), 0.5)))


def _links(study, have, nested):
    people, design, links = study["n"], study.get("design"), {}
    for (s, xs), (t, ys) in itertools.combinations(have, 2):
        both = []
        for a, b in itertools.product(xs, ys):
            quality = min(a["quality"], b["quality"])
            if a["cohort"] != b["cohort"] or not quality:
                continue
            fixed = a["fixed"] or b["fixed"]
            kw = _sync_weight_cached(a["dkey"], b["dkey"], fixed)
            n = had_both(a["n"], b["n"], people, nested)
            if design and (a["layer"].get("arms") or b["layer"].get("arms")):
                left, right = (measured(design, x["layer"], x["n"], people) for x in (a, b))
                n = min(n, sum(had_both(p, r, g["n"], nested) for p, r, g in zip(left, right, design["arms"]) if g["n"]))
            if kw and n:
                time = 0 if fixed else quality * _paired_time(a["dkey"], b["dkey"])
                both.append(dict(a=a, b=b, n=n, q=a["q"] * b["q"], kw=kw, time=time, quality=quality))
        links[s["id"] + "~" + t["id"]] = both
    return links


def score(study: dict, level: int | None = None, const: dict | None = None, ref: dict | None = None) -> dict:
    """Score a card at one effect size or average four levels. Geometry is level independent."""
    ref, const = ref or reference(), const or flat_constants()
    if study.get("organism", "human") != "human":
        study = {"n": 0, "layers": []}
    study = canonicalize(study)
    systems = ref["systems"]
    people, nested = study["n"], const.get("overlap", 1.0)
    rows: dict[str, list[dict]] = {}
    for layer in study.get("layers", []):            # each question is answered by the best assay for it, so a
        s = next(x for x in systems if x["id"] == layer["system"])    # repeated assay adds nothing and an extra one never hurts
        dkey = _days_key(layer)
        n, days = min(people, layer.get("n", people)), _visit_days_cached(dkey)
        icc = 1.0 if not s["changes"] else const["stability"].get(s["id"], const["stability"]["default"])
        dim = dimensions(s, layer, const["panel"].get(s["id"], const["panel"]["default"]), known_share)
        reversals, quality = calendar(layer)
        if n > 0 and dim > 0 and days:
            rows.setdefault(s["id"], []).append({
                "layer": layer, "q": dim / capacity(s), "dim": dim, "reversals": reversals, "quality": quality,
                "n": n, "dkey": dkey, "days": days, "cohort": layer.get("cohort", ""), "icc": icc,
                "rel": reliability(icc, 1 + (len(_whole_days_cached(dkey)) - 1) * quality), "fixed": not s["changes"]})
    have = [(s, rows[s["id"]]) for s in systems if s["id"] in rows]
    rows = {s["id"]: xs for s, xs in have}
    links = _links(study, have, nested)
    def at(k):
        return _level(study, k, const, ref, have, links, people, nested)
    result = at(level) if level is not None else average([at(x["id"]) for x in ref["levels"]])
    return result | geometry(rows, links, people)


def _level(study, level, const, ref, have, links, people, nested):
    shrink = 2 ** (level - 1)
    tau = {k[4:]: v / shrink for k, v in const.items() if k.startswith("tau_")}
    systems = ref["systems"]
    read = {s["id"]: max(xs, key=lambda x: (x["q"] * credit(x["n"], tau["within"]), len(x["days"])))["q"] for s, xs in have}
    w = {s["id"]: system_weight(s) for s in systems}
    w_all = sum(w[s["id"]] for s in systems)
    w_pairs = sum(w[a["id"]] * w[b["id"]] for a, b in itertools.combinations(systems, 2))
    moving_sys = [s for s in systems if s["changes"]]
    w_moving_pairs = sum(w[a["id"]] * w[b["id"]] for a, b in itertools.combinations(moving_sys, 2))
    episodes = study.get("episodes", [])

    cells = {s["id"]: max(x["q"] * credit(spare(x["n"]) * x["rel"], tau["within"]) for x in xs) for s, xs in have}
    within = sum(w[name] * v for name, v in cells.items()) / w_all
    between = 0.0
    lags = {g["id"]: 0.0 for g in ref["lags"]}
    for (s, xs), (t, ys) in itertools.combinations(have, 2):
        pw = w[s["id"]] * w[t["id"]]
        both = links[s["id"] + "~" + t["id"]]
        if not both:
            continue
        cell = cells[s["id"] + "~" + t["id"]] = {"change": 0.0}
        cell["between"] = max((x["q"] * credit(spare(x["n"]) * x["a"]["rel"] * x["b"]["rel"] * x["kw"] ** 2, tau["between"]) for x in both), default=0.0)
        between += pw * cell["between"]
        if s["changes"] and t["changes"]:
            for g in ref["lags"]:
                tol = min(30.0, max(0.5, 0.25 * g["from"]))
                extra = sum(e["n"] * steps(sorted(set(e["days"])), g["from"], g["to"]) * calendar(e)[1] for e in episodes
                            if s["id"] in e["systems"] and t["id"] in e["systems"])
                def change(x):
                    count = _lag_steps_cached(x["a"]["dkey"], x["b"]["dkey"], tol, g["from"], g["to"])
                    m = shared((x["n"] * count + extra) * x["quality"], x["n"], const["tau_between"])
                    return x["q"] * credit(spare(m), tau["change"])
                v = max(map(change, both))
                cell["change"] += v / len(lags)
                lags[g["id"]] += pw * v
    lags = {k: v / w_moving_pairs for k, v in lags.items()}
    fam = {"within": within, "between": between / w_pairs, "change": sum(lags.values()) / len(lags)}

    design = study.get("design")
    trial = bool(design and design.get("arms"))
    table = {c: {f: 0.0 for f in INTERVENE} for c in CONTRASTS}
    swap = trial and bool(design.get("crossover"))
    varies = const["tau_personal"] ** 2              # people respond differently, so few people say little about the average
    resp_sys = [s for s in systems if s.get("responds", s["changes"])]
    w_resp = sum(w[s["id"]] for s in resp_sys)
    w_resp_pairs = sum(w[a["id"]] * w[b["id"]] for a, b in itertools.combinations(resp_sys, 2))
    drift_mult = DRIFT_SCALE * shrink

    if trial:
        for h in HORIZONS:
            live = []
            for s, xs in have:
                if s.get("responds", s["changes"]):
                    items = []
                    for x in xs:
                        b, a = _samples_cached(x["dkey"], len(design["arms"]) if swap else 1, h)
                        if not x["quality"]:
                            continue
                        v = precision(x["icc"], b, a, swap) / x["quality"]
                        if v < math.inf:
                            own = varies / (varies + v)
                            own11 = varies / (varies + precision(x["icc"], 1, 1, False))
                            items.append(x | {"v": v + varies, "before": b, "after": a,
                                              "own": own, "own_rel": own / own11,
                                              "people": measured(design, x["layer"], x["n"], people)})
                    if items:
                        live.append((s, items))
            for i, (s, xs) in enumerate(live):
                top = {(c, f): 0.0 for c in CONTRASTS for f in ("response", "personal")}
                for x in xs:
                    model = arm_model(design, x["people"])
                    got_r = design_credit(model, tau["effect"], x["v"], False, drift_mult)
                    got_p = design_credit(model, tau["between"], 1.0 / x["own"], True, drift_mult) if x["before"] > 0 else dict.fromkeys(CONTRASTS, 0.0)
                    for c in CONTRASTS:
                        top[c, "response"] = max(top[c, "response"], x["q"] * got_r[c])
                        top[c, "personal"] = max(top[c, "personal"], x["q"] * got_p[c])
                for (c, f), v in top.items():
                    table[c][f] += w[s["id"]] * v / (w_resp * len(HORIZONS))
                for t, ys in live[i + 1:]:
                    pw = w[s["id"]] * w[t["id"]]
                    top_t = dict.fromkeys(CONTRASTS, 0.0)
                    for x, y in itertools.product(xs, ys):
                        if x["cohort"] != y["cohort"]:
                            continue
                        kw = _post_sync_weight_cached(x["dkey"], y["dkey"], h)
                        if kw <= 0:
                            continue
                        both = tuple(had_both(p, r, g["n"], nested) if g["n"] else 0 for p, r, g in zip(x["people"], y["people"], design["arms"]))
                        rel_xy = x["own_rel"] * y["own_rel"] * kw * kw
                        got_t = design_credit(arm_model(design, both), tau["together"], 1.0 / rel_xy, True, drift_mult)
                        for c in CONTRASTS:
                            top_t[c] = max(top_t[c], x["q"] * y["q"] * got_t[c])
                    for c in CONTRASTS:
                        table[c]["together"] += pw * top_t[c] / (w_resp_pairs * len(HORIZONS))
    for f in INTERVENE:
        fam[f] = sum(t[f] for t in table.values()) / len(table)

    repeats = {str(k): sum(w[s["id"]] * kth(xs, k, people) for s, xs in have) / w_all for k in REPEATS}
    observe = per_question(fam, OBSERVE, ref)
    intervene = per_question(fam, INTERVENE, ref) if trial else None
    return {"observe": observe, "intervene": intervene, "whole": (observe + (intervene or 0)) / 2, "families": fam,
            "systems": {s["id"]: read.get(s["id"], 0.0) for s in systems},
            "cells": cells, "contrasts": table, "lags": lags, "person_depth": repeats["1"], "depth_repeats": repeats}


def draw_constants(rng, raw: dict | None = None) -> dict:
    """One plausible set of constants: resample the measured layers behind each value."""
    raw = raw or constants()
    out = {}
    for k, v in raw.items():
        if k.startswith("tau_"):
            m = list(v["measured"].values())
            x = math.sqrt(sum(rng.choice(m) ** 2 for _ in m) / len(m))
            out[k] = x or v["value"] / 4
    stable = [v for k, v in raw["stability"].items() if k != "default"]
    out["stability"] = {**raw["stability"], "default": sorted(rng.choice(stable) for _ in stable)[len(stable) // 2]}
    panels = [raw["panel"][k] for k in raw["panel_curves"]]      # the measured ones; the genome and epigenome are set by rule
    out["panel"] = {**raw["panel"], "default": rng.choice(panels)}
    return out
