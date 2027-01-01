"""Tests that pin down the things that silently ruin backtests."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from algolab import backtest, data, metrics, strategies, validation  # noqa: E402


@pytest.fixture
def df():
    return data.synthetic(n=800, seed=1)


def test_position_decided_at_bar_t_earns_bar_t_plus_1_only():
    # Known-answer timing test. Prices move +10% on bar 3 and +20% on bar 4.
    # The strategy goes long at the CLOSE of bar 3. It could not have traded before
    # that close, so it must miss bar 3's +10% and earn exactly bar 4's +20%.
    # Removing .shift(1) in the engine makes this fail (it would earn bar 3 too).
    idx = pd.date_range("2020-01-01", periods=6, freq="D", tz="UTC")
    close = pd.Series([100, 100, 100, 110, 132, 132], index=idx, dtype=float)
    target = pd.Series([0, 0, 0, 1, 1, 1], index=idx, dtype=float)
    bt = backtest.run(close, target, cost_bps=0)
    np.testing.assert_allclose(bt["net_ret"].to_numpy(), [0, 0, 0, 0, 0.20, 0])
    np.testing.assert_allclose(bt["position"].to_numpy(), [0, 0, 0, 0, 1, 1])


def test_position_is_shifted_so_same_bar_signal_cannot_be_perfect(df):
    # A signal that 'knows' today's return. With the shift it trades tomorrow and must
    # NOT capture |return| every bar. If this fails, the engine has lookahead.
    same_bar = np.sign(df["close"].pct_change()).fillna(0)
    bt = backtest.run(df["close"], same_bar, cost_bps=0)
    perfect = bt["asset_ret"].abs().sum()
    assert bt["gross_ret"].sum() < 0.5 * perfect


def test_costs_charged_per_unit_turnover(df):
    flip = pd.Series(np.where(np.arange(len(df)) % 2 == 0, 1.0, -1.0), index=df.index)
    bt = backtest.run(df["close"], flip, cost_bps=10)
    # first entry = 1 unit, every later flip long<->short = 2 units
    assert bt["cost"].iloc[1] == pytest.approx(10 / 1e4)
    assert bt["cost"].iloc[2] == pytest.approx(20 / 1e4)


@pytest.mark.parametrize("fn,params", [
    (strategies.tsmom, {"lookback": 30}),
    (strategies.tsmom, {"lookback": 30, "long_only": False}),
    (strategies.ma_crossover, {"fast": 10, "slow": 50}),
])
def test_strategies_have_no_lookahead(df, fn, params):
    validation.check_no_lookahead(fn, df, **params)


def test_lookahead_detector_catches_cheater(df):
    def cheater(d):
        return np.sign(d["close"].pct_change().shift(-1)).fillna(0)
    with pytest.raises(AssertionError, match="LOOKAHEAD"):
        validation.check_no_lookahead(cheater, df)


def test_vol_target_is_causal(df):
    def vt(d):
        return strategies.vol_target(d, strategies.tsmom(d, 30))
    validation.check_no_lookahead(vt, df)


def test_walk_forward_returns_only_test_windows(df):
    oos, folds = validation.walk_forward(df, strategies.tsmom, "lookback", [10, 30, 60],
                                         train_bars=300, test_bars=100)
    assert oos.index[0] == df.index[300]
    assert len(oos) == len(df) - 300
    assert len(folds) == 5


def test_validate_rejects_bad_data(df):
    bad = df.copy()
    bad.iloc[5, bad.columns.get_loc("high")] = 1.0
    with pytest.raises(ValueError):
        data.validate(bad)


def test_summarize_keys(df):
    bt = backtest.run(df["close"], strategies.buy_and_hold(df))
    s = metrics.summarize(bt)
    assert {"sharpe", "max_drawdown", "cagr", "ann_turnover"} <= s.keys()


def test_sanity_flags_fire_on_too_good_results():
    folds = pd.DataFrame({"is_sharpe": [3.6, 3.7], "oos_sharpe": [3.5, 3.6],
                          "best_lookback": [10, 10]})
    flags = validation.sanity_flags({"sharpe": 3.5, "hit_rate": 0.65}, folds,
                                    "lookback", [10, 60, 250])
    assert len(flags) == 4


def test_sanity_flags_quiet_on_plausible_results():
    folds = pd.DataFrame({"is_sharpe": [1.5, 1.6], "oos_sharpe": [0.6, 0.5],
                          "best_lookback": [40, 60]})
    assert validation.sanity_flags({"sharpe": 0.8, "hit_rate": 0.51}, folds,
                                   "lookback", [10, 40, 60, 250]) == []


def test_shuffled_keeps_return_distribution_but_not_order(df):
    sh = data.shuffled(df, seed=3)
    data.validate(sh)
    a = np.log(df["close"]).diff().dropna().sort_values().to_numpy()
    b = np.log(sh["close"]).diff().dropna().sort_values().to_numpy()
    np.testing.assert_allclose(a, b, rtol=1e-9, atol=1e-12)
    assert not np.allclose(df["close"].to_numpy(), sh["close"].to_numpy())
