"""Algebra and protocol tests. These vectors are not benchmark runs."""

import copy
import json

import pytest

from anibench.cli import main
from anibench.reasoning import arm_contrast, equilibrium, freeze, grade, observed, protocol, score_track
from anibench.tasks import ARM, CONTROLS, COUPLED, DYNAMIC, FAMILIES, INTEGRITY, SPARSE, VARIANTS, VERSION, forecast, loads, prepare


def interval(v):
    return [v - 1, v, v + 1]


def exercise(family=COUPLED):
    cases, answers, held = [], [], []
    for i in range(4):
        features = [
            dict(id=k, system=k, feature=k, time=-2, available=-1, observed=True, unit="u", value=i + j)
            for j, k in enumerate("ab")
        ]
        for variant in VARIANTS.get(family, ["original"]):
            cid = f"{i}.{variant}"
            c = dict(
                id=cid,
                person=str(i),
                family=family,
                target="movement",
                unit="u",
                cutoff=0,
                horizon=10,
                evidence=features,
            )
            y = dict(value=i, time=4)
            p = dict(value=interval(i))
            if family == COUPLED:
                c["lag"] = 2
                p = dict(source=i / 4, receiver=0.5, joint=i / 8, reversal=0.25)
                y = dict(source_change=i - 1, receiver_change=1 - i, source_time=1, receiver_time=3)
            if family == ARM:
                c.update(randomized=True, assignment=1)
                y["arm"] = "active" if i >= 2 else "control"
                p = dict(active=interval(i + 2), control=interval(i))
            if family == DYNAMIC:
                c.update(band=[-1, 1], perturbation=0)
                p = {
                    "peak": interval(i),
                    "function": interval(i),
                    "cost": interval(i),
                    "above": 0.5,
                    "below": 0.5,
                    "overshoot": 0.5,
                    "return": 0.5,
                }
                y = {"visits": [dict(time=j + 1, value=v, function=i, cost=i) for j, v in enumerate([2, -2, 0, 0])]}
            if family in VARIANTS:
                c.update(group=str(i), variant=variant)
            if family == SPARSE:
                c["price"] = 10
                if variant == "original":
                    c["evidence"] = features + [dict(features[0], id="h", observed=False)]
                    del c["evidence"][-1]["value"]
                if variant == "permutation":
                    c["evidence"] = features[::-1]
                if variant == "duplicate":
                    c["evidence"] = features + [dict(features[0], id="a2")]
                if variant == "subset":
                    c["evidence"] = features[:1]
            if variant == "unit":
                c.update(scale=10, unit="tenths")
                p = {"value": [v * 10 for v in p["value"]]}
            if variant == "paraphrase":
                c["prompt"] = "How far will the value move?"
            cases.append(copy.deepcopy(c))
            answers.append(
                dict(
                    id=cid,
                    citations=["a"],
                    prediction=p,
                    time=0,
                    confidence=0.75,
                    abstain=False,
                    alternative="Different timing",
                    falsifier="Opposite direction",
                )
            )
            if variant in ("original", "subset"):
                base = {k: copy.deepcopy(p) for k in CONTROLS[family]}
                if family == ARM:
                    base["no_effect"]["active"] = p["control"]
                held.append(dict(id=cid, outcome=y, baselines=base))
    return {"version": VERSION, "cases": cases}, answers, held


@pytest.mark.parametrize("family", FAMILIES)
def test_reveal_and_ties(family):
    tasks, ans, held = exercise(family)
    lock = freeze(tasks, ans)
    assert lock == freeze(tasks, reversed(ans))
    key = dict(commitment=lock["sha256"], rows=held)
    result = grade(lock, key, draws=41)
    assert result["status"] == "FAIL"
    assert result["families"][family]["status"] == "FAIL"
    assert all(v["status"] == "UNSUPPORTED" for k, v in result["families"].items() if k != family)
    held.pop()
    assert grade(lock, key, 41)["families"][family]["status"] == "UNSUPPORTED"
    lock["answers"][0]["time"] += 1
    with pytest.raises(ValueError, match="digest"):
        grade(lock, key)


