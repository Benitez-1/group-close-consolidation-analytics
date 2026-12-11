"""One command, end to end:  python run_all.py

Block A (simulated): generate journal -> DuckDB model -> translation & consolidation (SQL)
                     -> close controls -> reconciliation to published figures -> error injection -> exports
Block B (published): segment performance, FX vs constant currency, margin bridge, working capital,
                     EBITDA-to-free-cash-flow bridge, capital intensity and leverage
"""
import pathlib
import time

import pandas as pd

from src.block_a import config as C
from src.block_a import generate, database, controls, reconcile, inject_errors
from src.block_b import analysis as block_b
from src.forecast import forecast_h1_2026 as fcst

OUT = pathlib.Path(__file__).resolve().parent / "output"


def materiality(con):
    rev = con.execute("SELECT SUM(amount_eur) FROM v_consolidated_pl WHERE year = 2025 AND ifrs_line IN ('Ventas','Prestación de servicios')").fetchone()[0]
    overall = 0.005 * rev
    return pd.DataFrame([
        {"threshold": "Overall materiality (0.5% of 2025 revenue)", "eur": overall},
        {"threshold": "Performance materiality (75%)", "eur": 0.75 * overall},
        {"threshold": "Clearly trivial (5%)", "eur": 0.05 * overall},
        {"threshold": "Monthly variance commentary (performance materiality / 12, and > 5%)", "eur": 0.75 * overall / 12},
    ]).round(0)


def main():
    t0 = time.time()
    OUT.mkdir(exist_ok=True)
    print("[1/6] Generating simulated journal ...")
    journal, info = generate.build()
    print("[2/6] Building DuckDB model (trial balance, translation, eliminations, consolidation) ...")
    con = database.build_database(journal, info)
    print("[3/6] Running close controls ...")
    ctl = controls.run_controls(con)
    print(ctl.to_string(index=False))
    print("[4/6] Reconciling with published figures ...")
    rec = reconcile.reconciliation(con)
    print(rec.status.value_counts().to_string())
    print("[5/6] Injecting errors ...")
    inj = inject_errors.run_error_injection(journal, info)
    print(inj[["error", "detected", "detected_by"]].to_string(index=False))
    print("[6/6] Exporting ...")
    q = lambda s: con.execute(s).df()
    exports = {
        "block_a_consolidated_income_statement.csv": q("SELECT year, ifrs_line, ROUND(amount_eur, 2) AS amount_eur FROM v_consolidated_pl ORDER BY year, amount_eur DESC"),
        "block_a_consolidated_balance_sheet.csv": q("SELECT month, ifrs_line, ROUND(balance_eur, 2) AS balance_eur_debit_positive FROM v_consolidated_bs WHERE month IN ('2024-12','2025-12') ORDER BY month, ifrs_line"),
        "block_a_entity_pl_by_year.csv": q("SELECT entity, year, ifrs_line, intercompany, ROUND(amount_eur, 2) AS amount_eur FROM v_pl_entity_year ORDER BY ALL"),
        "block_a_trial_balance_lc.csv": q("SELECT entity, account, month, ROUND(balance_lc, 2) AS balance_lc FROM v_trial_balance_lc WHERE balance_lc <> 0 ORDER BY ALL"),
        "block_a_consolidated_trial_balance_eur.csv": q("SELECT month, account, ROUND(balance_eur, 2) AS balance_eur FROM v_consolidated_tb ORDER BY ALL"),
        "block_a_translation_differences.csv": q("SELECT entity, month, ROUND(cta_eur, 2) AS cta_eur_debit_positive FROM v_cta WHERE entity <> 'EU01' ORDER BY ALL"),
        "block_a_reconciliation_to_published.csv": rec,
        "block_a_close_controls.csv": ctl,
        "block_a_error_injection.csv": inj,
        "block_a_materiality.csv": materiality(con),
    }
    for name, df in exports.items():
        df.to_csv(OUT / name, index=False)
    con.execute(f"COPY fact_journal TO '{(OUT / 'block_a_journal.parquet').as_posix()}' (FORMAT PARQUET)")
    con.close()
    print("[Block B] Financial analysis on published figures ...")
    tables = block_b.run(OUT)
    fx = tables["block_b_fx_constant_currency.csv"].set_index("segment").loc["Group (continuing, excl. Italy)"]
    print(f"  constant-currency sales change {fx.constant_currency_change_pct:.2f}% (Vidrala: -5.4%), FX effect {fx.fx_effect_pct_of_2024:.2f}% (Vidrala: -1.4%)")
    print("[Forecast] H1 2026 driver-based forecast and back-test ...")
    bt = fcst.run(OUT)["forecast_backtest_h1_2026.csv"]
    print(bt[["segment", "scenario", "forecast_eurm", "actual_eurm", "error_pct"]].round(1).to_string(index=False))
    print(f"Done in {time.time() - t0:.0f}s. Outputs in {OUT}")


if __name__ == "__main__":
    main()
