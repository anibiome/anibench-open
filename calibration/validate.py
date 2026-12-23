"""Does the score follow what small real studies recover?

We split the people of a public dataset in two halves. The first half is the reference: what "the truth" looks like.
From the second half we draw many smaller studies, with fewer people, systems, features or visits, and ask how much
of the reference each one recovers in people it never saw. Then we compare that with the AniBench score of the design.

Limits, on purpose in the same file:
- AniBench's constants were measured on these two datasets, so this checks that the score behaves, not that it predicts discoveries.
- A trivial formula (systems x log of people x root of the panel share) is scored beside AniBench.
- Change over time is reported apart, with how well the two halves agree about it. Linked responses are not tested.

    python calibration/validate.py --data private/calibration --out src/anibench/data
"""
from __future__ import annotations

import argparse
import itertools
import json
import math
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "calibration")]
from calibrate import BLOCKS, load  # noqa: E402

from anibench.engine import per_question, reference, score, system_weight  # noqa: E402

warnings.filterwarnings("ignore")
SEED, SPLITS, WIDE = 20261222, 60, 60
ORDER = ["clinical", "cytokines", "proteins", "metabolites", "gut", "rna"]
LAYERS = [("proteomics", "proteome"), ("metabolomics", "metabolome"), ("glycomics", "glycome"), ("cytomics", "immune")]


def corr(a, b):
    a, b = a - a.mean(0), b - b.mean(0)
    da, db = np.sqrt((a ** 2).sum(0)), np.sqrt((b ** 2).sum(0))
    return (a.T @ b) / (np.where(da > 0, da, 1)[:, None] * np.where(db > 0, db, 1)[None])


def agree(found, truth):
    """Share of the reference pattern that a study recovers. A feature it did not measure counts as zero."""
    if found.std() < 1e-12 or truth.std() < 1e-12:
        return 0.0
    return max(0.0, float(np.corrcoef(found, truth)[0, 1])) ** 2


def trivial(r, all_features=WIDE):
    return r["systems"] * math.log(r["people"]) * min(1, (r["features"] or all_features) / all_features) ** .5


def summary(rows, name, rng):
    a, e, t = (np.array([r[k] for r in rows]) for k in ("score", "recovered", "trivial"))
    boot = [rng.integers(0, len(rows), len(rows)) for _ in range(2000)]
    lo, hi = np.quantile([spearmanr(a[i], e[i])[0] for i in boot], [.05, .95])
    return {"dataset": name, "designs_tested": len(rows), "rho": round(float(spearmanr(a, e)[0]), 2), "rho_low": round(float(lo), 2), "rho_high": round(float(hi), 2),
            "rho_trivial": round(float(spearmanr(t, e)[0]), 2), "designs": [{k: v for k, v in r.items()} for r in rows]}


