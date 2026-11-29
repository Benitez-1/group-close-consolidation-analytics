"""Reconciliation of the simulated consolidated figures with Vidrala's published figures.

status: PASS / FAIL against the tolerance fixed in TOLERANCES.md before calculating;
        CHECK = figure that was NOT a calibration target (reported, no pass/fail threshold was set).
"""
import pandas as pd

from . import config as C
from . import targets as T

SEG_LINES = {  # published segment metric -> IFRS line(s) in the simulated statements
    "Ventas y prestación de servicios": ["Ventas", "Prestación de servicios"],
    "Otros ingresos": ["Otros ingresos"],
    "Variación de existencias PT y en curso": ["Variación de existencias PT y en curso"],
    "Consumos": ["Consumos de mercaderías, materias primas y consumibles"],
    "Gastos de personal": ["Gastos por retribuciones a los empleados"],
    "Amortización": ["Gastos por amortización"],
    "Otros gastos": ["Otros gastos"],
    "Ingresos financieros": ["Ingresos financieros"],
    "Gastos financieros": ["Gastos financieros"],
    "Impuesto": ["Gasto por impuesto sobre las ganancias"],
}
TOL = {"Ventas y prestación de servicios": 0.005, "Consumos": 0.02, "Gastos de personal": 0.02,
       "Amortización": 0.02, "Otros gastos": 0.02, "Otros ingresos": 0.02, "Variación de existencias PT y en curso": 0.02}
EBITDA_LINES = ["Ventas", "Prestación de servicios", "Otros ingresos", "Variación de existencias PT y en curso",
                "Consumos de mercaderías, materias primas y consumibles", "Gastos por retribuciones a los empleados", "Otros gastos"]


def _row(area, item, period, simulated, published, tol=None, source="", note=""):
    dev = simulated / published - 1 if published else float("nan")
    status = "CHECK" if tol is None else ("PASS" if abs(dev) <= tol + 1e-12 else "FAIL")
    return {"area": area, "item": item, "period": period, "simulated_keur": round(simulated / 1000, 1),
            "published_keur": round(published / 1000, 1), "deviation_pct": round(dev * 100, 2),
            "tolerance_pct": None if tol is None else tol * 100, "status": status, "source": source, "note": note}


