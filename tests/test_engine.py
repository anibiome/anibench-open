"""What the score must and must not do."""
import copy
import json
import random
from importlib.resources import files
from pathlib import Path

import pytest

from anibench import arm_model, design_credit, score
from anibench.engine import DOSE, INTERVENE, OBSERVE, questions, reference, steps
from anibench.plan import improve
from anibench.studies import check, load, standard, studies

CARDS = {s["id"]: s for s in studies()}
REAL = [s for s in CARDS.values() if s["status"] != "hypothetical"]


def flat(x):
    return json.dumps(x, sort_keys=True)


@pytest.mark.parametrize("s", CARDS.values(), ids=CARDS)
def test_every_card_is_valid_and_bounded(s):
    assert check(s) == []
    for level in (1, 2, 3, 4):
        x = score(s, level)
        for v in (x["whole"], x["observe"], x["intervene"] or 0, *x["families"].values()):
            assert 0 <= v <= 1
        assert x["whole"] <= score(s, max(1, level - 1))["whole"] + 1e-12


def test_a_copied_assay_adds_exactly_nothing():
    assert flat(score(CARDS["ch-copied"])) == flat(score(CARDS["ch-linked"]))


def test_different_people_in_each_panel_lose_every_link():
    x = score(CARDS["ch-unlinked"])["families"]
    assert x["between"] == x["change"] == 0 and score(CARDS["ch-linked"])["families"]["between"] > 0


def test_two_people_teach_nothing_across_people():
    x = score(CARDS["ch-two"])["families"]
    assert x["within"] == x["between"] == 0


def test_five_people_fall_behind_when_the_effects_are_smaller():
    """Five fully measured people learn about large effects only, so the average over sizes puts them behind iPOP."""
    assert score(CARDS["ch-five"])["observe"] < score(CARDS["ipop-106"])["observe"]
    assert score(CARDS["ch-five"], 2)["observe"] < score(CARDS["ipop-106"], 2)["observe"] * .6
    assert score(CARDS["ch-five"], 4)["observe"] < score(CARDS["ipop-106"], 4)["observe"] * .55


def test_mice_and_cells_score_zero():
    assert score(CARDS["ch-mouse"])["whole"] == score(CARDS["ch-cells"])["whole"] == 0


def test_the_name_and_sponsor_do_not_matter():
    s = CARDS["elite"]
    assert flat(score({**s, "id": "x", "name": "Someone else's trial", "group": "landmark", "url": "", "status": "completed"})) == flat(score(s))


def test_an_observational_study_is_not_penalised_on_observe():
    trial = CARDS["calerie-2"]
    cohort = {k: v for k, v in trial.items() if k != "design"}
    assert score(cohort)["observe"] == score(trial)["observe"] and score(cohort)["intervene"] is None


def test_ipop_leads_geef_on_observe_and_geef_is_scored_on_intervene():
    ipop, geef = score(CARDS["ipop-106"]), score(CARDS["geef"])
    assert ipop["observe"] > geef["observe"] and ipop["person_depth"] > geef["person_depth"]
    assert ipop["intervene"] is None and geef["intervene"] > 0


def test_result_never_enters_the_score():
    s = CARDS["do-health"]
    assert flat(score({**s, "result": "large effect"})) == flat(score({**s, "result": "no effect"}))


@pytest.mark.parametrize("s", REAL, ids=[s["id"] for s in REAL])
def test_more_people_never_hurt(s):
    more = copy.deepcopy(s)
    more["n"] *= 2
    for x in more["layers"]:
        x["n"] *= 2
    for a in more.get("design", {}).get("arms", []):
        a["n"] *= 2
    assert score(more)["whole"] >= score(s)["whole"]


def nested(n):
    """A trial with a small panel four times, and a wide one once in a few of the same people."""
    return {"n": n, "layers": [{"system": "metabolome", "features": 150, "n": n, "days": [0, 30, 90, 180]},
                               {"system": "metabolome", "features": 1500, "n": round(.015 * n), "days": [0]},
                               {"system": "clinical", "features": 40, "n": n, "days": [0, 180]}],
            "design": {"randomised": True, "arms": [{"n": n / 2, "gives": ["A"]}, {"n": n / 2, "gives": []}]}}