def observe(data, rng):
    z = {b: load(data / "ipop", b, rng) for b in ORDER}
    seen = z[ORDER[0]].index
    for b in ORDER:
        seen = seen.intersection(z[b].index)
    seen = seen.sort_values()
    full = {b: z[b].shape[1] for b in ORDER}
    x = {b: z[b].loc[seen].fillna(0).iloc[:, np.sort(rng.choice(z[b].shape[1], min(WIDE, z[b].shape[1]), replace=False))].values for b in ORDER}
    who = seen.get_level_values("p").values
    rows_of = {q: np.flatnonzero(who == q) for q in pd.unique(who)}
    people = np.array(list(rows_of))
    day = pd.to_datetime(seen.get_level_values("t")).values
    gap = int(np.median(np.concatenate([np.diff(day[i]).astype("timedelta64[D]").astype(int) for i in rows_of.values() if len(i) > 1])))
    half = len(people) // 2
    mean = lambda b, ps, v=None: np.stack([x[b][rows_of[q][:v]].mean(0) for q in ps])                                     # noqa: E731
    step = lambda b, ps: np.concatenate([np.diff(x[b][rows_of[q]], axis=0) for q in ps if len(rows_of[q]) > 1])           # noqa: E731
    pairs = list(itertools.combinations(ORDER, 2))
    off = {b: ~np.eye(x[b].shape[1], dtype=bool) for b in ORDER}

    plan = [(n, 6, None, None, True) for n in (8, 12, 18, 25, 33, half)] + [(half, s, None, None, True) for s in range(1, 6)]
    plan += [(20, s, None, None, True) for s in range(2, 7)] + [(n, 6, f, None, True) for n in (half, 20) for f in (3, 10, 25)]
    plan += [(half, 6, None, v, True) for v in (1, 2, 4)] + [(n, 6, None, None, False) for n in (12, 25, half)] + [(12, 2, 5, 1, True), (30, 4, 10, 1, True)]
    ref_data = reference()
    sw = {b: system_weight(next(s for s in ref_data["systems"] if s["id"] == BLOCKS[b])) for b in ORDER}
    sw_all = sum(sw.values())
    sw_pairs = sum(sw[a] * sw[b] for a, b in pairs)
    got, got_b = np.zeros((len(plan), SPLITS)), np.zeros((len(plan), SPLITS))
    visits, halves = np.zeros(len(plan)), []
    for k in range(SPLITS):
        mix = rng.permutation(people)
        ref, pool = mix[half:], mix[:half]
        rm = {b: mean(b, ref) for b in ORDER}
        truth = {**{b: corr(rm[b], rm[b])[off[b]] for b in ORDER}, **{(a, b): corr(rm[a], rm[b]).ravel() for a, b in pairs}}
        halves.append(np.mean([agree(corr(step(a, pool), step(b, pool)).ravel(), corr(step(a, ref), step(b, ref)).ravel()) for a, b in pairs]))
        perm_b = list(rng.permutation(ORDER))
        for d, (n, s, f, v, linked) in enumerate(plan):
            ps, use, m = pool[:n], perm_b[:s], {}
            visits[d] += np.mean([len(rows_of[q][:v]) for q in ps]) / SPLITS
            for b in use:
                m[b] = mean(b, ps if linked else rng.permutation(ps), v)
                if f and f < m[b].shape[1]:
                    m[b][:, rng.permutation(m[b].shape[1])[f:]] = 0
            w = sum(sw[b] * (agree(corr(m[b], m[b])[off[b]], truth[b]) if b in m else 0) for b in ORDER) / sw_all
            c = sum(sw[a] * sw[b] * (agree(corr(m[a], m[b]).ravel(), truth[a, b]) if a in m and b in m else 0) for a, b in pairs) / sw_pairs
            got[d, k] = (len(ORDER) * w + len(pairs) * c) / (len(ORDER) + len(pairs))
            got_b[d, k] = c
    out = []
    for d, (n, s, f, v, linked) in enumerate(plan):
        days = [gap * i for i in range(max(1, round(visits[d])))]
        subsets = list(itertools.combinations(ORDER, s))
        fams = [score({"id": "v", "n": n, "layers": [{"system": BLOCKS[b], "features": min(full[b], f or full[b]), "n": n, "days": days, **({} if linked else {"cohort": b})} for b in sub]})["families"] for sub in subsets]
        fam = {k: float(np.mean([fm[k] for fm in fams])) for k in fams[0]}
        r = {"people": int(n), "systems": s, "features": f, "visits": len(days), "linked": linked}
        out.append(r | {"score": round(100 * per_question(fam, ("within", "between"), reference()), 3),
                        "between_score": round(100 * fam["between"], 4), "recovered": round(100 * got[d].mean(), 2),
                        "recovered_between": round(100 * got_b[d].mean(), 3), "trivial": round(trivial(r), 3)})
    # Matched-cost designs (fixed N=half, 6 systems, full features) where trivial is constant (blind to linkage and visits)
    matched = [r for r in out if r["people"] == half and r["systems"] == 6 and r["features"] is None]
    matched_rho = round(float(spearmanr([r["between_score"] for r in matched], [r["recovered_between"] for r in matched])[0]), 2)
    unlinked_b = next(r["recovered_between"] for r in matched if not r["linked"])
    linked_max_b = max(r["recovered_between"] for r in matched if r["linked"])
    return summary(out, "iPOP seasonal release", rng) | {
        "people_reference": len(people) - half, "people_tested": half,
        "change_agreement_between_halves": round(float(np.mean(halves)), 4),
        "matched_between_rho": matched_rho,
        "matched_linkage_gain": round(float(linked_max_b / max(unlinked_b, 1e-6)), 1),
        "matched_designs": len(matched),
    }


