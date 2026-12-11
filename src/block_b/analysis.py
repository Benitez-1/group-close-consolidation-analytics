"""Block B — financial analysis of Vidrala, S.A. using PUBLISHED figures only (data/published/anchor_figures.csv)
and ECB reference rates. Every input is a published figure; every output is a calculation on them.
"""
import pathlib
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]
A = pd.read_csv(ROOT / "data/published/anchor_figures.csv")
FX = pd.read_csv(ROOT / "data/published/ecb_eur_reference_rates_gbp_brl.csv", parse_dates=["Date"]).set_index("Date")
SEGMENTS = {"Vidrala Europe": "EUR", "UK & Ireland": "GBP", "Brazil": "BRL"}


def p(metric, period, scope="Group"):
    q = A[(A.metric == metric) & (A.period == period) & (A.scope == scope)]
    if len(q) != 1:
        raise KeyError(f"{metric} | {period} | {scope}: {len(q)}")
    r = q.iloc[0]
    return float(r.value) * {"kEUR": 1e3, "EURm": 1e6}.get(r.unit, 1.0)


# --------------------------------------------------------------------------------------- 1. segment performance
def segment_performance():
    rows = []
    for y in (2024, 2025):
        tot_sales = sum(p("Ventas (sin prestación de servicios)", f"FY{y}", s) for s in SEGMENTS)
        for s in SEGMENTS:
            sales = p("Ventas (sin prestación de servicios)", f"FY{y}", s)
            ebitda = p("EBITDA" + (" (excl. restructuring 13.7m)" if s == "UK & Ireland" and y == 2025 else ""), f"FY{y}", s)
            rows.append({"year": y, "segment": s, "sales_eurm": sales / 1e6, "ebitda_eurm": ebitda / 1e6,
                         "ebitda_margin_pct": 100 * ebitda / sales, "share_of_group_sales_pct": 100 * sales / tot_sales})
    df = pd.DataFrame(rows)
    g = df.groupby("year")[["sales_eurm", "ebitda_eurm"]].sum().reset_index()
    g["segment"], g["ebitda_margin_pct"], g["share_of_group_sales_pct"] = "Group (continuing, excl. Italy)", 100 * g.ebitda_eurm / g.sales_eurm, 100.0
    df = pd.concat([df, g], ignore_index=True)
    w = df.pivot(index="segment", columns="year")
    out = pd.DataFrame({
        "sales_2024": w.sales_eurm[2024], "sales_2025": w.sales_eurm[2025],
        "sales_change_pct": 100 * (w.sales_eurm[2025] / w.sales_eurm[2024] - 1),
        "ebitda_2024": w.ebitda_eurm[2024], "ebitda_2025": w.ebitda_eurm[2025],
        "ebitda_change_pct": 100 * (w.ebitda_eurm[2025] / w.ebitda_eurm[2024] - 1),
        "margin_2024_pct": w.ebitda_margin_pct[2024], "margin_2025_pct": w.ebitda_margin_pct[2025],
        "margin_change_pp": w.ebitda_margin_pct[2025] - w.ebitda_margin_pct[2024],
        "share_of_sales_2025_pct": w.share_of_group_sales_pct[2025]}).round(1).reset_index()
    return out


# --------------------------------------------------------------------------------------- 2. FX effect vs constant currency
def quarterly_sales(seg, y):
    """Quarterly sales (EUR) from published Q1 and 9M (presentations), H1 (CNMV) and FY (annual report).
    Q2 = H1 - Q1, Q3 = 9M - H1, Q4 = FY - 9M. H1 includes services (<0.3% of sales); documented."""
    q1 = p("Ventas (gráfico, redondeado)", f"Q1 {y}", seg)
    h1 = p("Ingresos ordinarios del segmento", f"H1 {y}", seg)
    m9 = p("Ventas (gráfico, redondeado)", f"9M {y}", seg)
    fy = p("Ventas (sin prestación de servicios)", f"FY{y}", seg)
    return [q1, h1 - q1, m9 - h1, fy - m9]


def q_avg_rate(ccy, y, q):
    if ccy == "EUR":
        return 1.0
    s = FX.loc[f"{y}-{3 * q - 2:02d}-01":pd.Period(f"{y}Q{q}").end_time.strftime("%Y-%m-%d"), ccy]
    return float(s.mean())