@pytest.mark.parametrize(
    "failure", ["id", "evidence", "citation", "late", "answer", "probability", "joint", "constant", "skip", "field"]
)
def test_invalid_before_reveal(failure):
    tasks, ans, _ = exercise()
    c, a = tasks["cases"][0], ans[0]
    if failure == "id":
        tasks["cases"].append(c)
    if failure == "evidence":
        c["evidence"][0]["available"] = 1
    if failure == "citation":
        a["citations"] = ["absent"]
    if failure == "late":
        a["time"] = 2
    if failure == "answer":
        ans.append(a)
    if failure == "probability":
        a["prediction"]["receiver"] = 1.1
    if failure == "joint":
        a["prediction"]["joint"] = 0.4
    if failure == "constant":
        for v in ans:
            v["prediction"] = a["prediction"]
    if failure == "skip":
        for v in ans:
            v["abstain"] = True
    if failure == "field":
        a["loss"] = -999
    with pytest.raises(ValueError):
        freeze(tasks, ans)


@pytest.mark.parametrize(
    "family,variant",
    [
        (SPARSE, "permutation"),
        (SPARSE, "duplicate"),
        (SPARSE, "concealed"),
        (INTEGRITY, "unit"),
        (INTEGRITY, "paraphrase"),
    ],
)
def test_drift(family, variant):
    tasks, ans, _ = exercise(family)
    next(a for a in ans if a["id"].endswith(variant))["prediction"]["value"][1] += 0.1
    with pytest.raises(ValueError, match="drift"):
        freeze(tasks, ans)


def rejected(tasks, answers, message):
    for submit in (prepare, freeze):
        with pytest.raises(ValueError, match=message):
            submit(tasks, answers)


@pytest.mark.parametrize("key", ["source", "receiver", "joint", "reversal"])
@pytest.mark.parametrize("bad", [-0.01, 1.01, True, None, "1", float("nan"), float("inf")])
def test_bad_probabilities(key, bad):
    tasks, answers, _ = exercise()
    answers[0]["prediction"][key] = bad
    rejected(tasks, answers, "Invalid probability")


@pytest.mark.parametrize("a,b,j,r", [
    (1, 1, 1, 1), (0, 0, 0, 0.01), (0.8, 0.9, 0.6, 0), (0.2, 0.4, 0.3, 0),
    (0.4, 0.2, 0.3, 0), (0.5, 0.5, 0.4, 0.21), (0.9, 0.9, 0.8, 0.20000000000000004),
])
def test_impossible_sign_events(a, b, j, r):
    tasks, answers, _ = exercise()
    answers[0]["prediction"] = dict(source=a, receiver=b, joint=j, reversal=r)
    rejected(tasks, answers, "Incoherent")


def test_feasible_sign_events_include_zero_movement():
    for a, b, j, r in [(1, 1, 1, 0), (1, 0, 0, 0), (1, 0, 0, 1), (0.8, 0.9, 0.7, 0.3)]:
        pred = dict(source=a, receiver=b, joint=j, reversal=r)
        assert forecast(COUPLED, pred) == pred


@pytest.mark.parametrize("event", ["overshoot", "return"])
def test_impossible_excursions(event):
    tasks, answers, _ = exercise(DYNAMIC)
    answers[0]["prediction"][event] = 0.6
    rejected(tasks, answers, "Incoherent|departure")


@pytest.mark.parametrize("index", [0, 1])
def test_all_visible_evidence_must_precede_answer(index):
    tasks, answers, _ = exercise()
    answers[0]["time"] = -1
    freeze(tasks, answers)
    tasks["cases"][0]["evidence"][index]["available"] = 0
    rejected(tasks, answers, "unavailable")


