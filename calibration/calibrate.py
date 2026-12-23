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
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

warnings.filterwarnings("ignore")
SEED = 20261221
BLOCKS = {"clinical": "clinical", "cytokines": "immune", "gut": "microbiome",
          "metabolites": "metabolome", "proteins": "proteome", "rna": "transcriptome"}
# Exact algebraic ratios/sums in iPOP clinical labs (e.g. LDL/HDL, MCV=HCT/RBC, absolute=WBC*%)
# are removed so panel predictability measures biological coupling, not arithmetic identities.
DERIVED_CLINICAL = {"CHOLHDL", "LDLHDL", "NHDL", "GLOB", "MCV", "MCH", "MCHC",
                    "LYMAB", "NEUTAB", "MONOAB", "EOSAB", "BASOAB", "UALBCR", "EGFR", "AG"}


def load(folder, block, rng):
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
    x = x.loc[:, (x.notna().mean() > .7) & (x.std() > 0)]
    if x.shape[1] > 2000:
        x = x.iloc[:, np.sort(rng.choice(x.shape[1], 2000, replace=False))]
    z = (x.rank() - .5) / x.notna().sum()          # rank-normal scores, one feature at a time
    return pd.DataFrame(norm.ppf(z), index=x.index, columns=x.columns).sort_index()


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
    a, b = np.asarray(a), np.asarray(b)
    a, b = a - a.mean(0), b - b.mean(0)
    return (a.T @ b) / np.sqrt((a ** 2).sum(0)[:, None] * (b ** 2).sum(0)[None])


def spread(a, b, shuffles, same=False):
    """SD of true correlations: observed mean square minus the shuffled mean square."""
    c = cross(a, b)
    off = ~np.eye(len(c), dtype=bool) if same else np.ones(c.shape, bool)
    noise = np.mean([(cross(a, np.asarray(b)[s])[off] ** 2).mean() for s in shuffles])
    return max(0.0, (c[off] ** 2).mean() - noise) ** .5


def folds(people, rng, k=5):
    u = rng.permutation(pd.unique(people))
    where = {p: i % k for i, p in enumerate(u)}
    return np.array([where[p] for p in people])


def ridge(x, y, xt, lam):
    mu, my = x.mean(0), y.mean(0)
    x = x - mu
    k = x @ x.T
    w = np.linalg.solve(k + lam * np.trace(k) / len(k) * np.eye(len(k)), y - my)
    return (xt - mu) @ x.T @ w + my


def ridge_grid(xtr, ytr, xte, lams=(0.1, 0.3, 1.0, 3.0, 10.0, 30.0)):
    """Exact kernel ridge predictions across a lambda grid via one symmetric eigendecomposition."""
    mu, my = xtr.mean(0), ytr.mean(0)
    xc, yc, xtec = xtr - mu, ytr - my, xte - mu
    k = xc @ xc.T
    evals, evecs = np.linalg.eigh(k)
    evals = np.maximum(evals, 0.0)
    scale = evals.sum() / len(xc)
    kt = xtec @ xc.T
    ut_y = evecs.T @ yc
    kt_u = kt @ evecs
    return [kt_u @ (ut_y / (evals + lam * scale)[:, None]) + my for lam in lams]