def fx_effect():
    rows = []
    for s, ccy in SEGMENTS.items():
        s24, s25 = quarterly_sales(s, 2024), quarterly_sales(s, 2025)
        lc25 = [v * q_avg_rate(ccy, 2025, q + 1) for q, v in enumerate(s25)]          # 2025 sales in local currency
        cc25 = sum(v / q_avg_rate(ccy, 2024, q + 1) for q, v in enumerate(lc25))     # ... translated at 2024 rates
        rows.append({"segment": s, "currency": ccy, "sales_2024": sum(s24), "sales_2025_reported": sum(s25),
                     "sales_2025_at_2024_rates": cc25, "fx_effect": sum(s25) - cc25})
    df = pd.DataFrame(rows)
    tot = df.drop(columns=["segment", "currency"]).sum()
    df = pd.concat([df, pd.DataFrame([{"segment": "Group (continuing, excl. Italy)", "currency": "-", **tot}])], ignore_index=True)
    df["reported_change_pct"] = 100 * (df.sales_2025_reported / df.sales_2024 - 1)
    df["constant_currency_change_pct"] = 100 * (df.sales_2025_at_2024_rates / df.sales_2024 - 1)
    df["fx_effect_pct_of_2024"] = 100 * df.fx_effect / df.sales_2024
    for c in ("sales_2024", "sales_2025_reported", "sales_2025_at_2024_rates", "fx_effect"):
        df[c] = df[c] / 1e6
    return df.round(2)


# --------------------------------------------------------------------------------------- 3. EBITDA margin bridge by cost line
def margin_bridge():
    """Change in EBITDA margin 2024->2025 explained line by line (segment note, continuing segments)."""
    lines = ["Otros ingresos", "Variación de existencias PT y en curso", "Consumos", "Gastos de personal", "Otros gastos"]
    rows = []
    for scope in list(SEGMENTS) + ["Group"]:
        segs = list(SEGMENTS) if scope == "Group" else [scope]
        get = lambda m, y: sum(p(m, f"FY{y}", s) for s in segs)
        rev = {y: get("Ventas y prestación de servicios", y) for y in (2024, 2025)}
        restr = -p("Costes de reestructuración incluidos en el segmento", "FY2025", "UK & Ireland") if "UK & Ireland" in segs else 0.0
        for m in lines:
            r24 = 100 * get(m, 2024) / rev[2024]
            v25 = get(m, 2025) + (restr if m == "Gastos de personal" else 0.0)  # exclude restructuring, as Vidrala's EBITDA does
            r25 = 100 * v25 / rev[2025]
            rows.append({"scope": scope, "line": m, "pct_of_sales_2024": r24, "pct_of_sales_2025": r25, "margin_impact_pp": r25 - r24})
        e = {y: (rev[y] + sum(get(m, y) for m in lines) + (restr if y == 2025 else 0)) / rev[y] * 100 for y in (2024, 2025)}
        rows.append({"scope": scope, "line": "EBITDA margin", "pct_of_sales_2024": e[2024], "pct_of_sales_2025": e[2025],
                     "margin_impact_pp": e[2025] - e[2024]})
    return pd.DataFrame(rows).round(2)


# --------------------------------------------------------------------------------------- 4. working capital
def working_capital():
    rows = []
    for y in (2024, 2025):
        fy, d, d0 = f"FY{y}", f"31/12/{y}", f"31/12/{y - 1}"
        rev = p("Ventas", fy) + p("Prestación de servicios", fy)
        cogs = -p("Consumos de mercaderías, materias primas y consumibles", fy) - p("Variación de existencias PT y en curso", fy)
        purch = -p("Compras netas materias primas y auxiliares", fy) - p("Otros gastos", fy)
        ar, inv, ap = (p("Clientes por ventas y prestación de servicios (bruto)", d), p("Existencias", d), p("Acreedores comerciales", d))
        ar0, inv0, ap0 = (p("Clientes por ventas y prestación de servicios (bruto)", d0), p("Existencias", d0), p("Acreedores comerciales", d0))
        for basis, (a, i, b) in (("year-end", (ar, inv, ap)), ("average", ((ar + ar0) / 2, (inv + inv0) / 2, (ap + ap0) / 2))):
            dso, dio, dpo = 365 * a / rev, 365 * i / cogs, 365 * b / purch
            rows.append({"year": y, "basis": basis, "DSO": dso, "DIO": dio, "DPO": dpo, "CCC": dso + dio - dpo,
                         "revenue_eurm": rev / 1e6, "cogs_proxy_eurm": cogs / 1e6, "purchases_base_eurm": purch / 1e6,
                         "note": "opening balance 31/12/2023 includes Italy (sold 2024)" if (basis == "average" and y == 2024) else ""})
    df = pd.DataFrame(rows).round(1)
    legal = {y: p("Periodo medio de pago a proveedores (Ley 15/2010)", f"FY{y}", "Spanish companies") for y in (2024, 2025)}
    df["legal_payment_period_spain_days"] = df.year.map(legal)
    df["confirming_in_payables_eurm"] = df.year.map({2024: 27.848, 2025: 39.243})
    return df