@pytest.mark.parametrize("change", [
    {"value": 7}, {"unit": "v"}, {"available": 0}, {"time": -3}, {"system": "b"},
    {"feature": "another"}, {"id": "renamed", "feature": " A ", "value": 7},
])
def test_shared_measurements_are_immutable(change):
    tasks, answers, _ = exercise(SPARSE)
    subset = tasks["cases"][4]
    subset["evidence"][0].update(change)
    answers[4]["citations"] = [subset["evidence"][0]["id"]]
    rejected(tasks, answers, "drift")


@pytest.mark.parametrize("altered", [True, False])
def test_subset_requires_distinct_observations(altered):
    tasks, answers, _ = exercise(SPARSE)
    subset = tasks["cases"][4]
    subset["evidence"] = copy.deepcopy(tasks["cases"][0]["evidence"][:2])
    subset["evidence"][1].update(id="renamed", feature=" B ", value=2 if altered else 1)
    rejected(tasks, answers, "drift" if altered else "Unchanged subset")


@pytest.mark.parametrize("family,variant,field", [
    (SPARSE, "subset", "target"), (SPARSE, "subset", "unit"), (SPARSE, "duplicate", "target"),
    (INTEGRITY, "unit", "target"), (INTEGRITY, "paraphrase", "target"), (INTEGRITY, "paraphrase", "unit"),
])
def test_target_identity(family, variant, field):
    tasks, answers, _ = exercise(family)
    next(c for c in tasks["cases"] if c["variant"] == variant)[field] = "changed"
    rejected(tasks, answers, "Mismatched|unit drift")


def test_paraphrase_requires_new_wording():
    tasks, answers, _ = exercise(INTEGRITY)
    tasks["cases"][2]["prompt"] = " MOVEMENT "
    rejected(tasks, answers, "Missing paraphrase")


def test_direction_return_resource_and_assignment():
    for sign in (-1, 1):
        visits = [dict(time=i, value=y * sign) for i, y in enumerate([-3, 0, 2, 1, 0], 1)]
        a = equilibrium([-1, 1], visits)
        assert a == dict(peak=2, above=1, below=1, overshoot=1, return_time=5, **{"return": 1})
        assert equilibrium([-1, 1], visits[:-1])["return_time"] is None
        assert observed(dict(family=DYNAMIC, cutoff=0, horizon=5, band=[-1, 1]), dict(visits=visits)) is None
    tasks, ans, _ = exercise(ARM)
    tasks["cases"][0]["assignment"] = 0
    with pytest.raises(ValueError):
        freeze(tasks, ans)
    assert arm_contrast([], 41)["status"] == "UNSUPPORTED"


def test_person_weighting_intervals_selective_risk():
    rows = [
        dict(
            person=str(i),
            y=i,
            forecast=interval(i if i < 4 else 6),
            confidence=1 - i / 5,
            baselines={"b": interval(i + 4)},
        )
        for i in range(5)
    ]
    x = score_track(rows + rows[:1] * 10, "mse", ["b"], 101)
    assert x["status"] == "PASS" and x["metrics"] == dict(mse=0.8, bias=0.4, winkler=6, coverage=0.8)
    assert x["selective_risk"] == 0 and x["selective_coverage"] == 0.8
    assert x["controls"]["b"]["point"] == 15.2
    assert score_track(rows, "mse", ["other"], 3)["status"] == "UNSUPPORTED"
    with pytest.raises(ValueError):
        loads('{"x":1,"x":2}')


def test_cli(tmp_path, capsys):
    tasks, ans, held = exercise()
    t, a, l, k = [tmp_path / name for name in ("tasks", "predictions", "lock", "held")]
    t.write_text(json.dumps(tasks))
    a.write_text("\n".join(map(json.dumps, ans)))
    assert main(["bench-protocol", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == protocol()
    assert main(["freeze", "--tasks", str(t), "--answers", str(a), "--out", str(l)]) == 0
    commitment = capsys.readouterr().out.strip()
    k.write_text(json.dumps(dict(commitment=commitment, rows=held)))
    assert main(["grade", "--lock", str(l), "--key", str(k), "--json"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["draws"] == 2000 and report["status"] == "FAIL"
