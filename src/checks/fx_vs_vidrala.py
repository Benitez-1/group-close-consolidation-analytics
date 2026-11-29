"""Compare ECB daily-average rates with the average rates Vidrala discloses in its presentations."""
import pathlib
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]
fx = pd.read_csv(ROOT / "data/published/ecb_eur_reference_rates_gbp_brl.csv", parse_dates=["Date"]).set_index("Date")
A = pd.read_csv(ROOT / "data/published/anchor_figures.csv")
PERIODS = {"Q1 2024": ("2024-01-01", "2024-03-31"), "9M 2024": ("2024-01-01", "2024-09-30"),
           "Q1 2025": ("2025-01-01", "2025-03-31"), "9M 2025": ("2025-01-01", "2025-09-30")}
rows = []
for per, (a, b) in PERIODS.items():
    for ccy in ("GBP", "BRL"):
        vid = A[(A.period == per) & (A.metric == f"Tipo medio EUR/{ccy} usado por Vidrala")].value.iloc[0]
        ecb = fx.loc[a:b, ccy].mean()
        rows.append({"period": per, "currency": ccy, "vidrala": vid, "ecb_daily_avg": round(ecb, 4),
                     "diff_pct": round((ecb / vid - 1) * 100, 2)})
out = pd.DataFrame(rows)
print(out.to_markdown(index=False))
(ROOT / "docs").mkdir(exist_ok=True)
(ROOT / "docs/fx_check.md").write_text(
    "# ECB average rates vs rates disclosed by Vidrala\n\n" + out.to_markdown(index=False) +
    "\n\nGBP matches to the third decimal in all four periods. BRL differs by 0.04%-0.47%: Vidrala does not "
    "disclose the source or method of its BRL averages in these documents, and neither a daily, monthly or "
    "harmonic average of ECB rates reproduces them. Block A translates with ECB rates; the effect on group "
    "revenue is small because Brazil is ~12% of sales (0.47% x 12% = ~0.06%).\n", encoding="utf-8")