def test_a_second_assay_of_the_same_system_never_hurts():
    seen = [score(nested(n)) for n in (100, 1000, 2000, 10_000, 100_000)]
    for family in seen[0]["families"]:
        values = [x["families"][family] for x in seen]
        assert values == sorted(values)
    for n, x in zip((100, 1000, 2000, 10_000, 100_000), seen):
        s = nested(n)
        for one in (0, 1):
            fewer = score({**s, "layers": [y for i, y in enumerate(s["layers"]) if i != one]})
            assert all(x["families"][f] >= fewer["families"][f] - 1e-12 for f in x["families"])


def arms(*groups, **k):
    return {"randomised": True, "arms": [{"n": 50, "gives": g} for g in groups], **k}


def credits(design, tau=.25, noise=.5):
    return design_credit(arm_model(design), tau, noise)


def asked(design):
    return {k for k, v in credits(design).items() if v > 0}


def test_which_questions_a_design_can_ask():
    assert asked(arms([], ["a"])) == {"first"}
    assert asked(arms([], ["a"], ["b"])) == {"first", "second"}
    assert asked(arms([], ["a"], ["b"], ["a", "b"])) == {"first", "second", "interaction"}
    assert asked(arms([], ["a", "b"])) == {"first"}                               # one pill is one treatment
    assert asked({"randomised": False, "arms": [{"n": 9, "gives": ["a"]}]}) == {"first"}
    assert asked({"randomised": True, "arms": [{"n": 120, "gives": ["x"], "adaptive": True}, {"n": 80, "gives": []}]}) == {"policy"}
    assert credits(arms([], ["a"], ["a"])) == credits({"randomised": True, "arms": [{"n": 50, "gives": []}, {"n": 100, "gives": ["a"]}]})


def test_a_shared_background_treatment_is_not_free():
    """Writing "water" next to every arm must change nothing. Found in an outside audit: it used to raise a trial's score."""
    for fair in (True, False):
        plain = {"randomised": fair, "arms": [{"n": 100, "gives": ["a"]}, {"n": 100, "gives": []}]}
        water = {"randomised": fair, "arms": [{"n": 100, "gives": ["a", "water"]}, {"n": 100, "gives": ["water"]}]}
        assert credits(plain) == pytest.approx(credits(water), abs=1e-12)
    big = credits({"randomised": True, "arms": [{"n": 1e9, "gives": ["m", "a"]}, {"n": 1e9, "gives": ["m"]}]})
    assert big["first"] == pytest.approx(1, abs=1e-6) and big["second"] == 0


def total(design):
    return sum(credits(design).values())


@pytest.mark.parametrize("n", [16, 50, 400, 5000])
@pytest.mark.parametrize("groups", [[[], ["a"]], [["m", "a"], ["m", "b"]], [[], ["a"], ["b"]], [[], ["a"], ["b"], ["a", "b"]], [["a"], ["b"], ["c"]]])
def test_randomising_never_hurts(groups, n):
    """The error this replaced: ELITE scored higher when its randomised groups were ignored."""
    trial = {"randomised": True, "arms": [{"n": n, "gives": g} for g in groups]}
    assert total(trial) >= total({**trial, "randomised": False}) - 1e-12


@pytest.mark.parametrize("s", [s for s in REAL if s.get("design", {}).get("randomised")], ids=lambda s: s["id"])
def test_every_real_trial_gains_from_its_randomisation(s):
    assert score(s)["intervene"] >= score({**s, "design": {**s["design"], "randomised": False}})["intervene"]


def test_a_trial_with_k_groups_answers_k_minus_1_comparisons():
    """An outside audit, 22 December 2026: nested trials earned credit for an interaction they could not see."""
    nested = arms([], ["diet"], ["diet", "tea"])
    assert asked(nested) == {"first", "second"}
    assert asked(arms(["a"], ["b"])) == {"first"} and asked(arms(["a"], ["b"], ["a", "b"])) == {"first", "second"}
    for s in REAL:
        d = s.get("design") or {}
        m = arm_model(d)
        if m and len(m["n"]) > 1:
            assert sum(k != "drift" for k in m["kinds"]) <= len(m["n"]) - 1, s["id"]


