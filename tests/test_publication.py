"""Adversarial card validation, calendar boundaries and publication consistency."""
import json
import math
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

from anibench import constants, reference, score
from anibench.engine import samples, visit_days
from anibench.geometry import capacity, effective_dimension
from anibench.plan import improve, options, resize, resources
from anibench.studies import check, load

ROOT = Path(__file__).resolve().parents[1]


def test_measured_and_borrowed_rms_match_the_reference():
    t = constants()["tau_within"]
    names = dict(immune="cytokines", microbiome="gut", metabolome="metabolites", proteome="proteins", transcriptome="rna")
    for system in reference()["systems"]:
        name = names.get(system["id"], system["id"])
        assert system["rms_correlation"] == t["measured"].get(name, t["value"])
        for size in (2, 6):
            r = system["rms_correlation"]
            matrix = np.eye(size) * (1 - r) + r
            assert capacity(system, size) == pytest.approx(effective_dimension(list(map(float, np.linalg.eigvalsh(matrix)))))


def test_spectrum_cannot_create_more_dimensions_than_unique_identifiers():
    layer = dict(system="clinical", features=300, analytes=["ALT", " alt "], eigenvalues=[1, 1, 1])
    assert score(dict(n=12, layers=[layer]))["width"] == 1
    assert score(dict(n=12, layers=[dict(layer, kind="questionnaire", eigenvalues=[0])]))["width"] == 0


def test_elapsed_horizons_precede_rounding():
    for h in (1, 28, 180, 365):
        assert samples([0, h - .001], 1, h) == (1, 0)
        assert samples([0, h - .001, h, h + .2, h + .8], 1, h) == (1, 2)
    assert score(load("acute-exercise-ipop"))["intervene"] == 0
    assert score(load("predict-1"))["intervene"] > 0
    assert visit_days({"days": {"every": .1, "for": .3}}) == pytest.approx([0, .1, .2, .3])
    assert len(visit_days({"days": {"every": 1, "for": 4010}})) == 4011


def test_partial_duplicate_days_and_unpriced_changes():
    first = load("ch-linked")["layers"][0]
    card = dict(n=100, layers=[first, dict(first, days=[90, 180])])
    assert resources(card) == resources(dict(n=100, layers=[dict(first, days=[0, 90, 180])]))
    units = constants()["assay_units"]
    units["clinical"]["usd"] = 0
    row = next(r for r in improve(card, units=units) if r["change"] == "Add blood tests")
    assert row["voi_per_1k"] is None and row["voi_per_hour"] > 0 and row["efficiency"] == 0


def test_plans_preserve_people_and_arm_eligibility():
    for n in (1, 2, 3, 5, 13, 111):
        for name in ("ch-linked", "fefifo", "ipop-106"):
            card = resize(load(name), n)
            for label, candidate in options(card):
                assert not check(candidate), (name, label, check(candidate))
                if label.startswith("Double"):
                    assert [e["n"] for e in candidate.get("episodes", [])] == [2 * e["n"] for e in card.get("episodes", [])]


def test_validation_record_rank_correlations():
    data = json.loads((ROOT / "src/anibench/data/validation.json").read_text())
    for key in ("observe", "intervene"):
        bench = data[key]
        rows = bench["designs"]

        def rank(k):
            values = np.array([r[k] for r in rows])
            ordered = np.sort(values)
            return [np.where(ordered == x)[0].mean() for x in values]

        for column, field in [("score", "rho"), ("trivial", "rho_trivial")]:
            rho = np.corrcoef(rank("recovered"), rank(column))[0, 1]
            assert round(rho, 2) == bench[field]
        if key == "observe":
            rows = [r for r in rows if r["people"] == bench["people_tested"] and r["systems"] == 6 and r["features"] is None]
            assert len(rows) == bench["matched_designs"]
            assert len(set(rank("trivial"))) == 1
            assert np.corrcoef(rank("recovered_between"), rank("between_score"))[0, 1] == pytest.approx(bench["matched_between_rho"])
            best = max((r for r in rows if r["linked"]), key=lambda r: r["recovered_between"])
            unlinked, = (r for r in rows if not r["linked"])
            assert best["visits"] == unlinked["visits"] == 7
            assert round(best["recovered_between"] / unlinked["recovered_between"], 1) == bench["matched_linkage_gain"]


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node")
def test_malformed_inputs_and_valid_cards_match_in_both_languages():
    s = load("ch-linked")
    layer = s["layers"][0]
    bad = [None, [], {}, *[dict(s, **change) for change in (
        {"n": 0}, {"n": 1.1}, {"n": 2**53}, {"name": {}}, {"layers": [None]}, {"layers": {}}, {"episodes": [{}]},
        {"design": None}, {"design": {"arms": [None]}}, {"design": {"arms": [{"n": 4}]}}, {"design": {"randomised": "false"}},
        {"design": {"arms": [{"n": 100, "gives": []}, {"n": 1, "gives": ["A"]}]}},
    )], *[dict(s, layers=[dict(layer, **change)]) for change in (
        {"n": None}, {"assay": {}}, {"features": .4}, {"system": []}, {"days": {"for": 1, "every": 1e-300}},
        {"days": {"from": None, "every": 1, "for": 3}}, {"days": [True]}, {"evidence": []}, {"cohort": {}},
    )]]
    valid = [load("acute-exercise-ipop"), load("predict-1"), dict(s, layers=[dict(layer, days={"every": .1, "for": .3})])]
    assert all(check(c) for c in bad)
    assert not any(check(c) for c in valid)
    code = """
    import {check} from "./site/studies.mjs";
    import {score} from "./site/engine.mjs";
    let buf=""; for await(const chunk of process.stdin) buf+=chunk;
    const {bad,valid,ref,con}=JSON.parse(buf);
    console.log(JSON.stringify([bad.every(s=>check(s,ref).length>0),
      valid.map(s=>[check(s,ref),score(s,ref,con)])]));
    """
    out = subprocess.check_output(["node", "--input-type=module", "-e", code], text=True, cwd=ROOT,
                                  input=json.dumps(dict(bad=bad, valid=valid, ref=reference(), con=constants())))
    rejected, rows = json.loads(out)
    assert rejected
    for s, (errors, result) in zip(valid, rows, strict=True):
        assert not errors
        for k in ("whole", "observe", "width", "depth", "bridge", "coherence"):
            assert math.isclose(result[k], score(s)[k], abs_tol=1e-12, rel_tol=1e-12)


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node")
def test_catalogue_uploads_and_local_targets():
    subprocess.run(["node", "tests/site-smoke.mjs", "--offline"], check=True, cwd=ROOT)