def intervene(data, rng):
    group = pd.read_csv(data / "tpe" / "groups.csv").set_index("patient").group
    x = {}
    for name, _ in LAYERS:
        base, diff = (pd.read_csv(data / "tpe" / f"{name}_{s}.csv").set_index("feature").T for s in ("baseline", "difference"))
        base, diff = (t.loc[:, ~t.columns.duplicated()] for t in (base, diff))
        ok = (base.std() > 0) & (diff.notna().mean() > .8)
        x[name] = (diff.loc[:, ok] / base.loc[:, ok].std()).clip(-6, 6).fillna(0)
    here = set.intersection(*(set(v.index) for v in x.values()))
    arm = {a: [q for q in group.index[group == a] if q in here] for a in group.dropna().unique()}
    active = sorted(a for a in arm if a != "Sham")
    plan = [(n, 4, None, True) for n in (2, 3, 4, 5)] + [(5, s, None, True) for s in (1, 2, 3)] + [(n, 4, f, True) for n in (3, 5) for f in (3, 10, 25)]
    plan += [(n, 4, None, False) for n in (2, 3, 5)] + [(5, s, None, False) for s in (1, 2)] + [(3, 2, 5, True)]
    ref_data = reference()
    lw = [system_weight(next(s for s in ref_data["systems"] if s["id"] == sys_id)) for _, sys_id in LAYERS]
    lw_sum = sum(lw)
    got = np.zeros((len(plan), SPLITS * len(active)))
    for k, (_, a) in enumerate(itertools.product(range(SPLITS), active)):
        t, s = rng.permutation(arm[a]), rng.permutation(arm["Sham"])
        truth = {name: (x[name].loc[t[5:]].mean() - x[name].loc[s[5:]].mean()).values for name, _ in LAYERS}
        perm_i = rng.permutation(len(LAYERS))
        for d, (n, many, f, fair) in enumerate(plan):
            chosen = set(perm_i[:many])
            v = []
            for i, (name, _) in enumerate(LAYERS):
                e = x[name].loc[t[:n]].mean().values - (x[name].loc[s[:n]].mean().values if fair else 0)
                if f and f < len(e):
                    e[rng.permutation(len(e))[f:]] = 0
                v.append(lw[i] * (agree(e, truth[name]) if i in chosen else 0))
            got[d, k] = sum(v) / lw_sum
    out = []
    for d, (n, many, f, fair) in enumerate(plan):
        total = 2 * n if fair else n
        subsets = list(itertools.combinations(LAYERS, many))
        sc = float(np.mean([score({"id": "v", "n": total, "design": {"randomised": fair, "arms": [{"n": n, "gives": ["exchange"]}] + ([{"n": n, "gives": []}] if fair else [])},
                                   "layers": [{"system": sys_id, "features": min(x[name].shape[1], f or 10 ** 9), "n": total, "days": [0, 90]} for name, sys_id in sub]})["families"]["response"] for sub in subsets]))
        r = {"people": total, "systems": many, "features": f, "controlled": fair}
        out.append(r | {"score": round(100 * sc, 4), "recovered": round(100 * got[d].mean(), 2), "trivial": round(trivial(r), 3)})
    rct = [r for r in out if r["controlled"]]
    return summary(out, "plasma-exchange trial", rng) | {"rho_rct": round(float(spearmanr([r["score"] for r in rct], [r["recovered"] for r in rct])[0]), 2)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    arg = ap.parse_args()
    rng = np.random.default_rng(SEED)
    out = {"schema": "anibench.check.v4", "seed": SEED, "splits": SPLITS, "observe": observe(arg.data, rng), "intervene": intervene(arg.data, rng)}
    (arg.out / "validation.json").write_text(json.dumps(out, indent=1) + "\n")
    for k in ("observe", "intervene"):
        print(k, {a: b for a, b in out[k].items() if a != "designs"})


if __name__ == "__main__":
    main()