def test_naming_the_control_does_not_help():
    """From the same audit: calling the untreated arm "placebo" raised a score by 70%."""
    rng = random.Random(4)
    for _ in range(400):
        k, equal = rng.choice([2, 3, 4]), rng.random() < .3
        sizes = [100] + [100 if equal else rng.choice([25, 50, 75, 100, 150, 200, 400]) for _ in range(k - 1)]
        gives = [[]] + rng.choice([[["a"], ["b"], ["a", "b"]], [["a"], ["b"], ["c"]], [["a"], ["a", "b"], ["a", "b", "c"]]])[:k - 1]
        most = 1 if k == 2 or equal else 1.07                                     # docs/METHOD.md gives these limits
        for noise in (.5, 5, 50):
            plain, named = (sum(credits({"randomised": True, "arms": [{"n": n, "gives": g or control} for n, g in zip(sizes, gives)]}, noise=noise).values())
                            for control in ([], ["placebo"]))
            assert named <= plain * most + 1e-9, (sizes, gives, noise)
    card = {"id": "x", "name": "x", "status": "draft", "n": 9, "layers": [], "design": {"randomised": True, "arms": [{"n": 9, "gives": ["Placebo capsule"]}]}}
    assert "leave 'gives' empty" in check(card)[0]


def test_an_assay_done_in_one_group_cannot_compare_groups():
    s = {"id": "x", "n": 100, "layers": [{"system": "proteome", "assay": "p", "features": 3000, "n": 50, "days": [0, 30]}],
         "design": {"randomised": True, "arms": [{"n": 50, "gives": ["a"]}, {"n": 50, "gives": []}]}}
    control = copy.deepcopy(s)
    control["layers"][0]["arms"] = [2]
    assert score(s)["intervene"] > 0 and score(control)["intervene"] == 0 and score(control)["observe"] == score(s)["observe"]
    alone = {**copy.deepcopy(control), "n": 50, "design": {"randomised": False, "arms": [{"n": 50, "gives": ["a"]}]}}
    del alone["layers"][0]["arms"]
    control["layers"][0]["arms"] = [1]                                            # the same as a trial without a control group
    assert score(control)["intervene"] == pytest.approx(score(alone)["intervene"])
    assert not check({**control, "name": "x", "status": "draft"})
    control["layers"][0]["arms"] = [3]
    assert "counted from 1" in check({**control, "name": "x", "status": "draft"})[0]


def proteins(*groups, randomised=True):
    n = sum(size for size, _ in groups)
    return {"id": "x", "n": n, "layers": [{"system": "proteome", "features": 7000, "days": [0, 180]}],
            "design": {"randomised": randomised, "arms": [{"n": size, "gives": g} for size, g in groups]}}


def intervene(*groups, **k):
    return score(proteins(*groups, **k))["intervene"]


def test_a_token_control_group_is_not_a_control_group():
    """A second audit, 22 December 2026: 1 untreated and 10,000 treated people beat a trial of 250 against 250."""
    fair = intervene((250, []), (250, ["a"]))
    assert fair > 4 * intervene((1, []), (10_000, ["a"])) and fair > 4 * intervene((10_000, ["a"]), randomised=False)
    assert 0 <= intervene((1, []), (10_000, ["a"])) - intervene((10_000, ["a"]), randomised=False) < .05 * fair      # one control adds almost nothing
    assert intervene((250, []), (250, ["a"])) > intervene((400, []), (100, ["a"])) and intervene((250, []), (250, ["a"])) > intervene((100, []), (400, ["a"]))


def test_splitting_a_trial_by_sex_adds_nothing():
    one = intervene((100, []), (100, ["a"]))
    assert intervene((50, []), (50, ["a"]), (50, []), (50, ["a"])) == pytest.approx(one)


@pytest.mark.parametrize("s", [s for s in REAL if len(s.get("design", {}).get("arms", [])) > 1], ids=lambda s: s["id"])
def test_the_spelling_of_a_treatment_does_not_matter(s):
    drug = lambda g: DOSE.sub("", g)                 # the dose stays with its drug
    names = sorted({drug(g) for a in s["design"]["arms"] for g in a.get("gives", [])})
    for new in (names[::-1], names[1:] + names[:1]):
        other = copy.deepcopy(s)
        for a in other["design"]["arms"]:
            a["gives"] = [new[names.index(drug(g))] + g[len(drug(g)):] for g in a.get("gives", [])]
        assert score(other)["intervene"] == pytest.approx(score(s)["intervene"], rel=1e-9)


