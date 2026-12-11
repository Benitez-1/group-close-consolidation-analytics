"""Driver-based sales forecast for H1 2026, built only with information published up to the FY2025 results
(25-Feb-2026: annual report incl. Q4 2025) and ECB rates up to 31-Dec-2025, then
back-tested against the H1 2026 actuals published later (CNMV half-year report).

Scope: Vidrala Europe (EUR) and UK & Ireland (GBP). Brazil is excluded from the back-test because the H1 2026
'South America' segment already includes Chile (perimeter change), so it is not comparable.

Drivers:
  sales_H1_2026 (EUR) = sales_H1_2025 in local currency x (1 + local-currency growth) / assumed EUR rate
Benchmarks: seasonal naive (H1 2026 = H1 2025 in EUR).
Scenarios (defined from the 2025 data, not chosen after seeing the result):
  growth  base = average constant-currency YoY growth of Q3-Q4 2025 (latest momentum)
          pessimistic = weakest 2025 quarter, optimistic = strongest 2025 quarter
  FX      base = closing rate 31-Dec-2025 frozen (usual budgeting practice)
          pessimistic/optimistic = GBP 5% weaker/stronger (the sensitivity Vidrala itself discloses, D25 p230)
"""
import pathlib
import pandas as pd

from src.block_b import analysis as B

ROOT = pathlib.Path(__file__).resolve().parents[2]
SEGS = {"Vidrala Europe": "EUR", "UK & Ireland": "GBP"}
FX_SHOCK = 0.05


def close_rate(ccy, date="2025-12-31"):
    return 1.0 if ccy == "EUR" else float(B.FX.loc[:date, ccy].iloc[-1])


def avg_rate(ccy, start, end):
    return 1.0 if ccy == "EUR" else float(B.FX.loc[start:end, ccy].mean())


def inputs():
    rows = []
    for s, c in SEGS.items():
        q24, q25 = B.quarterly_sales(s, 2024), B.quarterly_sales(s, 2025)
        r24 = [B.q_avg_rate(c, 2024, i) for i in (1, 2, 3, 4)]
        r25 = [B.q_avg_rate(c, 2025, i) for i in (1, 2, 3, 4)]
        lc24 = [v * r for v, r in zip(q24, r24)]
        lc25 = [v * r for v, r in zip(q25, r25)]
        yoy = [a / b - 1 for a, b in zip(lc25, lc24)]  # constant-currency growth by quarter
        rows.append({"segment": s, "currency": c, "h1_2025_eur": q25[0] + q25[1], "h1_2025_lc": lc25[0] + lc25[1],
                     **{f"yoy_cc_q{i + 1}_2025": yoy[i] for i in range(4)},
                     "growth_base": (yoy[2] + yoy[3]) / 2, "growth_pess": min(yoy), "growth_opt": max(yoy),
                     "fx_base": close_rate(c)})
    return pd.DataFrame(rows)


def forecast():
    inp = inputs()
    rows = []
    for r in inp.itertuples():
        fx = {"pessimistic": r.fx_base * (1 + FX_SHOCK) if r.currency != "EUR" else 1.0,   # more GBP per EUR = weaker GBP
              "base": r.fx_base,
              "optimistic": r.fx_base * (1 - FX_SHOCK) if r.currency != "EUR" else 1.0}
        g = {"pessimistic": r.growth_pess, "base": r.growth_base, "optimistic": r.growth_opt}
        for sc in ("pessimistic", "base", "optimistic"):
            lc = r.h1_2025_lc * (1 + g[sc])
            rows.append({"segment": r.segment, "scenario": sc, "growth_lc": g[sc], "fx_rate": fx[sc],
                         "h1_2026_lc": lc, "h1_2026_eur": lc / fx[sc]})
        rows.append({"segment": r.segment, "scenario": "seasonal naive (benchmark)", "growth_lc": None, "fx_rate": None,
                     "h1_2026_lc": None, "h1_2026_eur": r.h1_2025_eur})
    return inp, pd.DataFrame(rows)


def backtest():
    inp, fc = forecast()
    rows = []
    for r in inp.itertuples():
        actual = B.p("Ingresos ordinarios del segmento", "H1 2026", r.segment)
        a_rate = avg_rate(r.currency, "2026-01-01", "2026-06-30")
        actual_lc = actual * a_rate
        for f in fc[fc.segment == r.segment].itertuples():
            err = f.h1_2026_eur / actual - 1
            row = {"segment": r.segment, "scenario": f.scenario, "forecast_eurm": f.h1_2026_eur / 1e6,
                   "actual_eurm": actual / 1e6, "error_pct": 100 * err}
            if f.growth_lc is not None:
                # decompose the error: growth assumption vs FX assumption (they add up exactly)
                fx_part = (f.h1_2026_lc / f.fx_rate - f.h1_2026_lc / a_rate) / actual
                growth_part = (f.h1_2026_lc / a_rate - actual_lc / a_rate) / actual
                row.update({"error_from_growth_pp": 100 * growth_part, "error_from_fx_pp": 100 * fx_part,
                            "assumed_growth_lc_pct": 100 * f.growth_lc,
                            "actual_growth_lc_pct": 100 * (actual_lc / r.h1_2025_lc - 1),
                            "assumed_rate": f.fx_rate, "actual_avg_rate": a_rate})
            rows.append(row)
    bt = pd.DataFrame(rows)
    # is the actual inside the pessimistic-optimistic range?
    rng = bt[bt.scenario.isin(["pessimistic", "optimistic"])].groupby("segment").forecast_eurm.agg(["min", "max"])
    bt["actual_within_scenario_range"] = bt.segment.map(lambda s: bool(rng.loc[s, "min"] <= bt[bt.segment == s].actual_eurm.iloc[0] <= rng.loc[s, "max"]))
    return inp, bt


def sensitivity():
    """Impact on base-case H1 2026 sales (both segments, EURm) of +/-1 pp growth and +/-5% GBP."""
    inp, fc = forecast()
    base = fc[fc.scenario == "base"].h1_2026_eur.sum()
    rows = []
    for r in inp.itertuples():
        lc = r.h1_2025_lc * (1 + r.growth_base)
        rows.append({"driver": f"{r.segment}: local-currency growth +/-1 pp", "impact_eurm": r.h1_2025_lc * 0.01 / r.fx_base / 1e6})
        if r.currency != "EUR":
            rows.append({"driver": f"{r.segment}: {r.currency} +/-5% vs EUR", "impact_eurm": (lc / (r.fx_base * 0.95) - lc / r.fx_base) / 1e6})
    df = pd.DataFrame(rows)
    df["impact_pct_of_base"] = 100 * df.impact_eurm * 1e6 / base
    return df.sort_values("impact_eurm", ascending=False)


def run(out_dir=ROOT / "output"):
    inp, bt = backtest()
    _, fc = forecast()
    t = {"forecast_inputs.csv": inp, "forecast_h1_2026_scenarios.csv": fc, "forecast_backtest_h1_2026.csv": bt,
         "forecast_sensitivity.csv": sensitivity()}
    for n, df in t.items():
        df.round(4).to_csv(out_dir / n, index=False)
    return t


if __name__ == "__main__":
    pd.set_option("display.width", 250)
    for n, df in run().items():
        print(f"\n=== {n}\n{df.round(3).to_string(index=False)}")
