"""Score the catalogue and write site/data.json, the one file the website and the paper read.

    python scripts/build.py            write it
    python scripts/build.py --check    fail if it is out of date
"""
import json
import os
import random
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from anibench.engine import INTERVENE, OBSERVE, constants, draw_constants, reference, score
from anibench.studies import check, standard, studies

DRAWS, WEIGHTS, SEED = 400, 4000, 20261221
r4 = lambda x: None if x is None else round(x, 7)


def quantile(v, q):
    v = sorted(v)
    return v[min(len(v) - 1, int(q * len(v)))]


def shaken(s, rng):
    """The card with its guesses moved: a number we estimated could be half or double,
    and fewer people may have had two assays than the smaller group."""
    move = lambda x: x * 2 ** rng.uniform(-1, 1)
    def limit(x):
        if "arms" not in x:
            return s["n"]
        return sum(s["design"]["arms"][i - 1]["n"] for i in x["arms"])

    return {**s, "overlap": rng.random(), "layers": [{**x, **({"features": move(x["features"])} if x.get("evidence") == "estimate" else {}),
                             **({"n": min(limit(x), move(x.get("n", s["n"])))} if x.get("evidence") == "estimate" or x.get("n_source") == "estimate" else {})} for x in s["layers"]]}


def rescore(job):
    const, cards = job
    return {i: {b: x[b] for b in ("observe", "intervene", "whole", "person_depth")} for i, x in ((i, score(s, const={**const, "overlap": s["overlap"]})) for i, s in cards.items())}


def main():
    ref, raw, cards = reference(), constants(), studies()
    for s in cards:
        problems = check(s)
        if problems:
            raise SystemExit(f"{s['id']}: {problems}")
    rng = random.Random(SEED)
    ranked = {s["id"]: s for s in cards}
    now = {i: score(s, ref=ref) for i, s in ranked.items()}
    real = [s for s in cards if standard(s)]
    benches = {"observe": OBSERVE, "intervene": INTERVENE}
    draws = {s["id"]: {"observe": [], "intervene": [], "whole": [], "person_depth": []} for s in cards if s["status"] != "hypothetical" or s.get("group") == "example"}
    first = {b: {s["id"]: 0 for s in real} for b in ("observe", "intervene", "whole", "person_depth")}
    places = {b: {s["id"]: [] for s in real} for b in first}
    jobs = [(draw_constants(rng, raw), {i: shaken(ranked[i], rng) for i in draws}) for _ in range(DRAWS)]
    with ProcessPoolExecutor(max_workers=max(1, min(12, (os.cpu_count() or 2) - 2))) as pool:
        results = list(pool.map(rescore, jobs, chunksize=4))
    for this in results:
        for i, x in this.items():
            for b in draws[i]:
                if x[b] is not None:
                    draws[i][b].append(x[b])
        for b, tally in first.items():
            order = sorted((s["id"] for s in real if this[s["id"]][b] is not None), key=lambda i: -this[i][b])
            tally[order[0]] += 1 / DRAWS
            for place, i in enumerate(order, 1):
                places[b][i].append(place)
    weighted = {b: {s["id"]: 0 for s in real if now[s["id"]][b] is not None} for b in benches}
    for b, fam in benches.items():
        for _ in range(WEIGHTS):
            w = [rng.expovariate(1) for _ in fam]
            weighted[b][max(weighted[b], key=lambda i: sum(a * now[i]["families"][f] for a, f in zip(w, fam)))] += 1 / WEIGHTS
    rows = []
    for s in cards:
        x = now[s["id"]]
        row = {**s, "levels": [{k: r4(y[k]) for k in ("whole", "observe", "intervene")} | {"families": {f: r4(v) for f, v in y["families"].items()}}
                               for y in (score(ranked[s["id"]], level, ref=ref) for level in (None, 1, 2, 3, 4))],
               **{k: r4(x[k]) for k in ("width", "depth", "wxd", "lambda2", "bridge", "coherence", "coordinated_wxd", "calendar_reversals")},
               "person_depth": r4(x["person_depth"]), "depth_repeats": {k: r4(v) for k, v in x["depth_repeats"].items()}}
        if s["id"] in draws:
            row["range"] = {b: [r4(quantile(v, .05)), r4(quantile(v, .95))] if v else None for b, v in draws[s["id"]].items()}
        if s["id"] in first["observe"]:
            row["place"] = {b: [quantile(v[s["id"]], .05), quantile(v[s["id"]], .95)] if v[s["id"]] else None for b, v in places.items()}
            row["first"] = {b: round(first[b][s["id"]], 3) for b in first}
            row["first_any_weights"] = {b: round(weighted[b][s["id"]], 3) if s["id"] in weighted[b] else None for b in weighted}
        rows.append(row)
    data = ROOT / "src/anibench/data"
    out = {"schema": "anibench.site.v4", "draws": DRAWS, "weight_draws": WEIGHTS, "seed": SEED, "reference": ref, "constants": raw,
           "models": json.loads((data / "models.json").read_text()),
           "validation": json.loads((data / "validation.json").read_text()), "studies": rows}
    text = json.dumps(out, ensure_ascii=False, separators=(",", ":")) + "\n"
    path = ROOT / "site/data.json"
    if "--check" in sys.argv:
        if path.read_text() != text:
            raise SystemExit("site/data.json is out of date. Run: python scripts/build.py")
        print("site/data.json is up to date")
    else:
        path.write_text(text)
        print(f"{len(rows)} studies, {len(text) // 1024} KB")


if __name__ == "__main__":
    main()
