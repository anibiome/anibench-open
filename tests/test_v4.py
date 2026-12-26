"""Version 4 scoring, provenance, and publication invariants."""
import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

from anibench import __version__, constants, reference, score
from anibench.engine import flat_constants
from anibench.geometry import effective_dimension, fiedler, weakest_bridge
from anibench.plan import improve, resize, resources
from anibench.studies import check, load

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
DATA = json.loads((SITE / "data.json").read_text())
V4 = DATA["validation"]["empirical_v4"]


def test_rank_invariance_and_entropy_bound():
    for values, expected in [([1], 1), ([10, 0, 0], 1), ([3, 1], 1.6), ([3] * 8, 8), ([0, 0], 0)]:
        assert effective_dimension(values) == pytest.approx(expected)
        assert effective_dimension([1e90 * x for x in values]) == pytest.approx(expected)
    with pytest.raises(ValueError):
        effective_dimension([1, -0.1])


def test_spectrum_and_analyte_identity_take_priority_over_column_counts():
    def panel(system, n, **fields):
        return score({"n": 200, "layers": [{"system": system, "features": n, **fields}]})
    clinical = panel("clinical", 6, eigenvalues=[1] * 6)
    for system, n in [("epigenome", 850_000), ("transcriptome", 20_000)]:
        repeated = panel(system, n, eigenvalues=[n, 0])
        assert repeated["width"] == 1
        assert repeated["observe"] < clinical["observe"]
        assert panel(system, n * 2, eigenvalues=[n, 0]) == repeated
    assert panel("clinical", 2, analytes=["Hb", "ALT"]) == panel("clinical", 20, analytes=["Hb", "ALT", " hb "])


def test_frailty_index_is_a_single_construct_across_formats():
    card = load("vital")
    original = score(card)
    row = next(x for x in card["layers"] if "Frailty index" in x["assay"])
    row["features"] = 36
    assert score(card) == original
    card["layers"].remove(row)
    card["layers"].extend({**row, "features": 1, "kind": "questionnaire", "assay": f"Item {i}"} for i in range(36))
    assert score(card) == original


@pytest.mark.parametrize("fields", [{"eigenvalues": [-1]}, {"eigenvalues": []}, {"linked": 1}, {"analytes": [" "]}, {"days": None}])
def test_card_input_validation(fields):
    s = load("ch-linked")
    s["layers"][0].update(fields)
    assert check(s)


def test_normalized_laplacian_and_bottleneck():
    assert fiedler([]) == fiedler([[0]]) == 0
    assert fiedler([[0, 1], [1, 0]]) == pytest.approx(2)
    assert fiedler([[0, 1, 0], [1, 0, 0], [0, 0, 0]]) == 0
    assert fiedler([[0, 1, 0, 0], [1, 0, 0, 0], [0, 0, 0, 1], [0, 0, 1, 0]]) == 0
    for gap in (1, 0.2, 0.001):
        graph = [[0, 1, 0, 0], [1, 0, gap, 0], [0, gap, 0, 1], [0, 0, 1, 0]]
        d = np.diag(np.sum(graph, axis=1) ** -0.5)
        assert fiedler(graph) == pytest.approx(np.linalg.eigvalsh(np.eye(4) - d @ graph @ d)[1], abs=1e-12)
        assert weakest_bridge(graph, [0, 1, 2, 3]) == gap


def test_no_snapshot_or_static_shortcut():
    s = load("ch-reference")
    for x in s["layers"]:
        x["days"] = [0]
    once = score(s)
    assert len(once["effective_dimensions"]) >= 15
    assert once["depth"] == 1 and once["wxd"] == once["width"] > 0
    assert once["coordinated_wxd"] == once["bridge"] == once["coherence"] == 0
    for x in s["layers"]:
        x["days"] = [0, 90]
    repeated = score(s)
    assert 1 < repeated["depth"] < 2 and 0 < repeated["bridge"] <= .5
    assert 0 < repeated["coordinated_wxd"] < repeated["wxd"]
    s["layers"][-1]["days"] = [0]
    assert score(s)["bridge"] == 0