def reconciliation(con) -> pd.DataFrame:
    pl = con.execute("SELECT entity, year, ifrs_line, SUM(amount_eur) AS eur FROM v_pl_entity_year "
                     "WHERE NOT intercompany GROUP BY ALL").df()
    rows = []
    # 1) segment P&L lines by year
    for e, meta in C.ENTITIES.items():
        seg = meta["segment"]
        for y in C.YEARS:
            for metric, lines in SEG_LINES.items():
                sim = pl[(pl.entity == e) & (pl.year == y) & (pl.ifrs_line.isin(lines))].eur.sum()
                pub = T.pub(metric, f"FY{y}", seg)
                rows.append(_row(f"Segment P&L – {seg}", metric, f"FY{y}", sim, pub, TOL.get(metric), "D25 p217-218 note 4",
                                 "" if metric in TOL else "not in the tolerance table: includes FX remeasurement of intercompany payables"))
    # 2) group revenue (2024: published total includes Italy Jan-Feb, which is outside the simulated perimeter)
    for y in C.YEARS:
        sim = pl[(pl.year == y) & pl.ifrs_line.isin(["Ventas", "Prestación de servicios"])].eur.sum()
        pub = T.pub("Ventas", f"FY{y}") + T.pub("Prestación de servicios", f"FY{y}")
        italy = T.pub("Ventas y prestación de servicios", "FY2024", "Italy") if y == 2024 else 0.0
        rows.append(_row("Group", "Revenue (continuing, excl. Italy)", f"FY{y}", sim, pub - italy, 0.005, "D25 p195, p218",
                         f"published {pub/1000:,.0f} less Italy {italy/1000:,.0f}" if italy else ""))
    # 3) year-end working capital
    bs = con.execute("SELECT month, account, SUM(balance_eur) AS eur FROM v_consolidated_tb WHERE month IN ('2024-12','2025-12') GROUP BY ALL").df()
    for y in C.YEARS:
        m = f"{y}-12"
        b = lambda accs: bs[(bs.month == m) & bs.account.isin(accs)].eur.sum()
        rows.append(_row("Working capital", "Trade receivables (gross)", f"31/12/{y}", b(["4300"]),
                         T.pub("Clientes por ventas y prestación de servicios (bruto)", f"31/12/{y}"), 0.02, "D25 p250 note 12",
                         "calibration target (payment-term factor)"))
        rows.append(_row("Working capital", "Trade payables (incl. accruals)", f"31/12/{y}", -b(["4000", "4009"]),
                         T.pub("Acreedores comerciales", f"31/12/{y}"), 0.02, "D25 p260 note 17", "calibration target (payment-term factor)"))
        rows.append(_row("Working capital", "Inventories (net)", f"31/12/{y}", b(["3100", "3500"]), T.pub("Existencias", f"31/12/{y}"),
                         0.02 if y == 2024 else None, "D25 p193", "calibration target" if y == 2024 else
                         "not calibrated: outcome of 2025 inventory movements and FX"))
        rows.append(_row("Fixed assets", "PP&E + right-of-use + intangibles", f"31/12/{y}", b(["2130", "2813"]),
                         sum(T.pub(x, f"31/12/{y}") for x in ("Inmovilizado material", "Activos por derechos de uso", "Otros activos intangibles")),
                         None, "D25 p193", "2024: opening balance set to reach it; 2025: outcome of capex, depreciation and FX"))
        gw = con.execute(f"SELECT entity, balance_eur FROM v_translated WHERE account = '2040' AND month = '{m}'").df().set_index("entity").balance_eur
        for e, pub in (("UK01", {2024: 2_305_000, 2025: 2_190_000}), ("BR01", {2024: 58_749_000, 2025: 58_982_000})):
            rows.append(_row("FX translation", f"Goodwill {C.ENTITIES[e]['segment']}", f"31/12/{y}", gw[e], pub[y], None, "D25 p238 note 8",
                             "constant amount in local currency translated at the ECB closing rate"))
    # 4) translation differences of the year vs published OCI
    cta = con.execute("SELECT month, SUM(cta_eur) AS cta FROM v_cta WHERE month IN ('2024-12','2025-12') GROUP BY ALL").df().set_index("month").cta
    sim_oci = {2024: -cta["2024-12"], 2025: -(cta["2025-12"] - cta["2024-12"])}
    for y in C.YEARS:
        rows.append(_row("FX translation", "Translation differences in OCI", f"FY{y}", sim_oci[y],
                         T.pub("Diferencias de conversión (OCI del ejercicio)", f"FY{y}"), None, "D25 p196",
                         "not calibrated: depends on simulated net assets in GBP/BRL and on ECB rates"))
    # 5) EBITDA: group (APM) and by segment and quarter (not calibrated: quarterly cost phasing is an assumption)
    q = con.execute("""SELECT t.entity, m.year, m.quarter, SUM(-t.movement_eur) AS eur FROM v_translated t
                       JOIN dim_account a USING (account) JOIN dim_month m USING (month)
                       WHERE a.statement = 'PL' AND NOT a.intercompany AND a.ifrs_line IN ({})
                       GROUP BY ALL""".format(",".join(f"'{l}'" for l in EBITDA_LINES))).df()
    restr = -T.pub("Costes de reestructuración incluidos en el segmento", "FY2025", "UK & Ireland")
    for y in C.YEARS:
        sim = q[q.year == y].eur.sum() + (restr if y == 2025 else 0)
        pub = T.pub("EBITDA recurrente (APM)", "FY2025") if y == 2025 else (T.pub("EBITDA (APM)", "FY2024") - 4_600_000)
        rows.append(_row("EBITDA", "Group EBITDA (APM, excl. restructuring)", f"FY{y}", sim, pub, None, "D25 p277, p291-293",
                         "2024 published 454.0m less Italy 4.6m" if y == 2024 else ""))
        for e, meta in C.ENTITIES.items():
            for qq, period, metric, unit_note in ((1, f"Q1 {y}", "EBITDA (gráfico, redondeado)", "chart rounded to EURm"),
                                                  (4, f"Q4 {y}", "EBITDA" + (" (excl. restructuring 13.7m)" if e == "UK01" and y == 2025 else ""), "")):
                sim = q[(q.entity == e) & (q.year == y) & (q.quarter == qq)].eur.sum() + (restr if (e == "UK01" and y == 2025 and qq == 4) else 0)
                pub = T.pub(metric, period, meta["segment"])
                rows.append(_row("EBITDA by quarter", f"EBITDA {meta['segment']}", period, sim, pub, None,
                                 "P1Q24/P1Q25 slide 7" if qq == 1 else "D25 p291 Annex I",
                                 "not calibrated: costs phased by assumption" + (f"; {unit_note}" if unit_note else "")))
    return pd.DataFrame(rows)
