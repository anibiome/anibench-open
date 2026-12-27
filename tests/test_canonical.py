"""Adversarial representations of public design descriptions."""

import json
from pathlib import Path

import pytest

from anibench import score
from anibench.canonical import canonical_name, canonicalize
from anibench.plan import resources
from anibench.studies import check, load, studies


def test_frozen_catalogue():
    locked = json.loads((Path(__file__).parent / "fixtures/design-v4.json").read_text())
    assert len(locked) == len(studies()) == 104
    for s in studies():
        result = score(s)
        actual = [result[k] for k in ("observe", "intervene", "whole", "width", "depth", "bridge")]
        for new, old in zip(actual + list(resources(s)), locked[s["id"]], strict=True):
            if old is None:
                assert new is None
            else:
                assert new == pytest.approx(old, abs=1e-12, rel=0), s["id"]


def test_identity_and_order():
    card = load("ch-linked")
    assert canonical_name(" ＨＢ ") == canonical_name("haemoglobin")
    x = card["layers"][0]
    x["analytes"] = ["Hb", " ALT "]
    alias = dict(x, assay="  PROTEOMICS\u00a0 panel ", analytes=["alanine aminotransferase", "Hgb", "hb"])
    other = dict(card, layers=[alias, *reversed(card["layers"])])
    assert score(card) == score(other) and resources(card) == resources(other)
    assert canonicalize(other) == canonicalize(card)
    assert x["analytes"] == ["Hb", " ALT "]


def test_composite_and_duplicate_events():
    card = load("vital")
    before = score(card), resources(card)
    row = next(x for x in card["layers"] if "Frailty index" in x["assay"])
    row.update(assay="FI-36", features=36)
    assert (score(card), resources(card)) == before
    row.pop("kind")
    row.pop("assay_id")
    assert (score(card), resources(card)) == before
    other = load("ipop-106")
    other["episodes"] *= 2
    assert check(other)
    with pytest.raises(ValueError, match="Duplicate episode"):
        score(other)


def test_disjoint_arm_rows_and_split_visits():
    s = load("ch-linked")
    s["design"] = {"randomised": True, "arms": [dict(n=50, gives=["A"]), dict(n=50, gives=[])]}
    for x in s["layers"]:
        x["n"] = 100
    split = dict(s, layers=[dict(x, n=50, arms=[a], days=[d]) for x in s["layers"] for a in (1, 2) for d in (0, 90)])
    assert score(s) == score(split)
    assert resources(s) == resources(split)


@pytest.mark.parametrize("edit", [dict(features=42), dict(n=40), dict(eigenvalues=[2, 3]), dict(linked=False)])
def test_no_conflicting_copies(edit):
    s = load("ch-linked")
    s["layers"].append(dict(s["layers"][0], **edit))
    assert check(s)
    for fn in (score, resources):
        with pytest.raises(ValueError, match="Contradictory"):
            fn(s)