def test_calendar_and_exposure_are_auditable():
    s = load("ch-linked")

    def at(days, linked=True):
        return score({**s, "layers": [dict(x, days=days, linked=linked) for x in s["layers"]]})
    clean = at([0, 7, 28])
    reversed_days = at([0, 28, 7])
    assert clean == at([0, 7, 7, 28])
    assert clean["depth"] == pytest.approx(3)
    assert clean["wxd"] == pytest.approx(3 * clean["width"])
    assert clean["lambda2"] == pytest.approx(1.5)
    assert reversed_days["calendar_reversals"] == 3 and reversed_days["bridge"] < clean["bridge"]
    assert reversed_days["depth"] == pytest.approx(2)
    assert at([0, .5])["depth"] == pytest.approx(1.5)
    assert at([0, 730])["depth"] == pytest.approx(1.5)
    assert at([0, 28], False)["depth"] == 1
    assert at([0, 28], False)["lambda2"] == at([0, 28], False)["bridge"] == 0
    assert score(resize(s, 400))["wxd"] == pytest.approx(score(s)["wxd"])
    s["layers"][0]["n"] = 1
    assert 0 < score(s)["bridge"] < clean["bridge"]


def test_arm_disjoint_panels_are_never_an_edge():
    s = load("ch-linked")
    s["design"] = {"arms": [{"gives": ["a"], "n": 50}, {"gives": [], "n": 50}]}
    s["layers"] = [dict(x, arms=[k]) for k, x in enumerate(s["layers"][:2], 1)]
    assert score(s)["edges"] == {}
    assert score(s)["families"]["between"] == score(s)["lambda2"] == 0


def test_voi_uses_incremental_total_resources_and_reorders():
    s = load("ch-linked")
    units = constants()["assay_units"]
    assert set(units) == {x["id"] for x in reference()["systems"]}
    assert resources(s) == resources({**s, "layers": s["layers"] * 2})
    rows = improve(s)
    blood = next(r for r in rows if r["change"] == "Add blood tests")
    assert blood["cost_usd"] == 2 * s["n"] * units["clinical"]["usd"]
    assert blood["participant_hours"] == pytest.approx(2 * s["n"] * units["clinical"]["minutes"] / 60)
    for r in rows:
        if r["cost_usd"]:
            assert r["voi_per_1k"] == pytest.approx(r["gain"] * 1000 / r["cost_usd"])
            assert r["voi_per_hour"] == pytest.approx(r["gain"] / r["participant_hours"])
        else:
            assert r["voi_per_1k"] is None and r["voi_per_hour"] is None
    assert rows[0]["efficiency"] == max(r["efficiency"] for r in rows) > 0
    for field in ["minutes", "usd"]:
        changed = {**units, "clinical": {**units["clinical"], field: .0001}}
        assert improve(s, units=changed)[0]["change"] == "Add blood tests"


def test_cross_language_geometry_and_overlap():
    s = load("ch-linked")
    s["layers"][0].update(days=[0, 90, 28], eigenvalues=[5, 2, 0])
    s["layers"][1].update(analytes=["x", "y", " X "])
    cases = [s, {**s, "layers": [dict(x, linked=False) for x in s["layers"]]}]
    code = """
    import {score} from "./site/engine.mjs"; let b=""; for await (const chunk of process.stdin) b+=chunk;
    const {cards, ref, con}=JSON.parse(b);console.log(JSON.stringify(cards.map(s=>score(s,ref,con))));
    """
    result = subprocess.run(["node", "--input-type=module", "-e", code], cwd=ROOT, capture_output=True, text=True, check=True,
                            input=json.dumps(dict(cards=cases, ref=reference(), con={**constants(), "overlap": .25})))
    for card, js in zip(cases, json.loads(result.stdout), strict=True):
        py = score(card, const={**flat_constants(), "overlap": .25})
        assert py.keys() == js.keys()
        for k in ["width", "depth", "wxd", "bridge", "lambda2", "coherence", "coordinated_wxd", "calendar_reversals", "families"]:
            assert js[k] == pytest.approx(py[k], abs=1e-12)


