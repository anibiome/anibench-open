"""The formula says how much a study should teach. Here we run the studies and measure how much they did."""
import numpy as np
import pytest

from anibench import arm_model, design_credit
from anibench.engine import constants, credit, flat_constants, precision, shared, spare

C = flat_constants()
RUNS = 20000


def learned(truth, estimate):
    """Share of the prior variance removed by the best linear use of the estimate."""
    return np.corrcoef(truth, estimate)[0, 1] ** 2


@pytest.mark.parametrize("n,icc,days", [(20, .4, [0, 30]), (100, .7, [0, 30, 60]), (400, .2, [-10, 0, 30, 60, 90]), (60, .0, [0, 30])])
def test_treatment_effect(n, icc, days):
    rng = np.random.default_rng(1)
    tau, pre, post = C["tau_effect"], sum(d <= 0 for d in days), sum(d > 0 for d in days)
    effect = rng.normal(0, tau, RUNS)

    def arm_mean(shift):      # arm averages of the baseline and follow-up means, unit total variance per measurement
        person = rng.normal(0, np.sqrt(icc / n), RUNS)
        return person + rng.normal(0, np.sqrt((1 - icc) / (n * pre)), RUNS), person + shift + rng.normal(0, np.sqrt((1 - icc) / (n * post)), RUNS)
    b1, f1 = arm_mean(effect)
    b0, f0 = arm_mean(0)
    slope = icc / (icc + (1 - icc) / pre)                       # baseline adjustment
    estimate = (f1 - f0) - slope * (b1 - b0)
    assert learned(effect, estimate) == pytest.approx(credit(n / 2 / precision(icc, pre, post, False), tau), abs=.015)


@pytest.mark.parametrize("n,noise", [(1, .001), (3, .01), (31, .3), (300, .3)])
def test_people_respond_differently(n, noise):
    """However closely one person is watched, one person is a poor guide to the average response."""
    rng, tau, own = np.random.default_rng(5), C["tau_effect"], C["tau_personal"]
    effect = rng.normal(0, tau, RUNS)
    estimate = effect + rng.normal(0, own / np.sqrt(n), RUNS) + rng.normal(0, np.sqrt(noise / n), RUNS)
    assert learned(effect, estimate) == pytest.approx(credit(n / (noise + own ** 2), tau), abs=.015)


@pytest.mark.parametrize("people,steps", [(1, 365), (10, 100), (106, 6), (1000, 1)])
def test_one_person_followed_forever_is_one_person(people, steps):
    rng, tau, spread = np.random.default_rng(6), C["tau_change"], C["tau_between"]
    link = rng.normal(0, tau, RUNS)
    seen = link + rng.normal(0, spread / np.sqrt(people), RUNS) + rng.normal(0, 1 / np.sqrt(people * steps), RUNS)
    assert learned(link, seen) == pytest.approx(credit(shared(people * steps, people, spread), tau), abs=.015)


DESIGNS = {
    "no control group": (False, [(31, "p")]),
    "one treatment against placebo": (True, [(40, ""), (40, "a")]),
    "ELITE: shared background, two active groups": (True, [(16, "ms"), (15, "me")]),
    "three groups": (True, [(48, ""), (49, "a"), (49, "b")]),
    "one pill holding two drugs": (True, [(100, ""), (100, "ab")]),
    "two by two": (True, [(50, ""), (50, "a"), (50, "b"), (50, "ab")]),
    "two by two, not randomised": (False, [(50, ""), (50, "a"), (50, "b"), (50, "ab")]),
    "nested: the second drug only on top of the first": (True, [(60, ""), (60, "a"), (60, "ab")]),
    "two against two, no untreated group": (True, [(40, "a"), (60, "b"), (50, "ab")]),
    "very large, no control": (False, [(10**7, "p")]),
}


QUESTIONS = [(1, 0), (1, 0), (1, 0), (2, 0), (1, 0), (2, 1), (2, 1), (2, 0), (2, 0), (1, 0)]      # comparisons and interactions each design can see
ASKS = {name: ["main"] * n + ["pair"] * two for name, (n, two) in zip(DESIGNS, QUESTIONS, strict=True)}


@pytest.mark.parametrize("drift_size", [1, 4])
@pytest.mark.parametrize("name", DESIGNS)
def test_any_trial_design(name, drift_size):
    """Draw every treatment, interaction and background change, run the trial, and regress the truth on the group results."""
    fair, groups = DESIGNS[name]
    rng, tau, noise = np.random.default_rng(2), C["tau_effect"], .5
    design = {"randomised": fair, "arms": [{"n": n, "gives": list(g)} for n, g in groups]}
    model = arm_model(design)                                                # groups in the model's own order
    truth = [(kind, column, rng.normal(0, tau, RUNS)) for kind, column in zip(model["kinds"], model["unknowns"]) if kind != "drift"]
    assert [kind for kind, _, _ in truth] == ASKS[name]
    drift = rng.normal(0, tau * drift_size, RUNS)          # small effects meet a background of full size
    seen = np.array([sum((v * column[i] for _, column, v in truth), np.zeros(RUNS)) + (drift if fair else rng.normal(0, tau * drift_size, RUNS))
                     + rng.normal(0, np.sqrt(noise / n), RUNS) for i, n in enumerate(model["n"])])

    def share(wanted):
        fit = np.linalg.lstsq(seen.T, wanted, rcond=None)[0] @ seen
        return 1 - ((wanted - fit) ** 2).mean() / (wanted ** 2).mean()
    got = design_credit(model, tau, noise, drift=drift_size)
    best = sorted((share(v) for kind, _, v in truth if kind == "main"), reverse=True) + [0]
    assert got["first"] == pytest.approx(best[0], abs=.015) and got["second"] == pytest.approx(best[1], abs=.015)
    assert got["interaction"] == pytest.approx(max((share(v) for kind, _, v in truth if kind == "pair"), default=0), abs=.015)


@pytest.mark.parametrize("n,family", [(2, "within"), (5, "within"), (12, "within"), (50, "within"), (5, "between"), (30, "between"), (150, "between"), (1000, "between")])
def test_correlation_between_two_measurements(n, family):
    rng = np.random.default_rng(3)
    tau, runs = C[f"tau_{family}"], 40000 if n < 100 else 4000
    rho = np.clip(rng.normal(0, tau, runs), -.9, .9)
    x = rng.normal(size=(runs, n))
    y = rho[:, None] * x + np.sqrt(1 - rho[:, None] ** 2) * rng.normal(size=(runs, n))
    x, y = x - x.mean(1, keepdims=True), y - y.mean(1, keepdims=True)
    r = (x * y).sum(1) / np.sqrt((x ** 2).sum(1) * (y ** 2).sum(1))
    simulated, formula = learned(rho, r), credit(spare(n), tau)
    assert formula < simulated + .04                                  # never generous
    assert n < 8 or formula == pytest.approx(simulated, abs=.06)      # and close once there are a few people


def test_constants_are_root_mean_squares_of_what_was_measured():
    for k, v in constants().items():
        if k.startswith("tau_"):
            m = np.array(list(v["measured"].values()))
            assert v["value"] == pytest.approx(np.sqrt((m ** 2).mean()), abs=2e-4)
