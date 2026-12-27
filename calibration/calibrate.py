"""Measure AniBench's constants, and score baseline models, on public human data.

Inputs (never committed; see calibration/README.md):
  ipop/  tables extracted from figshare 10.6084/m9.figshare.12376508.v1 (CC BY 4.0)
  tpe/   tables from github.com/msfuentealba/lyfspn @ 3004ec01
Outputs contain only aggregates. No participant row or code leaves the input folder.

    python -I calibration/calibrate.py --data <folder> --out <folder>
"""
import argparse
import itertools
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

SEED = 20261221
BLOCKS = {"clinical": "clinical", "cytokines": "immune", "gut": "microbiome",
          "metabolites": "metabolome", "proteins": "proteome", "rna": "transcriptome"}
# Exact algebraic ratios/sums in iPOP clinical labs (e.g. LDL/HDL, MCV=HCT/RBC, absolute=WBC*%)
# are removed so panel predictability measures biological coupling, not arithmetic identities.
DERIVED_CLINICAL = {"CHOLHDL", "LDLHDL", "NHDL", "GLOB", "MCV", "MCH", "MCHC",
                    "LYMAB", "NEUTAB", "MONOAB", "EOSAB", "BASOAB", "UALBCR", "EGFR", "AG"}


def load(folder, block, rng=None):
    """Read raw measurements. Only schema and identity rules precede splitting."""
    note = pd.read_csv(folder / f"{block}_annotation.csv.gz", dtype=str)
    x = pd.read_csv(folder / f"{block}_values.csv.gz").drop(columns="source_row").apply(pd.to_numeric, errors="coerce")
    # Sailani 2020 stores gut collection dates in the IRIS column (e.g. "5-Dec-14"); other blocks use ISO strings (year 0014+).
    if block == "gut" and note.Date.isna().all() and "IRIS" in note.columns:
        day = pd.to_datetime(note.IRIS, format="%d-%b-%y", errors="coerce").dt.strftime("%Y-%m-%d")
    else:
        day = note.Date.astype(str).str.slice(0, 10).str.replace(r"^00(\d\d)-", r"20\1-", regex=True)
    ok = (day.notna() & day.str.match(r"^\d{4}-\d{2}-\d{2}$") & note.SubjectID.notna()).values
    x = x[ok]
    x.index = pd.MultiIndex.from_arrays([note.SubjectID[ok].values, day[ok].values], names=["p", "t"])
    x = x[~x.index.duplicated(keep=False)]
    # Microbiome tables stack phylum/class/order/family/genus sums in the same matrix; keep leaf genus columns only.
    if block in ("gut", "nasal"):
        x = x.loc[:, [c for c in x.columns if c.startswith("genus_")]]
    if block == "clinical":
        x = x.loc[:, [c for c in x.columns if c not in DERIVED_CLINICAL]]
    return x.replace([np.inf, -np.inf], np.nan).sort_index()


def fit_transform(train, seed):
    """The sorted training observations fully specify each empirical marginal."""
    eligible = train.columns[(train.notna().mean() > .7) & (train.std() > 0)]
    if len(eligible) > 2000:
        eligible = eligible[np.sort(np.random.default_rng(seed).choice(len(eligible), 2000, replace=False))]
    if not len(eligible):
        raise ValueError("No variable training features above 70% completeness")
    return {c: np.sort(train[c].dropna().to_numpy(dtype=float)) for c in eligible}


def transform(frame, fitted):
    """Mid-distribution ranks, with ties averaged and tails clipped to finite training scores."""
    result = {}
    for c, sample in fitted.items():
        x = frame[c].to_numpy(dtype=float)
        rank = (sample.searchsorted(x, "left") + sample.searchsorted(x, "right")) / 2
        rank[np.isnan(x)] = np.nan
        result[c] = norm.ppf(rank.clip(.5, len(sample) - .5) / len(sample))
    return pd.DataFrame(result, index=frame.index)