def test_cards_cannot_hide_a_placebo_or_overfill_an_arm():
    def said(gives=("a",), **layer):
        return check({"id": "x", "name": "x", "status": "draft", "n": 200, "layers": [{"system": "proteome", "features": 9, **layer}],
                      "design": {"randomised": True, "arms": [{"n": 100, "gives": list(gives)}, {"n": 100, "gives": []}]}})
    for g in ("oral placebo", "matched Placebo", "saline sham", "waitlist control", "wait-list", "control", "control group", "usual care"):
        assert "leave 'gives' empty" in said([g])[0], g
    for g in ("intensive glucose-control programme", "controlled diet", "blood pressure control by nurses", "rapamycin"):
        assert said([g]) == [], g
    assert "more people had the assay" in said(n=200, arms=[2])[0] and "each once" in said(n=100, arms=[2, 2])[0] and said(n=100, arms=[2]) == []


def test_the_main_score_is_the_average_over_effect_sizes():
    s = CARDS["geef"]
    assert score(s)["whole"] == pytest.approx(sum(score(s, k)["whole"] for k in (1, 2, 3, 4)) / 4)


def test_a_factorial_beats_the_same_two_drugs_in_one_pill():
    assert score(CARDS["ch-factorial"])["intervene"] > 2 * score(CARDS["ch-combo"])["intervene"]


def test_steps_do_not_overlap():
    assert steps([0, 7, 14, 21, 28], 2, 14) == 4 and steps([0, 7, 14, 21, 28], 14, 60) == 2
    assert steps([0, 1, 100], 60, 200) == 1 and steps([0], 0.5, 2) == 0


def test_improve_reports_real_scores():
    s = CARDS["ipop-106"]
    best = improve(s)[0]
    assert best["gain"] > 0 and best["whole"] == pytest.approx(score(s)["whole"] + best["gain"])


def test_bad_cards_are_explained():
    s = copy.deepcopy(load("geef"))
    s["layers"][0]["n"], s["layers"][1]["system"] = 9999, "aura"
    s["design"]["arms"][0]["n"] = 5000
    assert len(check(s)) == 3
    assert check({"id": "x"})


# ---- designs a sceptic will try. Each one once earned too much.

ALL = [s["id"] for s in reference()["systems"]]


def sceptic(n, days, systems=("transcriptome", "proteome", "metabolome", "clinical"), features=None, arms=None, **design):
    usual = {s["id"]: s["standard"]["features"] for s in reference()["systems"]}
    card = {"id": "x", "name": "x", "status": "hypothetical", "n": n,
            "layers": [{"system": s, "assay": s, "features": features or usual[s], "days": [0] if s == "genome" else days} for s in systems]}
    return card | ({"design": {"randomised": True, "arms": [{"n": k, "gives": g} for k, g in arms], **design}} if arms else {})


def test_one_person_cannot_beat_a_trial():
    alone = score(sceptic(1, {"every": 1, "for": 364}, ALL, arms=[(1, ["a"]), (1, [])], crossover=True))
    assert alone["intervene"] < .2 * score(load("direct-plus"))["intervene"] and alone["observe"] < .002


def test_two_doses_are_one_treatment():
    plain = score(sceptic(200, [0, 56], arms=[(100, ["a"]), (100, [])]))["intervene"]
    for low, high in (("a 1 mg", "a 1.01 mg"), ("a @ low", "a @ high")):
        assert score(sceptic(200, [0, 56], arms=[(67, [low]), (67, [high]), (66, [])]))["intervene"] < 1.05 * plain
    assert score(sceptic(200, [0, 56], arms=[(100, ["a 1 mg"]), (100, ["a 9 mg"])]))["intervene"] == pytest.approx(plain)    # the dose is the question


def test_samples_on_one_day_are_one_visit():
    arms = [(50, ["a"]), (50, [])]
    many = sceptic(100, [-i / 20 for i in range(10)] + [56 - i / 20 for i in range(10)], arms=arms)
    assert score(many)["intervene"] == pytest.approx(score(sceptic(100, [0, 56], arms=arms))["intervene"], rel=.02) or \
        score(many)["intervene"] <= score(sceptic(100, [-1, 0, 56], arms=arms))["intervene"] + 1e-9


def test_a_crossover_needs_a_sample_in_every_period():
    arms = [(50, ["a"]), (50, [])]
    assert score(sceptic(50, [0, 28], arms=arms, crossover=True))["intervene"] == 0
    assert score(sceptic(50, [0, 28, 56], arms=arms, crossover=True))["intervene"] > 0


def test_a_few_markers_do_not_read_the_genome():
    assert score(sceptic(1000, [0], ("genome",), features=20))["person_depth"] < 1e-5


def test_taking_the_pill_is_not_a_response():
    arms = [(500, ["a"]), (500, [])]
    assert score(sceptic(1000, [0, 56], ("exposure",), arms=arms))["intervene"] == 0


