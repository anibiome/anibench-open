"""Plan a study: what one change would teach the most, and a first draft from a registry record."""
from __future__ import annotations

import copy
import math
import re

from .canonical import canonicalize
from .engine import constants, reference, score, visit_days, whole_days
from .geometry import calendar
from .studies import INERT


def main_schedule(study: dict) -> list[float]:
    """The visit schedule of the best-sampled system that is not measured daily."""
    days = [visit_days(x) for x in study.get("layers", [])]
    clinic = [d for d in days if len(d) <= 24]
    return max(clinic or [[0]], key=len)


def options(study: dict, ref: dict | None = None) -> list[tuple[str, dict]]:
    """Every single change we try, as (name, changed study)."""
    ref = ref or reference()
    n, days, out = study["n"], main_schedule(study), []
    have = {x["system"] for x in study.get("layers", [])}

    def changed(**new):
        out = {**copy.deepcopy(study), **new}
        if "design" in new:                          # new groups: the note on which old arms had an assay no longer fits
            for x in out.get("layers", []):
                x.pop("arms", None)
        return out

    for s in ref["systems"]:
        if s["id"] not in have:
            if s["id"] in ("daily", "appearance") and days[-1] >= 100001:
                continue
            when = [0] if not s["changes"] else ({"every": 1, "for": max(7, days[-1])} if s["id"] in ("daily", "appearance") else days)
            layer = {"system": s["id"], "assay": s["standard"]["assay"], "features": s["standard"]["features"], "n": n, "days": when}
            out.append((f"Add {s['standard']['assay']}", changed(layers=study.get("layers", []) + [layer])))
    double = changed(n=2 * n)
    for x in double.get("layers", []):
        x["n"] = 2 * x.get("n", n)
    for e in double.get("episodes", []):
        e["n"] *= 2
    for a in double.get("design", {}).get("arms", []):
        a["n"] *= 2
    if 2 * n < 2**53:
        out.append(("Double the number of people", double))
    if len(days) == 1:
        follow = changed()
        for x in follow.get("layers", []):
            if x["system"] != "genome" and len(visit_days(x)) == 1:
                x["days"] = sorted({*visit_days(x), days[0] + 28})
        out.append(("Repeat dynamic panels together after 28 days", follow))
    if len(days) < 13:
        monthly = changed()
        moving = {s["id"] for s in ref["systems"] if s["changes"]}
        for x in monthly.get("layers", []):
            if x["system"] in moving and len(visit_days(x)) < 13 and not calendar(x)[0]:
                x["days"] = sorted(set(visit_days(x)) | {30 * i for i in range(13)})
        out.append(("Add monthly visits for a year", monthly))
    arms = study.get("design", {}).get("arms", [])
    if not arms and n >= 2:
        out.append(("Randomise half to one intervention", changed(design={"randomised": True, "arms": [{"n": (n + 1) // 2, "gives": ["A"]}, {"n": n // 2, "gives": []}]})))
    if n >= 4:
        quarter = [{"n": n // 4 + (i < n % 4), "gives": g} for i, g in enumerate(([], ["A"], ["B"], ["A", "B"]))]
        out.append(("Test two interventions in a factorial", changed(design={"randomised": True, "arms": quarter})))
        if n >= 5 and not any(a.get("adaptive") for a in arms):
            fifth = [{"n": n // 5 + (i < n % 5), "gives": a["gives"]} for i, a in enumerate(quarter)] + [{"n": n // 5, "gives": ["A", "B"], "adaptive": True}]
            out.append(("Factorial plus a personalised group", changed(design={"randomised": True, "arms": fifth})))
    return out


def resources(study: dict, units: dict | None = None) -> tuple[float, float]:
    """Total marginal assay USD and active participant minutes, per distinct collection day."""
    units = units or constants()["assay_units"]
    usd = minutes = 0
    seen = {}
    for x in canonicalize(study)["layers"]:
        days = set(whole_days(visit_days(x)))
        n = x.get("n", study["n"])
        key = (x["system"], x.get("assay", ""), x.get("cohort", ""), tuple(sorted(x.get("arms", []))), n, x.get("period_id"), tuple(x.get("analytes", [])))
        prior = seen.setdefault(key, set())
        days -= prior
        prior.update(days)
        unit = units[x["system"]]
        count = n * len(days)
        usd += count * unit["usd"]
        minutes += count * unit["minutes"]
    return usd, minutes


def improve(study: dict, level: int | None = None, units: dict | None = None) -> list[dict]:
    """Rank positive, priced improvements by the geometric mean of both VOI rates."""
    now = score(study, level)
    units = units or constants()["assay_units"]
    base_cost, base_minutes = resources(study, units)
    rows = []
    for name, new in options(study):
        s = score(new, level)
        cost, minutes = resources(new, units)
        cost, hours = cost - base_cost, (minutes - base_minutes) / 60
        gain = s["whole"] - now["whole"]
        cash = gain * 1000 / cost if cost > 0 else None
        time = gain / hours if hours > 0 else None
        efficiency = math.sqrt(cash * time) if gain > 0 and cash and time else 0.0
        rows.append({"change": name, "whole": s["whole"], "gain": gain, "observe": s["observe"], "intervene": s["intervene"],
                     "wxd": s["wxd"], "coherence": s["coherence"], "cost_usd": cost, "participant_hours": hours,
                     "voi_per_1k": cash, "voi_per_hour": time, "efficiency": efficiency})
    return sorted(rows, key=lambda r: (-r["efficiency"], -r["gain"], r["change"]))


UNIT = {"day": 1, "week": 7, "month": 30.4, "year": 365}


def road(study: dict, steps: int = 5, level: int | None = None) -> dict:
    """The best change, then the best change after that, and so on. Each change is used once.

    ``alone`` adds up what each change would give by itself. ``together`` is what they give in one study.
    If together is larger, the changes compound.
    """
    start, now, path = score(study, level)["whole"], study, []
    for _ in range(steps):
        used = {p["change"] for p in path}
        best = next((o for o in improve(now, level) if o["change"] not in used and o["gain"] > 5e-5), None)
        if not best or best["gain"] <= 5e-5:
            break
        now = dict(options(now))[best["change"]]
        path.append({"change": best["change"], "gain": best["gain"], "score": best["whole"]})
    single = {o["change"]: o["gain"] for o in improve(study, level)}
    alone = sum(single.get(p["change"], 0) for p in path)
    return {"path": path, "study": now, "alone": alone, "together": score(now, level)["whole"] - start}


def share_out(total: int, sizes: list[float]) -> list[int]:
    """Whole people per group, in proportion. One more person never takes anyone out of a group."""
    everyone = sum(sizes)
    if not everyone:
        return [0] * len(sizes)
    out = [max(0, math.floor(total * x / everyone) - len(sizes)) for x in sizes]
    while sum(out) < total:                          # the next person goes to the group furthest below its share
        i = max(range(len(sizes)), key=lambda j: sizes[j] / (2 * out[j] + 1))
        out[i] += 1
    return out


def resize(study: dict, n: int, compare: str | None = None) -> dict:
    """The same study with ``n`` different people, each measured the same way.

    ``compare`` changes the comparison: "half" sends a random half to carry on as before and spreads the
    other half over the study's treatment groups. "switch" has everyone go through every treatment, and
    once through no treatment, in random order.
    """
    new, k = copy.deepcopy(study), n / study["n"]
    whole = lambda x: math.floor(x * k + 0.5)
    for x in new.get("layers", []):
        x["n"] = min(n, whole(x.get("n", study["n"])))
    for e in new.get("episodes", []):
        e["n"] = whole(e["n"])
    design = new.get("design", {})
    arms = design.get("arms", [])
    sizes = [a["n"] for a in arms]
    for a, size in zip(arms, [whole(x) for x in sizes] if design.get("crossover") else share_out(whole(sum(sizes)), sizes)):
        a["n"] = size
    if not compare:
        for layer in new.get("layers", []):
            if "arms" in layer:
                layer["n"] = min(layer["n"], sum(arms[int(i) - 1]["n"] for i in layer["arms"]))
    new["n"] = n
    if compare:
        for x in new.get("layers", []):
            x.pop("arms", None)
        treated = [a for a in copy.deepcopy(study.get("design", {}).get("arms", [])) if a["gives"] or a.get("adaptive")] or [{"n": 1, "gives": ["A"]}]
        sizes = share_out(n, [a["n"] for a in treated] + [sum(a["n"] for a in treated)]) if compare == "half" else [n] * (len(treated) + 1)
        new["design"] = {"randomised": True, "arms": [{**a, "n": size} for a, size in zip(treated + [{"gives": []}], sizes)]}
        if compare == "switch":                      # every treatment gets its own period, as long as the study was
            new["design"]["crossover"] = True
            k = len(new["design"]["arms"])
            span = max((max(visit_days(x)) for x in new.get("layers", [])), default=0)
            for x in new.get("layers", []):
                d = x.get("days", [0])
                x["days"] = {**d, "for": d["for"] * k} if isinstance(d, dict) else sorted(set(d) | {span * j + v for j in range(k) for v in d if v > 0})
    return new


def group_sizes(record: dict, labels: list[str], n: int | None) -> tuple[list, bool]:
    """People per group: as reported in the posted results, else split evenly in whole people."""
    flow = record.get("resultsSection", {}).get("participantFlowModule", {})
    titles = {g["id"]: g.get("title", "").strip().lower() for g in flow.get("groups", [])}
    started: dict[str, int] = {}
    for period in flow.get("periods", [])[:1]:
        for m in period.get("milestones", []):
            if m.get("type") == "STARTED":
                started = {titles.get(a["groupId"], ""): int(a["numSubjects"]) for a in m.get("achievements", []) if str(a.get("numSubjects", "")).isascii() and str(a.get("numSubjects", "")).isdigit()}
    found = [started.get(x.strip().lower()) for x in labels]
    if n and found and None not in found and len(set(labels)) == len(labels) and sum(found) <= n:
        return found, True
    return [n // len(labels) + (i < n % len(labels)) if n else None for i in range(len(labels))], False


def draft(record: dict, ref: dict | None = None) -> dict:
    """First draft of a study card from a ClinicalTrials.gov v2 record. A person must check it.

    A registry lists outcomes, not assays, so layers are guesses from words. Nothing is invented for
    a missing enrolment: ``n`` stays None and the study cannot be scored until someone fills it in.
    """
    ref = ref or reference()
    p = record["protocolSection"]
    design = p.get("designModule", {})
    n = design.get("enrollmentInfo", {}).get("count") or None
    outcomes = [o for k in ("primaryOutcomes", "secondaryOutcomes", "otherOutcomes") for o in p.get("outcomesModule", {}).get(k, [])]

    def when(found: list[dict]) -> list[float]:
        days = {0.0}
        for o in found:
            t = o.get("timeFrame", "").lower()
            for a, u in re.findall(r"(\d+(?:\.\d+)?)[ -]*(day|week|month|year)", t):
                days.add(math.floor(float(a) * UNIT[u] * 10 + .5) / 10)
            for u, a in re.findall(r"(day|week|month|year)s? (\d+(?:\.\d+)?)", t):
                days.add(math.floor(float(a) * UNIT[u] * 10 + .5) / 10)
        return sorted(days)

    layers = []
    for s in ref["systems"]:                         # a system gets the visits of its own outcomes, not everyone's
        found = [o for o in outcomes if re.search(s["registry"]["terms"], (o.get("measure", "") + " " + o.get("description", "")).lower())]
        if found:
            layers.append({"system": s["id"], "assay": "Named in the registry outcomes", "features": s["registry"]["features"], "n": n,
                           "days": when(found) if s["changes"] else [0], "evidence": "estimate"})
    groups = p.get("armsInterventionsModule", {}).get("armGroups", [])
    sizes, reported = group_sizes(record, [g.get("label", "") for g in groups], n)
    arms = []
    for g, size in zip(groups, sizes):
        names = [x.split(": ", 1)[-1].strip().lower() for x in g.get("interventionNames", [])]
        inert = g.get("type") in ("PLACEBO_COMPARATOR", "SHAM_COMPARATOR", "NO_INTERVENTION")
        arms.append({"n": size, "gives": [] if inert else sorted({x for x in names if not INERT.search(x)})})
    info = design.get("designInfo", {})
    card = {"id": p["identificationModule"]["nctId"].lower(), "name": p["identificationModule"]["briefTitle"], "short": p["identificationModule"]["nctId"],
            "status": "draft", "group": "draft", "organism": "human", "n": n, "url": "https://clinicaltrials.gov/study/" + p["identificationModule"]["nctId"],
            "summary": "Drafted from the registry. Check every line before using the score.", "layers": layers}
    if design.get("studyType") == "INTERVENTIONAL" and arms:
        card["design"] = {"randomised": info.get("allocation") == "RANDOMIZED", "arms": arms, **({"crossover": True} if info.get("interventionModel") == "CROSSOVER" else {})}
        if n and len(arms) > 1 and not reported:
            card["notes"] = "The registry does not give group sizes. Equal groups are assumed. Correct them if the split was different."
    return card


def synchronize(study, ref=None):
    """Align panels with equal visit counts, retaining reversed and unlinked schedules."""
    moving = {s["id"] for s in (ref or reference())["systems"] if s["changes"]}
    result = copy.deepcopy(study)
    groups = {}
    for x in result["layers"]:
        if x["system"] not in moving or calendar(x) != (0, 1):
            continue
        d = visit_days(x)
        if len(d) <= 24:
            groups.setdefault((x.get("cohort", ""), len(d)), []).append((x, d))
    changed = False
    for rows in groups.values():
        if len({x["system"] for x, _ in rows}) < 2:
            continue
        days = [d for _, d in rows]
        anchor = min(days, key=lambda d: (-days.count(d), d))
        for x, d in rows:
            if d != anchor and len(whole_days(d)) == len(whole_days(anchor)):
                x["days"] = anchor
                changed = True
    return result if changed else None


def plan(study, *, budget_usd=None, max_hours=None, steps=1, level=None, units=None, arm_prices=None):
    """Pareto frontier of cumulative design gain, assay spend and active hours."""
    if type(steps) is not int or steps not in (1, 2):
        raise ValueError("steps must be 1 or 2")
    valid = lambda n: type(n) in (int, float) and math.isfinite(n) and n >= 0
    if any(v is not None and not valid(v) for v in (budget_usd, max_hours)):
        raise ValueError("Caps must be finite and nonnegative")
    prices = constants()["assay_units"] if units is None else units
    arm_prices = arm_prices or {}
    start = canonicalize(study)
    initial = score(start, level)
    missing, rows = set(), {}

    def priced(card):
        return all(all(valid(prices.get(x["system"], {}).get(k)) for k in ("usd", "minutes")) for x in card["layers"])

    def walk(card, path, extra, minutes):
        choices = options(card)
        aligned = synchronize(card)
        if aligned:
            choices.append(("Synchronize existing panels", aligned))
        for name, candidate in choices:
            if name in path:
                continue
            add, burden = extra, minutes
            if candidate.get("design") != card.get("design") and candidate["n"] == card["n"]:
                if card.get("design"):
                    continue  # preserve existing allocations
                p = arm_prices.get(name, {})
                if not all(valid(p.get(k)) for k in ("usd", "minutes")):
                    missing.add(name)
                    continue
                add, burden = add + p["usd"], burden + p["minutes"]
            if not priced(candidate):
                missing.add(name)
                continue
            cost, active = resources(candidate, prices)
            cost, hours = cost - base + add, (active - base_time + burden) / 60
            if not valid(cost) or not valid(hours) or (budget_usd is not None and cost > budget_usd) or (max_hours is not None and hours > max_hours):
                continue
            actions = path + [name]
            result = score(candidate, level)
            gain = result["whole"] - initial["whole"]
            if gain > 0:
                row = dict(actions=actions, gain=gain, whole=result["whole"], cost_usd=cost, participant_hours=hours,
                           bridge=result["bridge"], supported_pairs=result["supported_pairs"],
                           voi_per_1k=gain*1000/cost if cost else None, voi_per_hour=gain/hours if hours else None)
                rows.setdefault((cost, hours, gain), row)
            if len(actions) < steps:
                walk(candidate, actions, add, burden)

    if priced(start):
        base, base_time = resources(start, prices)
        walk(start, [], 0, 0)
    else:
        missing.add("Existing panels")
    frontier = []
    for cost, hours, gain in sorted(rows, key=lambda k: (-k[2], k[0], k[1])):
        if not any(r["cost_usd"] <= cost and r["participant_hours"] <= hours for r in frontier):
            frontier.append(rows[cost, hours, gain])
    return {"plans": frontier, "unpriced": sorted(missing),
            "reason": None if frontier else "No priced positive-gain plan meets both caps."}