def icc(z):
    out = []
    for c in z.columns:
        x = z[c].dropna()
        size = x.groupby(level="p").size()
        x = x[x.index.get_level_values("p").isin(size[size > 1].index)]
        g = x.groupby(level="p")
        k, n = g.size(), len(x)
        a = len(k)
        msb = (k * (g.mean() - x.mean()) ** 2).sum() / (a - 1)
        msw = ((x - g.transform("mean")) ** 2).sum() / (n - a)
        k0 = (n - (k ** 2).sum() / n) / (a - 1)
        out.append(max(0, (msb - msw) / (msb + (k0 - 1) * msw)))
    return float(np.median(out))


def cross(a, b):
    """Pairwise Pearson correlations use only rows measured on both sides."""
    x, y = np.asarray(a), np.asarray(b)
    mx, my = np.isfinite(x).astype(float), np.isfinite(y).astype(float)
    x, y = np.where(mx, x, 0.), np.where(my, y, 0.)
    n = mx.T @ my
    sx, sy = x.T @ my, mx.T @ y
    cov = n * (x.T @ y) - sx * sy
    vx = n * ((x * x).T @ my) - sx ** 2
    vy = n * (mx.T @ (y * y)) - sy ** 2
    den = np.sqrt(np.maximum(vx, 0.) * np.maximum(vy, 0.))
    return np.divide(cov, den, out=np.full_like(cov, np.nan), where=(n > 1) & (den > 0))


def spread(a, b, shuffles, same=False):
    """SD of true correlations: observed mean square minus the shuffled mean square."""
    c = cross(a, b)
    off = ~np.eye(len(c), dtype=bool) if same else np.ones(c.shape, bool)
    noise = np.mean([np.nanmean(cross(a, np.asarray(b)[s])[off] ** 2) for s in shuffles])
    corrected = np.nanmean(c[off] ** 2) - noise
    if not np.isfinite(corrected):
        raise ValueError("No measured correlation pairs")
    return max(0.0, corrected) ** .5


def folds(people, rng, k=5):
    u = rng.permutation(pd.unique(people))
    where = {p: i % k for i, p in enumerate(u)}
    return np.array([where[p] for p in people])


LAMBDAS = (.1, .3, 1., 3., 10., 30.)


def ridge_grid(x, y, xt, observed, lams=LAMBDAS):
    """Solve one centered ridge system per distinct training observation mask."""
    result = np.full((len(lams), len(xt), y.shape[1]), np.nan)
    groups = defaultdict(list)
    for j, mask in enumerate(observed.T):
        groups[mask.tobytes()].append(j)
    for cols in groups.values():
        rows = observed[:, cols[0]]
        if not rows.any():
            continue
        a, b = x[rows], y[np.ix_(rows, cols)]
        mu, my = a.mean(0), b.mean(0)
        a, b = a - mu, b - my
        scale = (a * a).sum() / len(a)
        if not scale:
            result[:, :, cols] = my
            continue
        # Use the smaller of the primal and dual systems.
        primal = a.shape[1] < len(a)
        values, vectors = np.linalg.eigh(a.T @ a if primal else a @ a.T)
        left = (xt - mu) @ (vectors if primal else a.T @ vectors)
        right = vectors.T @ (a.T @ b if primal else b)
        for i, lam in enumerate(lams):
            pred = left @ (right / (np.maximum(values, 0) + lam * scale)[:, None])
            result[i][:, cols] = pred + my
    return result


def errors(y, pred, observed):
    """Missing labels never participate in arithmetic, even with finite storage behind the mask."""
    delta = np.zeros_like(y, dtype=float)
    np.subtract(y, pred, out=delta, where=observed)
    if not np.isfinite(delta).all():
        raise ValueError("Nonfinite error for an observed target")
    return delta ** 2