def test_assays_ten_years_apart_are_not_linked():
    card = sceptic(1000, [0], ("proteome", "clinical"))
    near = score(card)["families"]["between"]
    card["layers"][1]["days"] = [3650]
    assert near > 0 and score(card)["families"]["between"] == 0


def test_depth_counts_how_often_a_person_was_read():
    ipop, elite = (score(load(i))["depth_repeats"] for i in ("ipop-106", "elite"))
    assert elite["1"] > ipop["1"] and ipop["3"] > elite["3"] and ipop["6"] > elite["6"]
    for s in studies():
        r = score(s)["depth_repeats"]
        assert r["1"] >= r["3"] >= r["6"] >= r["10"]


def test_personal_care_for_everyone_is_not_a_comparison():
    both = {"randomised": True, "arms": [{"n": 30, "gives": [], "adaptive": True}, {"n": 31, "gives": ["a"], "adaptive": True}]}
    assert arm_model(both)["kinds"] == ["main", "drift"]
    one = {"randomised": True, "arms": [{"n": 30, "gives": []}, {"n": 31, "gives": ["a"], "adaptive": True}]}
    assert "policy" in arm_model(one)["kinds"]


# ---- v3.1 frontier audit invariants: every break from the deep hostile audit stays permanently closed.

def test_post_only_assays_earn_zero_personal_credit():
    """Without a baseline measurement (before == 0), a study cannot answer who responds from baseline."""
    post_only = sceptic(200, [180], ("proteome",), arms=[(100, ["a"]), (100, [])])
    with_base = sceptic(200, [0, 180], ("proteome",), arms=[(100, ["a"]), (100, [])])
    assert score(post_only)["families"]["personal"] == 0.0
    assert score(with_base)["families"]["personal"] > 0.0


def test_change_steps_are_symmetric_and_never_fabricate_phantom_lags():
    """Two assays on different schedules must only score genuinely co-timed change steps, symmetrically."""
    a = {"id": "a", "n": 500, "layers": [{"system": "epigenome", "features": 850000, "days": [0, 548]},
                                         {"system": "microbiome", "features": 1000, "days": [0, 183]}]}
    b = {"id": "b", "n": 500, "layers": [{"system": "epigenome", "features": 850000, "days": [0, 183]},
                                         {"system": "microbiome", "features": 1000, "days": [0, 548]}]}
    assert score(a)["lags"] == score(b)["lags"]
    assert score(a)["lags"]["year"] == 0.0 and score(a)["lags"]["season"] == 0.0


def test_together_requires_post_treatment_alignment_and_discounts_post_only():
    aligned = sceptic(200, [0, 180], ("proteome", "metabolome"), arms=[(100, ["a"]), (100, [])])
    unaligned = {"id": "u", "n": 200, "design": {"randomised": True, "arms": [{"n": 100, "gives": ["a"]}, {"n": 100, "gives": []}]},
                 "layers": [{"system": "proteome", "features": 5400, "days": [0, 3650]},
                            {"system": "metabolome", "features": 250, "days": [0, 7]}]}
    post_only = sceptic(200, [180], ("proteome", "metabolome"), arms=[(100, ["a"]), (100, [])])
    assert score(unaligned)["families"]["together"] == 0.0
    assert score(aligned)["families"]["together"] > score(post_only)["families"]["together"] > 0.0


def test_longer_trials_beat_acute_trials_with_same_visit_count():
    """Two days and one year must not score the same on Intervene."""
    short = sceptic(100, [0, 1, 2], ("clinical", "proteome"), arms=[(50, ["a"]), (50, [])])
    long = sceptic(100, [0, 180, 365], ("clinical", "proteome"), arms=[(50, ["a"]), (50, [])])
    assert score(long)["intervene"] > 1.5 * score(short)["intervene"]