def test_empirical_record_and_gates_are_pinned():
    assert __version__ == "4.0.0" and DATA["schema"] == "anibench.site.v4"
    assert hashlib.sha256(json.dumps(V4, sort_keys=True, separators=(",", ":")).encode()).hexdigest() == "1f5ab6c87a1f6c3a5232c9536829f1d1eca24e000a74f3091ba1ddfd2759f208"
    assert V4["n_bootstrap"] == 2000 and V4["n_splits"] == len(V4["tracks"]) == 5
    assert sum(t["index"] for t in V4["tracks"].values()) / 5 == pytest.approx(V4["aggregate_index"])
    assert round(V4["aggregate_index"], 2) == 330.41
    for track in V4["tracks"].values():
        assert track["cases"][track["primary"]]["index"] == track["index"]
        for case in track["cases"].values():
            assert case["index"] == pytest.approx(case["width"] * case["depth"])
            assert case["depth"] == pytest.approx(case["rows"] / case["persons"])
            assert len(case["folds"]) == 5 and len(case["paired_bootstrap_ci"]) >= 5
            assert sum(f["rows"] for f in case["folds"]) == case["rows"]
            assert sum(f["test_persons"] for f in case["folds"]) == case["persons"]
            assert all(f["train_persons"] + f["test_persons"] == case["persons"] for f in case["folds"])
            failed = {k for k, ci in case["paired_bootstrap_ci"].items() if ci["lower_95"] <= 0}
            assert failed == set(case["failed_against"]) and failed and case["status"] == "FAIL"
    e = V4["external_replication"]
    assert e["gates"]["required_comparators"] == "FAIL"
    for name, cohort in e["cohorts"].items():
        assert cohort["overlap_with_train"] == 0
        for mask, row in cohort["masks"].items():
            assert row["parameter_hash_invariant"]
            assert (row["status"] == "PASS") == (name == "NHANES_J" and mask == "full")
    assert V4["GSE11903"]["status"] == "FAIL" and V4["calendar_audit"]["reversals"] == 60


def test_empirical_results_across_surfaces():
    for path in ["README.md", "paper/paper.md", "docs/METHOD.md", "site/index.html", "site/explore.html", "site/paper.html", "site/method.html"]:
        text = (ROOT / path).read_text()
        for claim in ("330.41", "0.8499", "54/72", "+0.5225", "-0.2792", "0.0469", *V4["receipts"].values()):
            assert claim in text, (path, claim)
        if path.endswith(".html"):
            assert text.count('class="badge FAIL"') == 13 and text.count('class="badge PASS"') == 1
            assert text.count('id="empirical"') == 1


def test_release_vocabulary():
    # Digests keep restricted labels out of the public test suite itself.
    blocked = set("""f0aa7845601a36b12a4f b6c4ac412ac882235523 a681287331e48a668d4f 5e8b7dca6576b3fda84a 6546a935e4412c49606b
        eb3681c36fe3a9322079 daa88821eb7252ab3a2d f0f3ee473b3d90664d5e 7b7c4715a3c7f72865b1 3280fd2b6def8d51e45a c94dfa37ff498ab649c4""".split())
    for file in ROOT.rglob("*"):
        if any(p in {".git", ".venv", "build", "dist", "__pycache__", ".ruff_cache", ".pytest_cache"} for p in file.relative_to(ROOT).parts) or not file.is_file():
            continue
        if file.suffix == ".pdf" and shutil.which("pdftotext"):
            text = subprocess.check_output(["pdftotext", file, "-"], text=True)
        else:
            text = file.read_text(errors="replace")
        words = re.findall("[a-z]+", text.lower())
        phrases = set(words) | {a + " " + b for a, b in zip(words, words[1:])}
        assert not any(hashlib.sha256(w.encode()).hexdigest()[:20] in blocked for w in phrases), file