def losses(y, pred, base, observed, people):
    valid = observed.any(axis=1)
    totals = np.column_stack([errors(y, p, observed).sum(1) for p in (pred, base)] + [observed.sum(1)])
    return pd.DataFrame(totals[valid], index=people[valid], columns=["model", "base", "observations"])


def summarize(parts, rng, reps=1000):
    rows = pd.concat(parts)
    by_person = rows.groupby(level=0).sum()
    a, b = by_person.model.to_numpy(), by_person.base.to_numpy()
    if not len(a) or not np.isfinite(a + b).all() or b.sum() <= 0:
        raise ValueError("Undefined gain on observed targets")
    draw = rng.integers(0, len(a), (reps, len(a)))
    num, den = a[draw].sum(1), b[draw].sum(1)
    lo, hi = np.quantile(1 - num[den > 0] / den[den > 0], [.05, .95])
    return dict(people=len(a), samples=len(rows), observations=int(rows.observations.sum()),
                gain=round(100 * (1 - a.sum() / b.sum()), 1), lo=round(100 * lo, 1), hi=round(100 * hi, 1))


def designs(frames, task, seed):
    """Emit aligned predictor, target and person arrays for a single partition."""
    for name, z in frames.items():
        rng = np.random.default_rng(seed)
        p = z.index.get_level_values("p").to_numpy()
        if task == "panel":
            n = z.shape[1]
            size = min(60, max(8, n // 5), n - 1)
            order = rng.permutation(n)
            y = z.to_numpy()[:, order[:size]]
            for draw in range(5):
                panel = rng.permutation(order[size:])
                for f in (1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024):
                    if f > len(panel):
                        break
                    yield (f, draw), (z.to_numpy()[:, panel[:f]], y, p)
        elif task == "next":
            i = np.flatnonzero(p[1:] == p[:-1])
            history = z.groupby(level="p").expanding().mean().droplevel(0).reindex(z.index)
            x = np.column_stack([z.to_numpy()[i], history.to_numpy()[i]])
            yield name, (x, z.to_numpy()[i + 1], p[i])
        else:
            x = np.hstack([v.to_numpy() / v.shape[1] ** .5 for b, v in frames.items() if b != name])
            y = z.to_numpy()
            yield (name, "real"), (x, y, p)
            # Permute only within the current side of the person split.
            people = pd.unique(p)
            at = {q: np.flatnonzero(p == q) for q in people}
            for rep in range(2):
                other = dict(zip(people, rng.permutation(people)))
                yield (name, rep), (x, y[[rng.choice(at[other[q]]) for q in p]], p)


def partition(raw, train, test, task, seed):
    """Refit every marginal for this split. No state is shared with another fold."""
    if set(train) & set(test):
        raise ValueError("Person overlap")
    left, right = {}, {}
    for i, (name, frame) in enumerate(raw.items()):
        people = frame.index.get_level_values("p")
        a, b = frame.loc[people.isin(train)], frame.loc[people.isin(test)]
        fitted = fit_transform(a, [seed, i])
        left[name], right[name] = transform(a, fitted), transform(b, fitted)
    for (key, tr), (other, te) in zip(designs(left, task, seed), designs(right, task, seed), strict=True):
        if key != other:
            raise ValueError("Mismatched designs")
        yield key, tr, te


def inputs(x):
    # Zero is the center of the training normal scores, used only for missing predictors.
    return np.where(np.isnan(x), 0., x)


def outer_fold(raw, train, test, task, seed):
    """Three inner person folds choose a penalty per task, panel size and draw."""
    inner = folds(train, np.random.default_rng(seed), 3)
    risks = defaultdict(lambda: np.zeros(len(LAMBDAS)))
    counts = defaultdict(int)
    for k in range(3):
        for key, (x, y, _), (xt, yt, _) in partition(raw, train[inner != k], train[inner == k], task, seed):
            observed = ~np.isnan(yt)
            if not observed.any():
                continue
            grid = ridge_grid(inputs(x), y, inputs(xt), ~np.isnan(y))
            risks[key] += [errors(yt, pred, observed).sum() for pred in grid]
            counts[key] += observed.sum()
    for key, (x, y, _), (xt, yt, people) in partition(raw, train, test, task, seed):
        if not counts[key]:
            if task == "panel":
                continue
            raise ValueError("No observed validation targets")
        lam = LAMBDAS[np.argmin(risks[key] / counts[key])]
        pred = ridge_grid(inputs(x), y, inputs(xt), ~np.isnan(y), [lam])[0]
        yield key, lam, pred, (x, y), (xt, yt, people)


def evaluation(raw, task, seed):
    people = next(iter(raw.values())).index.get_level_values("p").unique().to_numpy()
    if task == "next":
        p = next(iter(raw.values())).index.get_level_values("p")
        people = p[p.duplicated()].unique().to_numpy()
    split = folds(people, np.random.default_rng(seed))
    for k in range(5):
        yield from outer_fold(raw, people[split != k], people[split == k], task, seed + k)


def panel(z, seed):
    scores = defaultdict(list)
    for (f, _), _, pred, (_, y), (_, yt, _) in evaluation({"panel": z}, "panel", seed):
        observed = ~np.isnan(yt)
        num = errors(yt, pred, observed).sum(0)
        den = errors(yt, np.nanmean(y, axis=0), observed).sum(0)
        if (den > 0).any():
            scores[f].extend(1 - num[den > 0] / den[den > 0])
    if not scores:
        raise ValueError("No supported panels")
    curve = {f: float(np.mean(values)) for f, values in sorted(scores.items())}
    f_arr, r_arr = np.array(list(curve)), np.array(list(curve.values()))
    best = (9e9, 0, 1)
    for h in np.unique(np.round(np.geomspace(1, 500, 80))):
        b = f_arr / (f_arr + h)
        top = np.clip((b @ r_arr) / (b @ b), 0., 1.)
        best = min(best, (float(((r_arr - top * b) ** 2).mean() ** .5), top, float(h)))
    return {"ceiling": round(best[1], 3), "half": best[2], "fit_rmse": round(best[0], 3),
            "curve": {str(k): round(v, 3) for k, v in curve.items()}}


def own_history(x, y, xt, observed):
    x, xt = inputs(x), inputs(xt)
    d = y.shape[1]
    pred = np.full((len(xt), d), np.nan)
    for j, mask in enumerate(observed.T):
        if mask.any():
            a = np.c_[np.ones(mask.sum()), x[mask, j], x[mask, d + j]]
            w = np.linalg.solve(a.T @ a + 1e-3 * np.eye(3), a.T @ y[mask, j])
            pred[:, j] = np.c_[np.ones(len(xt)), xt[:, j], xt[:, d + j]] @ w
    return pred


def baselines(raw):
    rng = np.random.default_rng(SEED)
    shared = next(iter(raw.values())).index
    for frame in raw.values():
        shared = shared.intersection(frame.index)
    matched = {b: frame.loc[shared] for b, frame in raw.items()}
    parts, rows = defaultdict(list), []
    for (b, mode), _, pred, (_, y), (_, yt, p) in evaluation(matched, "hidden", SEED):
        base, observed = np.nanmean(y, axis=0), ~np.isnan(yt)
        parts[b, mode].append(losses(yt, pred, base, observed, p))
        if mode == "real":
            swap = [rng.choice(np.flatnonzero(p != q)) for q in p]
            parts[b, "wrong"].append(losses(yt, pred[swap], base, observed, p))
    for b in raw:
        results = {k: summarize(parts[b, k], rng) for k in ("real", "wrong", 0, 1)}
        rows.append(dict(task="hidden-layer", target=BLOCKS[b], model="ridge on the other five layers",
                         baseline="population mean", **results["real"], wrong_person=results["wrong"]["gain"],
                         permuted=round((results[0]["gain"] + results[1]["gain"]) / 2, 1)))
    for b, frame in raw.items():
        primary, own_last, layer_last = [], [], []
        for _, _, pred, (x, y), (xt, yt, p) in evaluation({b: frame}, "next", SEED):
            own = own_history(x, y, xt, ~np.isnan(y))
            last, observed = xt[:, :yt.shape[1]], ~np.isnan(yt)
            paired = observed & ~np.isnan(last)
            primary.append(losses(yt, pred, own, observed, p))
            own_last.append(losses(yt, own, last, paired, p))
            layer_last.append(losses(yt, pred, last, paired, p))
        rows.append(dict(task="next-visit", target=BLOCKS[b], model="ridge on the whole layer's history",
                         baseline="same feature's own smoothed history", **summarize(primary, rng),
                         own_history_vs_last_value=summarize(own_last, rng)["gain"],
                         layer_vs_last_value=summarize(layer_last, rng)["gain"]))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    arg = ap.parse_args()
    rng = np.random.default_rng(SEED)
    raw = {b: load(arg.data / "ipop", b) for b in BLOCKS}
    # Descriptive population moments have no test split. Never pass these matrices to a prediction task.
    z = {b: transform(x, fit_transform(x, SEED)) for b, x in raw.items()}
    stable = {b: icc(x if x.shape[1] < 1500 else x.iloc[:, ::4]) for b, x in z.items()}
    rel = lambda b, v: v * stable[b] / (1 + (v - 1) * stable[b])
    pick = lambda x, m: x.iloc[:, rng.choice(x.shape[1], min(m, x.shape[1]), replace=False)]

    within, between, change = {}, {}, {}
    for b, x in z.items():
        size = x.groupby(level="p").size()
        keep = size[size >= 3].index
        m = pick(x, 150).groupby(level="p").mean().loc[keep]
        s = [rng.permutation(len(m)) for _ in range(8)]
        within[b] = spread(m, m, s, True) / rel(b, size[keep].mean())
    for a, b in itertools.combinations(z, 2):
        ix = z[a].index.intersection(z[b].index).sort_values()
        size = pd.Series(1, index=ix).groupby(level="p").size()
        ix = ix[ix.get_level_values("p").isin(size[size >= 3].index)]
        x, y, p = pick(z[a].loc[ix], 80), pick(z[b].loc[ix], 80), ix.get_level_values("p")
        mx, my = x.groupby(level="p").mean(), y.groupby(level="p").mean()
        v = len(ix) / len(mx)
        between[f"{a}~{b}"] = spread(mx, my, [rng.permutation(len(mx)) for _ in range(8)]) / (rel(a, v) * rel(b, v)) ** .5
        wx, wy = x - x.groupby(level="p").transform("mean"), y - y.groupby(level="p").transform("mean")
        rows = [np.where(p == q)[0] for q in p.unique()]
        shuffles = [np.concatenate([rng.permutation(r) for r in rows]) for _ in range(8)]   # visits shuffled inside each person
        change[f"{a}~{b}"] = spread(wx, wy, shuffles)

    # ---- randomised trial: per-arm treatment effects vs sham, and within-arm individual heterogeneity
    group = pd.read_csv(arg.data / "tpe" / "groups.csv").set_index("patient").group
    effect, personal, drift, moved = {}, {}, {}, {}
    for layer in ["proteomics", "metabolomics", "lipidomics", "glycomics", "cytomics"]:
        base, diff = (pd.read_csv(arg.data / "tpe" / f"{layer}_{s}.csv").set_index("feature").T for s in ("baseline", "difference"))
        base, diff = (t.loc[:, ~t.columns.duplicated()] for t in (base, diff))
        ok = (base.std() > 0) & (diff.notna().mean() > .8)
        d = (diff.loc[:, ok] / base.loc[:, ok].std()).clip(-6, 6)
        g = group.reindex(d.index)
        s = d[g == "Sham"]
        active = sorted(a for a in g.dropna().unique() if a != "Sham")
        arm_eff, num, den = [], 0.0, 0.0
        for a in active:
            sub = d[g == a]
            na = sub.notna().sum()
            se2 = sub.var() / na + s.var() / s.notna().sum()
            arm_eff.append(((sub.mean() - s.mean()) ** 2).mean() - se2.mean())    # may fall below zero by chance; cutting that off per arm would push the average up
            num = num + (na - 1) * sub.var()
            den = den + (na - 1)
        effect[layer] = max(0.0, float(np.mean(arm_eff))) ** .5
        drift[layer] = max(0.0, (s.mean() ** 2).mean() - (s.var() / s.notna().sum()).mean()) ** .5
        personal[layer] = max(0.0, (num / den).median() - s.var().median()) ** .5
        t = d[g.notna() & (g != "Sham")]
        moved[layer] = t.loc[:, t.std() > 0]
    together = {}
    for a, b in itertools.combinations(moved, 2):
        ix = moved[a].index.intersection(moved[b].index)
        x, y = (w.loc[:, w.std() > 0] for w in (moved[a].loc[ix], moved[b].loc[ix]))
        together[f"{a}~{b}"] = spread(pick(x, 80), pick(y, 80), [rng.permutation(len(ix)) for _ in range(20)])

    def constant(values, source, meaning):
        v = [float(x) for x in values.values()]
        return {"value": round(float(np.sqrt(np.mean(np.square(v)))), 4), "measured": {k: round(float(x), 4) for k, x in values.items()},
                "source": source, "meaning": meaning}

    ipop, tpe = "iPOP seasonal release (Sailani 2020)", "plasma-exchange trial release (Fuentealba 2025)"
    panels = {BLOCKS[b]: panel(x, SEED) for b, x in raw.items()}
    out = {
        "schema": "anibench.constants.v3", "seed": SEED,
        "rule": "Each value is the root mean square over the measured layers. Intervals resample those layers.",
        "tau_within": constant(within, ipop, "typical true correlation between two features of one body system, across people"),
        "tau_between": constant(between, ipop, "typical true correlation between features of two body systems, across people"),
        "tau_change": constant(change, ipop, "typical true correlation of two systems moving together inside one person"),
        "tau_effect": constant(effect, tpe, "typical true per-arm treatment effect versus sham, in baseline SD"),
        "tau_together": constant(together, tpe, "typical true correlation between two systems' responses to treatment"),
        "tau_personal": constant(personal, tpe, "typical within-arm person-to-person SD of the true response, in baseline SD"),
        "control_drift": constant(drift, tpe, "average change in the sham arm; reported, not used (10 sham people)"),
        "stability": {**{BLOCKS[b]: round(v, 3) for b, v in stable.items()}, "default": round(float(np.median(list(stable.values()))), 3)},
        "panel": {**{k: {a: v[a] for a in ("ceiling", "half", "fit_rmse")} for k, v in panels.items()},
                  "default": {"ceiling": round(float(np.median([v["ceiling"] for v in panels.values()])), 3),
                              "half": float(np.median([v["half"] for v in panels.values()]))},
                  "genome": {"ceiling": 0.0, "half": 1.0},       # variants say little about each other: only what is read counts
                  "epigenome": {k: panels["transcriptome"][k] for k in ("ceiling", "half")}},      # not measured; borrowed from the closest assay
        "panel_curves": {k: v["curve"] for k, v in panels.items()},
    }

    models = {"schema": "anibench.models.v3", "dataset": ipop, "split": "5 outer and 3 inner person folds", "seed": SEED,
              "interval": "90%, resampling people", "rows": baselines(raw)}
    arg.out.mkdir(parents=True, exist_ok=True)
    (arg.out / "constants.json").write_text(json.dumps(out, indent=1, allow_nan=False) + "\n")
    (arg.out / "models.json").write_text(json.dumps(models, indent=1, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
