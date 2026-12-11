"""Forecast: no look-ahead, consistent scenarios, error decomposition that adds up."""
import pytest
from src.forecast import forecast_h1_2026 as F


def test_scenarios_are_ordered():
    _, fc = F.forecast()
    for seg, g in fc[fc.scenario.isin(["pessimistic", "base", "optimistic"])].groupby("segment"):
        v = g.set_index("scenario").h1_2026_eur
        assert v["pessimistic"] < v["base"] < v["optimistic"]


def test_no_2026_information_in_the_forecast():
    inp = F.inputs()
    # FX assumption is the last 2025 closing rate, never a 2026 rate
    assert inp.set_index("segment").loc["UK & Ireland", "fx_base"] == pytest.approx(float(F.B.FX.loc[:"2025-12-31", "GBP"].iloc[-1]))
    assert all(c.endswith("2025") or not c.startswith("yoy") for c in inp.columns)


def test_error_decomposition_adds_up():
    _, bt = F.backtest()
    d = bt.dropna(subset=["error_from_growth_pp"])
    assert ((d.error_from_growth_pp + d.error_from_fx_pp) - d.error_pct).abs().max() < 1e-6


def test_driver_model_beats_seasonal_naive_benchmark():
    _, bt = F.backtest()
    mape = bt.assign(ae=bt.error_pct.abs()).groupby("scenario").ae.mean()
    assert mape["base"] < mape["seasonal naive (benchmark)"]
