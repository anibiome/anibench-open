"""Blind grading. Derive targets from observations, then compare locked predictions by person."""

from collections import defaultdict

from .tasks import (
    ARM,
    CONTROLS,
    COUPLED,
    DYNAMIC,
    FAMILIES,
    SPARSE,
    TARGETS,
    VARIANTS,
    forecast,
    freeze,
    number,
    protocol,
    require,
    unsupported,
    verify_lock,
)

__all__ = ["freeze", "protocol", "grade", "score_track", "equilibrium", "arm_contrast"]


def mean(values):
    total = 0.0
    for x in values:
        total += x
    return total / len(values)


def quantile(values, q):
    a = sorted(values)
    i = q * (len(a) - 1)
    j = int(i)
    return a[j] + (a[min(j + 1, len(a) - 1)] - a[j]) * (i - j)


def resamples(n, draws, seed=1):
    require(type(draws) is int and draws > 0 and n > 0, "Invalid bootstrap size")
    for _ in range(draws):
        sample = []
        for _ in range(n):
            seed = (1664525 * seed + 1013904223) % 2**32
            sample.append(seed * n // 2**32)
        yield sample


def interval_score(y, lo, hi):
    return hi - lo + 20 * max(lo - y, y - hi, 0)


def equilibrium(band, visits):
    """Absolute distance to a personal band. A crossing and a return are distinct."""
    lo, hi = band
    require(lo < hi, "Invalid personal band")
    side, streak, returned, over = 0, 0, None, False
    peak = 0
    below = above = False
    for i, v in enumerate(visits):
        t, y = v["time"], v["value"]
        require(number(t) and number(y) and (not i or visits[i - 1]["time"] < t), "Invalid visit order")
        direction = int(y > hi) - int(y < lo)
        peak = max(peak, lo - y, y - hi)
        below |= direction < 0
        above |= direction > 0
        if direction:
            side = side or direction
            over |= direction != side
            streak = 0
        elif side:
            streak += 1
            if streak == 2 and returned is None:
                returned = t
    return {
        "below": int(below),
        "above": int(above),
        "peak": peak,
        "overshoot": int(over),
        "return": int(returned is not None),
        "return_time": returned,
    }


def observed(case, data):
    """A missing measurement is never filled from a forecast."""
    f, t, end = case["family"], case["cutoff"], case["cutoff"] + case["horizon"]
    if not data:
        return None
    require(isinstance(data, dict), "Invalid observation")
    if f == DYNAMIC:
        vs = data.get("visits", [])
        if len(vs) < 2 or not all(number(v.get("value")) and number(v.get("time")) for v in vs):
            return None
        require(all(t < v["time"] <= end for v in vs), "Outside forecast window")
        if not all(number(vs[-1].get(k)) for k in ("function", "cost")):
            return None
        target = equilibrium(case["band"], vs)
        return {**target, "function": vs[-1]["function"], "cost": vs[-1]["cost"]}
    if f == COUPLED:
        if not all(number(data.get(k)) for k in ("source_change", "receiver_change", "source_time", "receiver_time")):
            return None
        a, b = data["source_change"], data["receiver_change"]
        require(
            t < data["source_time"] < data["receiver_time"] <= end
            and abs(data["receiver_time"] - data["source_time"] - case["lag"]) < 1e-9,
            "Invalid receiving lag",
        )
        return dict(source=int(a > 0), receiver=int(b > 0), joint=int(a > 0 and b > 0), reversal=int(a * b < 0))
    if not number(data.get("value")) or not number(data.get("time")):
        return None
    if f == ARM:
        if data.get("arm") not in TARGETS[ARM]:
            return None
        require(set(data) == {"arm", "value", "time"}, "Only factual arm outcomes are allowed")
        t = case["assignment"]
    require(t < data["time"] <= end, "Outside forecast window")
    return data


def bounds(point, boot):
    return dict(point=point, lower_95=quantile(boot, 0.025), upper_95=quantile(boot, 0.975))


def loss(y, p, kind):
    if kind == "brier":
        require(y in (0, 1) and number(p) and 0 <= p <= 1, "Invalid event")
        return {"brier": (p - y) * (p - y), "bias": p - y}
    lo, point, hi = p
    require(all(number(x) for x in (y, lo, point, hi)) and lo <= point <= hi, "Invalid interval")
    return {
        "mse": (point - y) * (point - y),
        "bias": point - y,
        "winkler": interval_score(y, lo, hi),
        "coverage": int(lo <= y <= hi),
    }


def score_track(rows, kind, controls, draws=2000, indices=None):
    """Each row supplies person, observed y, forecast, confidence and baseline forecasts."""
    require(kind in ("mse", "brier") and controls and len(set(controls)) == len(controls), "Missing loss or controls")
    by = defaultdict(list)
    for r in rows:
        by[r["person"]].append(r)
    n = len(by)
    if n < 2:
        return unsupported("Need at least two held-out people", n)
    metrics, confidence, base = [], [], {k: [] for k in controls}
    for person in sorted(by):
        group = by[person]
        scores = [loss(r["y"], r["forecast"], kind) for r in group]
        metrics.append({k: mean([s[k] for s in scores]) for k in scores[0]})
        confidence.append(mean([r["confidence"] for r in group]))
        for k in controls:
            if any(k not in r["baselines"] for r in group):
                return unsupported("Missing control " + k, n)
            base[k].append(mean([loss(r["y"], r["baselines"][k], kind)[kind] for r in group]))
    result = {k: mean([m[k] for m in metrics]) for k in metrics[0]}
    count = (4 * n + 4) // 5
    selected = sorted(range(n), key=lambda i: -confidence[i])[:count]
    delta = {k: [v - m[kind] for v, m in zip(values, metrics)] for k, values in base.items()}
    boot = {k: [] for k in controls}
    for sample in resamples(n, draws) if indices is None else indices:
        require(len(sample) == n and all(type(i) is int and 0 <= i < n for i in sample), "Invalid bootstrap indices")
        for k in controls:
            boot[k].append(mean([delta[k][i] for i in sample]))
    require(all(boot.values()), "Empty bootstrap")
    ci = {k: dict(loss=mean(base[k]), **bounds(mean(delta[k]), boot[k])) for k in controls}
    failed = [k for k in controls if ci[k]["lower_95"] <= 0]
    return dict(
        status="FAIL" if failed else "PASS",
        people=n,
        rows=len(rows),
        metrics=result,
        controls=ci,
        failed_against=failed,
        selective_risk=mean([metrics[i][kind] for i in selected]),
        selective_coverage=count / n,
    )


def arm_contrast(rows, draws=2000):
    """Stratified paired bootstrap of randomized arm means. Exactly one assignment per person."""
    arms = [[r for r in rows if r["arm"] == a] for a in ("control", "active")]
    require(len({r["person"] for r in rows}) == len(rows), "Duplicate assignment")
    if min(map(len, arms)) < 2:
        return unsupported("Need two people per arm", len(rows))

    def differences(groups):
        all_rows = groups[0] + groups[1]
        actual = mean([r["y"] for r in groups[1]]) - mean([r["y"] for r in groups[0]])

        def contrast(k):
            ps = [r["forecast"] if k == "candidate" else r["baselines"][k] for r in all_rows]
            return mean([p["active"][1] - p["control"][1] for p in ps])

        predicted = contrast("candidate")
        err = (predicted - actual) * (predicted - actual)
        return {
            "observed": actual,
            "forecast": predicted,
            "error": predicted - actual,
            **{k: (contrast(k) - actual) * (contrast(k) - actual) - err for k in CONTROLS[ARM]},
        }

    point = differences(arms)
    samples = [resamples(len(a), draws, i + 1) for i, a in enumerate(arms)]
    boot = [differences([[a[i] for i in sample] for a, sample in zip(arms, pair)]) for pair in zip(*samples)]
    stats = {k: bounds(v, [r[k] for r in boot]) for k, v in point.items()}
    failed = [k for k in CONTROLS[ARM] if stats[k]["lower_95"] <= 0]
    return dict(
        status="FAIL" if failed else "PASS", arm_sizes=list(map(len, arms)), estimates=stats, failed_against=failed
    )


def verdict(parts):
    statuses = {x["status"] for x in parts}
    return "FAIL" if "FAIL" in statuses else "PASS" if statuses == {"PASS"} else "UNSUPPORTED"


def grade(lock, key, draws=2000):
    prepared = verify_lock(lock)
    require(
        isinstance(key, dict) and set(key) == {"commitment", "rows"} and key["commitment"] == lock["sha256"],
        "Wrong pre-reveal commitment",
    )
    require(isinstance(key["rows"], list), "Expected key rows")
    held, tracks, reasons, denominators = {}, defaultdict(list), {}, defaultdict(set)
    expected = {r["case"]["id"] for r in prepared if r["case"].get("variant", "original") in ("original", "subset")}
    for row in key["rows"]:
        require(
            isinstance(row, dict)
            and set(row) == {"id", "outcome", "baselines"}
            and row["id"] in expected
            and row["id"] not in held,
            "Unknown or duplicate key row",
        )
        held[row["id"]] = row
    for r in prepared:
        c = r["case"]
        f, person = c["family"], c["person"]
        denominators[f].add(person)
        if r["missing"]:
            reasons[f] = r["missing"]
            continue
        if f in VARIANTS and c["variant"] not in ("original", "subset"):
            continue
        h = held.get(c["id"])
        y = observed(c, h["outcome"]) if h else None
        if y is None:
            reasons[f] = "Missing outcome, resource, timing or allocation"
            continue
        if not isinstance(h["baselines"], dict) or not set(CONTROLS[f]) <= h["baselines"].keys():
            reasons[f] = "Missing required baseline"
            continue
        base = {k: forecast(f, h["baselines"][k]) for k in CONTROLS[f]}
        if f == ARM:
            require(base["no_effect"]["active"][1] == base["no_effect"]["control"][1], "Invalid no-effect control")
        tracks[f].append(
            dict(person=person, case=c, y=y, forecast=r["prediction"], confidence=r["confidence"], baselines=base)
        )
    families = {}
    for f in FAMILIES:
        n, rows = len(denominators[f]), tracks[f]
        if f in reasons or not rows:
            families[f] = unsupported(reasons.get(f, "No eligible cases"), n)
            continue
        results = {}
        for target, kind in TARGETS[f].items():
            for variant in ("original", "subset") if f == SPARSE else ("original",):
                group = [
                    r
                    for r in rows
                    if r["case"].get("variant", "original") == variant and (f != ARM or r["y"]["arm"] == target)
                ]
                if f == SPARSE:
                    other = {r["case"]["group"]: r["y"] for r in rows if r["case"]["variant"] != variant}
                    require(all(r["y"] == other[r["case"]["group"]] for r in group), "Subset targets differ")
                data = [
                    dict(
                        person=r["person"],
                        y=r["y"]["value" if f == ARM else target],
                        confidence=r["confidence"],
                        forecast=r["forecast"][target],
                        baselines={k: v[target] for k, v in r["baselines"].items()},
                    )
                    for r in group
                ]
                results[variant if f == SPARSE else target] = score_track(data, kind, CONTROLS[f], draws)
        if f == ARM:
            results["contrast"] = arm_contrast([dict(r, arm=r["y"]["arm"], y=r["y"]["value"]) for r in rows], draws)
        families[f] = dict(status=verdict(results.values()), denominator=n, tracks=results)
    return dict(status=verdict(families.values()), families=families, draws=draws, commitment=lock["sha256"])