@pytest.mark.parametrize("n", [10, 20, 30, 50, 100])
def test_two_arm_rct_beats_uncontrolled_even_at_small_n(n):
    one = sceptic(n, [0, 180], ("proteome", "metabolome"), arms=[(n, ["a"])], randomised=False)
    two = sceptic(n, [0, 180], ("proteome", "metabolome"), arms=[(n // 2, ["a"]), (n - n // 2, [])], randomised=True)
    assert score(two)["intervene"] > score(one)["intervene"]


def test_simultaneity_kernel_decays_smoothly_with_time_gap():
    def between_at(gap):
        card = {"id": "g", "n": 500, "layers": [{"system": "proteome", "features": 5400, "days": [0]},
                                                {"system": "clinical", "features": 40, "days": [gap]}]}
        return score(card)["families"]["between"]
    assert between_at(0) > between_at(30) > between_at(180) > between_at(400) == 0.0


def test_tiny_panels_cannot_exploit_huge_reference_universes():
    """4 CpGs, 50 bulk RNAs, 13 gut taxa and 1 cytokine must remain small fractions of their full systems."""
    assert score(sceptic(500, [0], ("epigenome",), features=4))["systems"]["epigenome"] < 0.01
    assert score(sceptic(500, [0], ("transcriptome",), features=50))["systems"]["transcriptome"] < 0.12
    assert score(sceptic(500, [0], ("microbiome",), features=13))["systems"]["microbiome"] < 0.20
    assert score(sceptic(500, [0], ("immune",), features=1))["systems"]["immune"] < 0.10


def test_a_phone_only_trial_does_not_beat_the_best_real_study():
    """A made-up trial with only a phone must stay below the best real study on every bench, including Intervene."""
    best = {b: max(score(s)[b] or 0 for s in CARDS.values() if standard(s)) for b in ("observe", "intervene", "whole")}
    phone = score(CARDS["ch-phone"])
    assert phone["whole"] < .9 * best["whole"] and phone["observe"] < .9 * best["observe"] and phone["intervene"] < .9 * best["intervene"]


def test_a_family_score_is_the_plain_average_of_its_questions():
    x = score(CARDS["vital"], 1)
    assert x["families"]["change"] == pytest.approx(sum(x["lags"].values()) / len(x["lags"]))
    for f in ("response", "together", "personal"):
        assert x["families"][f] == pytest.approx(sum(c[f] for c in x["contrasts"].values()) / len(x["contrasts"])) and x["families"][f] > 0


def test_every_question_counts_the_same():
    """Families once counted the same, so one link between two systems weighed 7.5 times less than one system."""
    count = questions()
    assert count == {"within": 16, "between": 120, "change": 105, "response": 14, "together": 91, "personal": 14}
    for s in CARDS.values():
        x = score(s)
        for bench, families in (("observe", OBSERVE), ("intervene", INTERVENE)):
            if x[bench] is not None:
                assert x[bench] == pytest.approx(sum(count[f] * x["families"][f] for f in families) / sum(count[f] for f in families))


def test_links_carry_a_study_that_was_built_for_them():
    """The body as one system: in the leading cohort most of the score comes from pairs of systems."""
    count, lead = questions(), max((s for s in CARDS.values() if standard(s)), key=lambda s: score(s)["observe"])
    f = score(lead)["families"]
    links = count["between"] * f["between"] + count["change"] * f["change"]
    assert links > count["within"] * f["within"]


def test_depth_in_the_same_people_beats_the_same_assays_in_different_people():
    together = sceptic(1000, [0], ALL)
    apart = copy.deepcopy(together)
    for i, x in enumerate(apart["layers"]):
        x["cohort"] = str(i)
    assert score(together)["observe"] > 2 * score(apart)["observe"]               # the links are worth more than all 16 systems alone


def test_no_card_loses_an_assay():
    """Every reported assay counts. Removing one on purpose means changing its number in tests/assays.json, in plain sight."""
    locked = json.loads((Path(__file__).parent / "assays.json").read_text())
    now = {i: len(s["layers"]) for i, s in CARDS.items()}
    assert {i: (n, now.get(i, 0)) for i, n in locked.items() if now.get(i, 0) < n} == {}
    assert set(now) == set(locked), "add new cards to tests/assays.json"


def test_the_check_on_real_people_says_what_it_is():
    """The people a small study is judged on must not be in that study, a trivial formula stands beside the score,
    and matched-cost linkage/visit designs isolate where AniBench beats the trivial baseline."""
    val = json.loads(files("anibench").joinpath("data", "validation.json").read_text())
    assert val["observe"]["people_reference"] >= 40 and val["observe"]["people_tested"] >= 40
    assert val["observe"]["matched_between_rho"] >= 0.9 and val["observe"]["matched_linkage_gain"] >= 4.0
    for v in (val["observe"], val["intervene"]):
        assert v["rho_low"] > .4 and 0 < v["rho_trivial"] < 1 and v["designs_tested"] == len(v["designs"])