def tuned(x, y, xt, p, rng):
    u = rng.permutation(pd.unique(p))
    v = np.isin(p, u[: len(u) // 4])
    lams = (.1, .3, 1.0, 3.0, 10.0)
    preds = ridge_grid(x[~v], y[~v], x[v], lams)
    best = int(np.argmin([((y[v] - pr) ** 2).sum() for pr in preds]))
    return ridge(x, y, xt, lams[best])


def gain(y, pred, base):
    return 1 - ((y - pred) ** 2).sum() / ((y - base) ** 2).sum()


def interval(y, pred, base, p, rng, reps=1000):
    a = pd.Series(((y - pred) ** 2).sum(1)).groupby(p).sum().values
    b = pd.Series(((y - base) ** 2).sum(1)).groupby(p).sum().values
    i = rng.integers(0, len(a), (reps, len(a)))
    return [float(v) for v in np.quantile(1 - a[i].sum(1) / b[i].sum(1), [.05, .95])]


def panel(z, rng):
    """How much of a layer's unseen features a random panel of f features recovers, in held-out people."""
    x = z.fillna(0).values
    n = x.shape[1]
    hidden = rng.permutation(n)[: min(60, max(8, n // 5))]
    rest = np.setdiff1d(np.arange(n), hidden)
    p = z.index.get_level_values("p").values
    fold = folds(p, rng)
    y, curve = x[:, hidden], {}
    lams = (0.1, 0.3, 1.0, 3.0, 10.0, 30.0)
    for f in [1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024]:
        if f > len(rest):
            break
        got = []
        for _ in range(5):
            c = rng.choice(rest, f, replace=False)
            # Pick regularisation on an inner person-held-out split of fold 0, then evaluate on all 5 outer folds.
            tr0 = fold != 0
            u0 = pd.unique(p[tr0])
            v0 = np.isin(p[tr0], u0[: max(1, len(u0) // 4)])
            vpreds = ridge_grid(x[tr0][~v0][:, c], y[tr0][~v0], x[tr0][v0][:, c], lams)
            lam = lams[int(np.argmin([((y[tr0][v0] - pr) ** 2).sum() for pr in vpreds]))]
            pred = np.zeros_like(y)
            for k in range(5):
                tr, te = fold != k, fold == k
                pred[te] = ridge(x[tr][:, c], y[tr], x[te][:, c], lam)
            got.append(np.mean(1 - ((y - pred) ** 2).sum(0) / ((y - y.mean(0)) ** 2).sum(0)))
        curve[f] = max(0.0, float(np.mean(got)))
    f_arr, r_arr = np.array(list(curve)), np.array(list(curve.values()))
    best = (9e9, 0, 1)
    for h in np.unique(np.round(np.geomspace(1, 500, 80))):
        b = f_arr / (f_arr + h)
        top = min(1.0, (b @ r_arr) / (b @ b))
        best = min(best, (float(((r_arr - top * b) ** 2).mean() ** .5), top, float(h)))
    return {"ceiling": round(best[1], 3), "half": best[2], "fit_rmse": round(best[0], 3),
            "curve": {str(k): round(v, 3) for k, v in curve.items()}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    arg = ap.parse_args()
    rng = np.random.default_rng(SEED)
    raw = {b: load(arg.data / "ipop", b, rng) for b in BLOCKS}
    z = {b: x.fillna(0) for b, x in raw.items()}
    stable = {b: icc(x if x.shape[1] < 1500 else x.iloc[:, ::4]) for b, x in raw.items()}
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
        moved[layer] = t.fillna(0).loc[:, t.fillna(0).std() > 0]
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
    panels = {BLOCKS[b]: panel(x, rng) for b, x in raw.items()}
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

    # ---- model bench baselines
    rows = []
    shared = None
    for x in z.values():
        shared = x.index if shared is None else shared.intersection(x.index)
    shared = shared.sort_values()
    p = shared.get_level_values("p").values
    fold = folds(p, rng)

    def hidden(target, mode="real"):
        x = np.hstack([z[b].loc[shared].values / z[b].shape[1] ** .5 for b in z if b != target])
        y = z[target].loc[shared].values.copy()
        if mode == "permuted":
            u = pd.unique(p)
            other = dict(zip(u, rng.permutation(u)))
            at = {q: np.where(p == q)[0] for q in u}
            y = y[[rng.choice(at[other[q]]) for q in p]]
        if mode == "planted":
            y = x @ rng.normal(size=(x.shape[1], 5))
            y = y / y.std(0) + .5 * rng.normal(size=y.shape)
        pred, base, wrong = np.zeros_like(y), np.zeros_like(y), np.zeros_like(y)
        for k in range(5):
            tr, te = fold != k, np.where(fold == k)[0]
            swap = [rng.choice(te[p[te] != q]) for q in p[te]]
            both = tuned(x[tr], y[tr], np.vstack([x[te], x[swap]]), p[tr], rng)
            pred[te], wrong[te], base[te] = both[: len(te)], both[len(te):], y[tr].mean(0)
        return y, pred, base, wrong

    pc = lambda v: round(100 * float(v), 1)
    for t in z:
        y, pred, base, wrong = hidden(t)
        perm = np.mean([gain(*hidden(t, "permuted")[:3]) for _ in range(2)])
        lo, hi = interval(y, pred, base, p, rng)
        rows.append({"task": "hidden-layer", "target": BLOCKS[t], "model": "ridge on the other five layers", "baseline": "population mean",
                     "people": len(set(p)), "samples": len(p), "gain": pc(gain(y, pred, base)), "lo": pc(lo), "hi": pc(hi),
                     "wrong_person": pc(gain(y, wrong, base)), "permuted": pc(perm)})
    planted = pc(gain(*hidden("clinical", "planted")[:3]))
    for t in z:
        x, q = z[t], z[t].index.get_level_values("p").values
        i = np.where(q[1:] == q[:-1])[0]
        last, nxt, who = x.values[i], x.values[i + 1], q[i]
        mean = x.groupby(level="p").expanding().mean().values[i]
        f2, own, layer = folds(who, rng), np.zeros_like(nxt), np.zeros_like(nxt)
        both = np.hstack([last, mean]) / last.shape[1] ** .5
        for k in range(5):
            tr, te = f2 != k, f2 == k
            for j in range(nxt.shape[1]):
                a = np.c_[np.ones(tr.sum()), last[tr, j], mean[tr, j]]
                w = np.linalg.solve(a.T @ a + 1e-3 * np.eye(3), a.T @ nxt[tr, j])
                own[te, j] = np.c_[np.ones(te.sum()), last[te, j], mean[te, j]] @ w
            layer[te] = tuned(both[tr], nxt[tr], both[te], who[tr], rng)
        lo, hi = interval(nxt, layer, own, who, rng)
        rows.append({"task": "next-visit", "target": BLOCKS[t], "model": "ridge on the whole layer's history", "baseline": "same feature's own smoothed history",
                     "people": len(set(who)), "samples": len(nxt), "own_history_vs_last_value": pc(gain(nxt, own, last)),
                     "layer_vs_last_value": pc(gain(nxt, layer, last)), "gain": pc(gain(nxt, layer, own)), "lo": pc(lo), "hi": pc(hi)})
    models = {"schema": "anibench.models.v3", "dataset": ipop, "split": "5 folds, whole people held out", "seed": SEED,
              "interval": "90%, resampling people", "planted_signal_gain": planted, "rows": rows}
    arg.out.mkdir(parents=True, exist_ok=True)
    (arg.out / "constants.json").write_text(json.dumps(out, indent=1) + "\n")
    (arg.out / "models.json").write_text(json.dumps(models, indent=1) + "\n")


if __name__ == "__main__":
    main()