# --------------------------------------------------------------------------------------- 5. EBITDA -> free cash flow (2025)
def fcf_bridge_2025():
    fy = "FY2025"
    ebitda_apm = p("EBITDA recurrente (APM)", fy)
    restr = p("Costes de reestructuración incluidos en el segmento", fy, "UK & Ireland")
    ebitda_stat = ebitda_apm + restr
    # Profit + non-cash adjustments, exactly as in the cash-flow statement (D25 p198): 209,341 + 224,195
    adjustments = 224_195_000.0
    pre_wc_cash = p("Beneficio del ejercicio", fy) + adjustments
    other_non_cash = pre_wc_cash - ebitda_stat
    wc = sum(p(m, fy) for m in ["Variación existencias (CF)", "Variación deudores (CF)", "Variación acreedores (CF)",
                                "Variación otros activos y pasivos (CF)", "Efecto conversión en circulante (CF)"])
    tax = p("Pagos por impuestos sobre las ganancias", fy)
    capex = p("Pagos por adquisición de inmovilizado material", fy) + p("Pagos por adquisición de activos intangibles", fy)
    interest = p("Pagos de intereses", fy) + p("Cobros de intereses", fy)
    steps = [
        ("EBITDA (APM, excl. restructuring)", ebitda_apm, "D25 p293"),
        ("Restructuring costs (UK)", restr, "D25 p218 / p265"),
        ("EBITDA (statutory)", ebitda_stat, "subtotal"),
        ("Other non-cash items and reconciling differences", other_non_cash, "residual to the cash-flow statement (provisions, impairment reversals, grants, finance income classified differently)"),
        ("Change in working capital", wc, "D25 p198"),
        ("Income tax paid", tax, "D25 p198"),
        ("Operating cash flow before interest", ebitda_stat + other_non_cash + wc + tax, "subtotal"),
        ("Capex (PP&E + intangibles)", capex, "D25 p198"),
        ("Free cash flow before interest (unlevered)", ebitda_stat + other_non_cash + wc + tax + capex, "subtotal"),
        ("Net interest paid", interest, "D25 p198"),
        ("Free cash flow after interest (cash-flow-statement build)", ebitda_stat + other_non_cash + wc + tax + capex + interest, "result"),
        ("Free cash flow as defined by Vidrala", p("Free cash flow (definición Vidrala)", fy), "D25 p293: change in net debt + dividends + buybacks + FX on debt + IFRS 16 change"),
    ]
    df = pd.DataFrame(steps, columns=["step", "eur", "source"])
    df["eurm"] = (df.eur / 1e6).round(1)
    df["pct_of_ebitda_apm"] = (100 * df.eur / ebitda_apm).round(1)
    # cross-check: our operating cash flow after interest must equal the published operating cash flow
    ocf_pub = p("Efectivo neto actividades de explotación", fy)
    ocf_ours = ebitda_stat + other_non_cash + wc + tax + interest
    assert abs(ocf_ours - ocf_pub) < 1.0, (ocf_ours, ocf_pub)
    return df.drop(columns=["eur"])


# --------------------------------------------------------------------------------------- 6. capital intensity & leverage
def capex_and_leverage():
    rows = []
    for y in (2024, 2025):
        for s in SEGMENTS:
            capex = p("Inversiones del ejercicio (capex)", f"FY{y}", s)
            rev = p("Ventas y prestación de servicios", f"FY{y}", s)
            da = -p("Amortización", f"FY{y}", s)
            rows.append({"year": y, "scope": s, "capex_eurm": capex / 1e6, "capex_pct_sales": 100 * capex / rev, "capex_to_da": capex / da})
        nd = p("Deuda neta (excl. NIIF 16)", f"31/12/{y}")
        eb = p("EBITDA recurrente (APM)", "FY2025") if y == 2025 else p("EBITDA (APM)", "FY2024")
        rows.append({"year": y, "scope": "Group", "net_debt_eurm": nd / 1e6, "net_debt_to_ebitda": nd / eb})
    return pd.DataFrame(rows).round(2)


def run(out_dir=ROOT / "output"):
    out_dir.mkdir(exist_ok=True)
    tables = {"block_b_segment_performance.csv": segment_performance(), "block_b_fx_constant_currency.csv": fx_effect(),
              "block_b_margin_bridge.csv": margin_bridge(), "block_b_working_capital.csv": working_capital(),
              "block_b_ebitda_to_fcf_2025.csv": fcf_bridge_2025(), "block_b_capex_leverage.csv": capex_and_leverage()}
    for n, df in tables.items():
        df.to_csv(out_dir / n, index=False)
    return tables


if __name__ == "__main__":
    pd.set_option("display.width", 220)
    for n, df in run().items():
        print(f"\n=== {n}\n{df.to_string(index=False)}")
