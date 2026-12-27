"""Numerical invariants of the calibration pipeline. No benchmark scores are estimated here."""

import importlib.util
from pathlib import Path

import numpy as np
import pytest

pd = pytest.importorskip("pandas")
norm = pytest.importorskip("scipy.stats").norm
spec = importlib.util.spec_from_file_location("calibrate", Path(__file__).parents[1] / "calibration/calibrate.py")
cal = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cal)


def test_training_ecdf_ties_tails_missingness_and_cap():
    train = pd.DataFrame(dict(a=[1, 2, 2, 4], b=[1, 1, 1, 1], c=[1, 2, np.nan, np.nan]))
    fitted = cal.fit_transform(train, 1)
    assert list(fitted) == ["a"]
    xt = pd.DataFrame(dict(a=[-10, 1, 2, 3, 10, np.nan]))
    expected = norm.ppf([.125, .125, .5, .75, .875, np.nan])
    np.testing.assert_array_equal(cal.transform(xt, fitted)["a"], expected)
    wide = pd.DataFrame(np.arange(3 * 2003).reshape(3, -1))
    assert len(cal.fit_transform(wide, 7)) == 2000


def matrices():
    index = pd.MultiIndex.from_product([range(10), range(3)], names=["p", "t"])
    a = np.arange(30, dtype=float)
    frame = pd.DataFrame({str(k): (a * (k + 1)) % 31 for k in range(12)}, index=index)
    frame.iloc[::6, 1] = np.nan
    frame["constant"] = 1.
    frame["sparse"] = np.where(a < 16, a, np.nan)
    return {"clinical": frame, "gut": frame.iloc[::-1].set_axis(index)}


@pytest.mark.parametrize("task", ["panel", "hidden", "next"])
def test_held_perturbation_cannot_change_fitted_state(task, monkeypatch):
    raw = matrices()
    if task != "hidden":
        raw.pop("gut")
    train, test = np.arange(8), np.arange(8, 10)
    fits = []
    original = cal.fit_transform

    def record(frame, seed):
        people = frozenset(frame.index.get_level_values("p"))
        assert people.isdisjoint(test)
        fitted = original(frame, seed)
        fits.append((people, tuple((k, v.tobytes()) for k, v in fitted.items())))
        return fitted

    monkeypatch.setattr(cal, "fit_transform", record)

    def state():
        fits.clear()
        selected = [(key, lam, x.tobytes(), y.tobytes()) for key, lam, _, (x, y), _ in cal.outer_fold(raw, train, test, task, 71)]
        assert selected and len(fits) == 4 * len(raw)
        assert len({people for people, _ in fits}) == 4
        assert fits[-1][0] == frozenset(train)
        assert {"sparse", "constant"}.isdisjoint(dict(fits[-len(raw)][1]))
        return tuple(fits), selected

    before = state()
    for frame in raw.values():
        frame.iloc[-6:, :] = np.broadcast_to(np.arange(6)[:, None] * 1e6, (6, frame.shape[1]))
        frame.iloc[-6:, 0] = np.nan
    assert state() == before
    with pytest.raises(ValueError, match="overlap"):
        list(cal.partition(raw, train, train[:1], task, 71))


@pytest.mark.parametrize("width", [2, 6])
def test_masked_ridge_matches_independent_observed_only_solves(width):
    x = np.arange(6 * width, dtype=float).reshape(6, width) % 7
    y = np.array([[0, 4], [1, np.nan], [np.nan, 2], [3, 6], [5, 1], [np.nan, np.nan]])
    mask = ~np.isnan(y)
    altered = np.where(mask, y, 1e12)
    pred = cal.ridge_grid(x, y, x, mask)
    assert pred.tobytes() == cal.ridge_grid(x, altered, x, mask).tobytes()
    assert pred.tobytes() == cal.ridge_grid(x[:-1], y[:-1], x, mask[:-1]).tobytes()
    for j, rows in enumerate(mask.T):
        a, b = x[rows], y[rows, j]
        ac = a - a.mean(0)
        for i, lam in enumerate(cal.LAMBDAS):
            penalty = lam * (ac ** 2).sum() / len(a)
            w = np.linalg.solve(ac.T @ ac + penalty * np.eye(width), ac.T @ (b - b.mean()))
            np.testing.assert_allclose(pred[i, :, j], (x - a.mean(0)) @ w + b.mean(), atol=1e-12)
    history = np.column_stack([x[:, :2], x[:, -2:]])
    own = cal.own_history(history, y, history, mask)
    assert own.tobytes() == cal.own_history(history, altered, history, mask).tobytes()


def test_unobserved_cells_never_count_in_loss_gain_or_bootstrap():
    y = np.array([[np.nan, 1], [2, np.nan], [0, 3], [np.nan, np.nan]])
    mask = ~np.isnan(y)
    p = np.arange(4)
    pred = np.ones_like(y)
    base = np.zeros_like(y)
    parts = cal.losses(y, pred, base, mask, p)
    assert parts.equals(cal.losses(np.where(mask, y, -1e30), pred, base, mask, p))
    assert parts.equals(cal.losses(y[:-1], pred[:-1], base[:-1], mask[:-1], p[:-1]))
    result = cal.summarize([parts], np.random.default_rng(7))
    assert (result["people"], result["samples"], result["observations"]) == (3, 3, 4)
    assert parts.model.sum() == 6 and parts.base.sum() == 14
    assert result["gain"] == round(100 * (1 - 6 / 14), 1)
    with pytest.raises(ValueError, match="Undefined gain"):
        cal.summarize([parts.iloc[:0]], np.random.default_rng(7))


def test_next_visit_history_and_observed_pairs():
    frame = matrices()["clinical"][["0", "1"]]
    _, (x, y, people) = next(cal.designs({"clinical": frame}, "next", 7))
    assert list(people) == list(np.repeat(np.arange(10), 2))
    np.testing.assert_array_equal(x[:2, 2:], [[0, np.nan], [.5, 2]])
    np.testing.assert_array_equal(y[:2], [[1, 2], [2, 4]])
    np.testing.assert_array_equal(y[3], frame.iloc[5])
    assert np.isnan(x[4, 1])


def test_all_five_outer_folds_preserve_target_masks():
    raw = matrices()
    panel = cal.panel(raw["clinical"], 1)
    assert "1" in panel["curve"] and np.isfinite(panel["fit_rmse"])
    rows = cal.baselines(raw)
    assert len(rows) == 4
    for row in rows:
        assert row["people"] == 10
        assert row["samples"] == (30 if row["task"] == "hidden-layer" else 20)
        assert 0 < row["observations"] <= row["samples"] * 12
        assert np.isfinite([row["gain"], row["lo"], row["hi"]]).all()


def test_correlations_use_only_co_observed_pairs():
    a = np.array([[1., 1.], [2., np.nan], [3., 5.], [np.nan, 7.]])
    b = np.array([[3., np.nan], [2., 2.], [1., np.nan], [0., 0.]])
    np.testing.assert_allclose(cal.cross(a, b), [[-1., np.nan], [-1., np.nan]], equal_nan=True)
    with pytest.raises(ValueError, match="Nonfinite"):
        cal.errors(b, a, ~np.isnan(b))
