"""Monthly calibration targets (EUR) built from the published figures, and the ECB FX tables."""
import pathlib
import numpy as np
import pandas as pd
from . import config as C

ROOT = pathlib.Path(__file__).resolve().parents[2]
ANCHOR = pd.read_csv(ROOT / "data/published/anchor_figures.csv")

LINES = {  # internal code -> metric name in the published segment note
    "REV": "Ventas y prestación de servicios", "OTHINC": "Otros ingresos", "VAR_FG": "Variación de existencias PT y en curso",
    "CONS": "Consumos", "PERS": "Gastos de personal", "DA": "Amortización", "IMP": "Deterioro activos no corrientes",
    "OTHEXP": "Otros gastos", "FININC": "Ingresos financieros", "FINEXP": "Gastos financieros", "TAX": "Impuesto",
}


def pub(metric, period, scope="Group"):
    q = ANCHOR[(ANCHOR.metric == metric) & (ANCHOR.period == period) & (ANCHOR.scope == scope)]
    if len(q) != 1:
        raise KeyError(f"{metric} | {period} | {scope}: {len(q)} rows")
    row = q.iloc[0]
    return float(row.value) * (1000.0 if row.unit == "kEUR" else 1_000_000.0 if row.unit == "EURm" else 1.0)


# ---------------------------------------------------------------- FX
def fx_tables():
    fx = pd.read_csv(ROOT / "data/published/ecb_eur_reference_rates_gbp_brl.csv", parse_dates=["Date"]).sort_values("Date")
    daily = fx.set_index("Date")
    months = pd.period_range("2023-12", "2025-12", freq="M")
    rows = []
    for m in months:
        s = daily.loc[str(m)]
        for ccy in ("GBP", "BRL"):
            rows.append({"month": str(m), "currency": ccy, "avg_rate": s[ccy].mean(), "close_rate": s[ccy].iloc[-1]})
        rows.append({"month": str(m), "currency": "EUR", "avg_rate": 1.0, "close_rate": 1.0})
    monthly = pd.DataFrame(rows)
    # daily rates (forward-filled over weekends/holidays) for settlement of EUR invoices in subsidiaries
    idx = pd.date_range("2023-12-01", "2026-03-31", freq="D")
    d = daily[["GBP", "BRL"]].reindex(idx).ffill().bfill()
    d["EUR"] = 1.0
    return monthly, d


def rate(monthly, month, ccy, kind):
    return float(monthly[(monthly.month == month) & (monthly.currency == ccy)][f"{kind}_rate"].iloc[0])


# ---------------------------------------------------------------- seasonality
def quarterly_revenue_shares(entity, year):
    """Quarter shares of segment revenue from published Q1, H1, 9M and FY figures (definitions differ slightly:
    presentations exclude services, CNMV/segment note include them; difference < 0.3% of revenue)."""
    seg = C.ENTITIES[entity]["segment"]
    q1 = pub("Ventas (gráfico, redondeado)", f"Q1 {year}", seg)
    h1 = pub("Ingresos ordinarios del segmento", f"H1 {year}", seg)
    m9 = pub("Ventas (gráfico, redondeado)", f"9M {year}", seg)
    fy = pub("Ventas y prestación de servicios", f"FY{year}", seg)
    q = np.array([q1, h1 - q1, m9 - h1, fy - m9])
    return q / q.sum()


def month_weights(year, shares):
    """Split quarter shares into months in proportion to calendar days."""
    out = {}
    for qi, share in enumerate(shares):
        months = [f"{year}-{3 * qi + k:02d}" for k in (1, 2, 3)]
        days = np.array([pd.Period(m).days_in_month for m in months], dtype=float)
        for m, w in zip(months, days / days.sum()):
            out[m] = share * w
    return out


def monthly_targets():
    """EUR targets per entity, month and line (published sign: income +, expense -)."""
    rows = []
    for e, meta in C.ENTITIES.items():
        seg = meta["segment"]
        for y in C.YEARS:
            sales_w = month_weights(y, quarterly_revenue_shares(e, y))
            flat_w = {f"{y}-{k:02d}": 1 / 12 for k in range(1, 13)}
            rev_y = pub("Ventas y prestación de servicios", f"FY{y}", seg)
            prod_cost_ratio = -(pub("Consumos", f"FY{y}", seg) + pub("Gastos de personal", f"FY{y}", seg)
                                + (1 - C.OTHER_EXP_VARIABLE_SHARE) * pub("Otros gastos", f"FY{y}", seg)) / rev_y
            for code, metric in LINES.items():
                annual = pub(metric, f"FY{y}", seg)
                for m in flat_w:
                    if code == "VAR_FG" and C.FLAT_PRODUCTION:
                        # inventory builds when sales are below the monthly average (sums to the annual figure)
                        rows.append({"entity": e, "year": y, "month": m, "line": code,
                                     "eur": annual / 12 + prod_cost_ratio * rev_y * (flat_w[m] - sales_w[m])})
                        continue
                    if code == "REV" or (code == "CONS" and not C.FLAT_PRODUCTION):
                        w = sales_w[m]
                    elif code == "OTHEXP":
                        w = C.OTHER_EXP_VARIABLE_SHARE * sales_w[m] + (1 - C.OTHER_EXP_VARIABLE_SHARE) * flat_w[m]
                    elif code == "IMP":
                        w = 1.0 if m.endswith("-12") else 0.0
                    else:
                        w = flat_w[m]
                    rows.append({"entity": e, "year": y, "month": m, "line": code, "eur": annual * w})
    t = pd.DataFrame(rows)
    # UK restructuring sits inside personnel cost (D25 p265): split it out so it is booked as a provision
    restr = pub("Costes de reestructuración incluidos en el segmento", "FY2025", "UK & Ireland")  # negative
    mask = (t.entity == "UK01") & (t.year == 2025) & (t.line == "PERS")
    t.loc[mask, "eur"] -= restr / 12
    t = pd.concat([t, pd.DataFrame([{"entity": "UK01", "year": 2025, "month": C.UK_RESTRUCTURING_MONTH,
                                     "line": "RESTR", "eur": restr}])], ignore_index=True)
    return t


def raw_material_change():
    """Change in raw-material stock by year (EUR), derived from published net purchases minus consumption
    (D25 p264), allocated to entities by their share of consumption (ASSUMPTION)."""
    out = {}
    for y in C.YEARS:
        total = -pub("Compras netas materias primas y auxiliares", f"FY{y}") - (-pub("Consumos de mercaderías, materias primas y consumibles", f"FY{y}"))
        cons = {e: -pub("Consumos", f"FY{y}", m["segment"]) for e, m in C.ENTITIES.items()}
        tot_c = sum(cons.values())
        for e in C.ENTITIES:
            out[(e, y)] = total * cons[e] / tot_c
    return out
