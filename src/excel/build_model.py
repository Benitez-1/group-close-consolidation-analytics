"""Build the Excel model (live formulas): budget 2025, budget vs actual with FX split, price-volume-mix,
6+6 reforecast, and the H1 2026 forecast with back-test. Run after run_all.py (needs output/block_a.duckdb).

    python -m src.excel.build_model
"""
import pathlib
import datetime as dt

import duckdb
import pandas as pd
from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L

from src.block_b import analysis as B

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "output" / "Group_Budget_Forecast_Model.xlsx"

ENT = ["EU01", "UK01", "BR01"]
CCY = {"EU01": "EUR", "UK01": "GBP", "BR01": "BRL"}
ENT_NAME = {"EU01": "Group Europe (EUR)", "UK01": "Group UK & Ireland (GBP)", "BR01": "Group Brazil (BRL)"}
LINES = [("REV", "Revenue"), ("OI", "Other operating income"), ("INV", "Change in finished-goods inventories"),
         ("MAT", "Raw materials & energy"), ("PERS", "Personnel"), ("OPEX", "Other operating expenses")]
POST = [("DA", "Depreciation & amortisation"), ("IMP", "Impairment")]
IFRS_TO_LINE = {"Ventas": "REV", "Otros ingresos": "OI", "Variación de existencias PT y en curso": "INV",
                "Consumos de mercaderías, materias primas y consumibles": "MAT", "Gastos por retribuciones a los empleados": "PERS",
                "Otros gastos": "OPEX", "Gastos por amortización": "DA", "Pérdidas por deterioro de activos no corrientes": "IMP"}
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# ---------------------------------------------------------------- styles
F = "Arial"
f_base = Font(name=F, size=10)
f_bold = Font(name=F, size=10, bold=True)
f_title = Font(name=F, size=14, bold=True, color="1F3864")
f_head = Font(name=F, size=10, bold=True, color="FFFFFF")
f_input = Font(name=F, size=10, color="0000FF")
f_link = Font(name=F, size=10, color="008000")
f_note = Font(name=F, size=9, italic=True, color="595959")
fill_head = PatternFill("solid", fgColor="1F3864")
fill_key = PatternFill("solid", fgColor="FFFF00")
fill_sub = PatternFill("solid", fgColor="D9E1F2")
thin = Side(style="thin", color="BFBFBF")
NUM = '#,##0;(#,##0);"-"'
NUM1 = '#,##0.0;(#,##0.0);"-"'
PCT = '0.0%;(0.0%);"-"'
RATE = "0.0000"


def style_range(ws, rng, font=None, fill=None, fmt=None, bold=False):
    for row in ws[rng]:
        for c in row:
            if font:
                c.font = font
            if bold:
                c.font = Font(name=F, size=10, bold=True, color=c.font.color.rgb if c.font and c.font.color else None)
            if fill:
                c.fill = fill
            if fmt:
                c.number_format = fmt


def header(ws, row, labels, col=1):
    for i, h in enumerate(labels):
        c = ws.cell(row=row, column=col + i, value=h)
        c.font, c.fill = f_head, fill_head
        c.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
    ws.row_dimensions[row].height = 42


def put(ws, ref, value, font=f_base, fmt=None, fill=None, comment=None):
    c = ws[ref]
    c.value = value
    c.font = font
    if fmt:
        c.number_format = fmt
    if fill:
        c.fill = fill
    if comment:
        c.comment = Comment(comment, "model")
    return c


# ---------------------------------------------------------------- data
def load_data():
    con = duckdb.connect(str(ROOT / "output" / "block_a.duckdb"), read_only=True)
    act = con.execute("""
        SELECT t.entity, CAST(substr(t.month,1,4) AS INT) AS year, CAST(substr(t.month,6,2) AS INT) AS month, a.ifrs_line,
               -SUM(tb.movement_lc) / 1000 AS lc_k, -SUM(t.movement_eur) / 1000 AS eur_k
        FROM v_translated t JOIN v_trial_balance_lc tb USING (entity, account, month) JOIN dim_account a USING (account)
        WHERE a.statement = 'PL' AND NOT a.intercompany GROUP BY ALL""").df()
    act = act[act.ifrs_line.isin(IFRS_TO_LINE)].assign(line=lambda d: d.ifrs_line.map(IFRS_TO_LINE))
    act = act.groupby(["entity", "year", "month", "line"], as_index=False)[["lc_k", "eur_k"]].sum()
    act["ebitda_line"] = act.line.isin([k for k, _ in LINES]).astype(int)
    vol = con.execute("""SELECT entity, CAST(substr(month,1,4) AS INT) AS year, product_family AS family,
                                SUM(qty_tonnes) AS tonnes, SUM(cents) / 100000.0 AS revenue_k_lc
                         FROM subledger_sales_invoices WHERE month >= '2024' GROUP BY ALL ORDER BY ALL""").df()
    con.close()
    fx = B.FX.loc["2024-01-01":"2026-06-30", ["GBP", "BRL"]].reset_index()
    return act.sort_values(["entity", "year", "month", "line"]), vol, fx


# ---------------------------------------------------------------- workbook
def build():
    act, vol, fx = load_data()
    wb = Workbook()
    cover = wb.active
    cover.title = "Cover"
    asm = wb.create_sheet("Assumptions")
    bud = wb.create_sheet("Budget_2025")
    pvm = wb.create_sheet("PVM_2025")
    bva = wb.create_sheet("BvA_2025")
    rf = wb.create_sheet("Reforecast_6+6")
    fc = wb.create_sheet("Forecast_H1_2026")
    chk = wb.create_sheet("Checks")
    da = wb.create_sheet("Data_Actuals")
    dv = wb.create_sheet("Data_Volumes")
    er = wb.create_sheet("ECB_Rates")
    for ws in wb.worksheets:
        ws.sheet_view.showGridLines = False

    # ---------------- data sheets
    header(da, 1, ["entity", "year", "month", "line", "amount (k local currency)", "amount (kEUR)", "in EBITDA (1/0)"])
    for i, r in enumerate(act.itertuples(), 2):
        for j, v in enumerate([r.entity, r.year, r.month, r.line, round(r.lc_k, 3), round(r.eur_k, 3), r.ebitda_line], 1):
            da.cell(row=i, column=j, value=v).font = f_base
        da.cell(row=i, column=5).number_format = NUM1
        da.cell(row=i, column=6).number_format = NUM1
    nA = len(act) + 1
    da.cell(row=1, column=9, value="SIMULATED data (Block A), monthly P&L by entity, external lines only (intercompany excluded). "
                                   "Income +, expense -. Source: output/block_a.duckdb, views v_translated / v_trial_balance_lc.").font = f_note
    for c, w in zip("ABCDEFG", (9, 7, 7, 8, 16, 14, 10)):
        da.column_dimensions[c].width = w
    rngA = {k: f"Data_Actuals!${c}$2:${c}${nA}" for k, c in zip(["ent", "yr", "mo", "line", "lc", "eur", "eb"], "ABCDEFG")}

    header(dv, 1, ["entity", "year", "product family", "volume (tonnes)", "revenue (k local currency)"])
    for i, r in enumerate(vol.itertuples(), 2):
        for j, v in enumerate([r.entity, r.year, r.family, round(r.tonnes, 1), round(r.revenue_k_lc, 3)], 1):
            dv.cell(row=i, column=j, value=v).font = f_base
        dv.cell(row=i, column=4).number_format = NUM
        dv.cell(row=i, column=5).number_format = NUM1
    nV = len(vol) + 1
    dv.cell(row=1, column=7, value="SIMULATED sales sub-ledger (Block A): volumes and revenue by product family. "
                                   "Families, prices per tonne and mix are ILLUSTRATIVE assumptions (src/block_a/config.py).").font = f_note
    rngV = {k: f"Data_Volumes!${c}$2:${c}${nV}" for k, c in zip(["ent", "yr", "fam", "t", "rev"], "ABCDE")}

    header(er, 1, ["date", "EUR/GBP", "EUR/BRL"])
    for i, r in enumerate(fx.itertuples(), 2):
        er.cell(row=i, column=1, value=r.Date.to_pydatetime().date()).number_format = "yyyy-mm-dd"
        er.cell(row=i, column=2, value=float(r.GBP)).number_format = RATE
        er.cell(row=i, column=3, value=float(r.BRL)).number_format = RATE
    nF = len(fx) + 1
    er.cell(row=1, column=5, value="PUBLISHED: ECB euro foreign exchange reference rates (units of currency per 1 EUR), daily.").font = f_note
    er.column_dimensions["A"].width = 12
    rD, rG, rB = f"ECB_Rates!$A$2:$A${nF}", f"ECB_Rates!$B$2:$B${nF}", f"ECB_Rates!$C$2:$C${nF}"
    rate_col = {"GBP": rG, "BRL": rB}

    def avg_rate(ccy, d0, d1):
        if ccy == "EUR":
            return 1
        return (f'=AVERAGEIFS({rate_col[ccy]},{rD},">="&DATE({d0.year},{d0.month},{d0.day}),'
                f'{rD},"<="&DATE({d1.year},{d1.month},{d1.day}))')

    # ---------------- Assumptions
    put(asm, "A1", "Assumptions — budget 2025 drivers, FX, thresholds", f_title)
    put(asm, "A2", "Blue = input you can change · Black = formula · Green = link to another sheet · Yellow = key assumption. "
                   "Budget drivers are ILLUSTRATIVE (simulated Block A); FX rates are PUBLISHED (ECB).", f_note)
    header(asm, 4, ["Budget driver (2025 vs 2024 actual)", "Unit", "EU01", "UK01", "BR01", "Note"])
    drivers = [  # key, label, unit, values, fmt, note
        ("vol", "Volume growth (tonnes)", "%", (0.0, 0.01, 0.02), PCT, "Applied to every product family; modest recovery assumed when the budget was set"),
        ("price", "Price change (local currency per tonne)", "%", (0.01, 0.0, 0.04), PCT, "Brazil higher: local inflation"),
        ("eff", "Materials & energy: efficiency target vs 2024 ratio", "pp of revenue", (0.0, 0.0, 0.0), PCT, "0 = same cost-to-sales ratio as 2024"),
        ("oi", "Other operating income growth", "%", (0.0, 0.0, 0.0), PCT, ""),
        ("inv", "Change in finished-goods inventories (budget)", "k LC", (-20000, -10000, -10000), NUM, "Further destocking assumed, about half of 2024"),
        ("pers", "Personnel cost growth", "%", (0.03, 0.04, 0.05), PCT, "Wage inflation"),
        ("opex", "Other operating expenses growth", "%", (0.02, 0.02, 0.02), PCT, ""),
        ("da", "Depreciation & amortisation growth", "%", (0.05, 0.05, 0.05), PCT, "Capex above D&A in 2024"),
        ("imp", "Impairment (budget)", "k LC", (0, 0, 0), NUM, "Not budgeted"),
    ]
    A = {}
    for i, (k, lab, unit, vals, fmt, note) in enumerate(drivers, 5):
        put(asm, f"A{i}", lab)
        put(asm, f"B{i}", unit)
        for j, v in enumerate(vals):
            ref = f"{L(3 + j)}{i}"
            put(asm, ref, v, f_input, fmt, fill_key if k in ("vol", "price") else None)
            A[(k, ENT[j])] = f"Assumptions!${L(3 + j)}${i}"
        put(asm, f"F{i}", note, f_note)
    r = 5 + len(drivers) + 1
    header(asm, r, ["Exchange rates (units per 1 EUR)", "Basis", "EU01 (EUR)", "UK01 (GBP)", "BR01 (BRL)", "Note"])
    put(asm, f"A{r + 1}", "Budget rate 2025 = average 2024 rate")
    put(asm, f"B{r + 1}", "ECB daily average")
    put(asm, f"A{r + 2}", "Actual average rate 2025")
    put(asm, f"B{r + 2}", "ECB daily average")
    for j, e in enumerate(ENT):
        col = L(3 + j)
        put(asm, f"{col}{r + 1}", avg_rate(CCY[e], dt.date(2024, 1, 1), dt.date(2024, 12, 31)), f_link if CCY[e] != "EUR" else f_base, RATE)
        put(asm, f"{col}{r + 2}", avg_rate(CCY[e], dt.date(2025, 1, 1), dt.date(2025, 12, 31)), f_link if CCY[e] != "EUR" else f_base, RATE)
        A[("budget_rate", e)] = f"Assumptions!${col}${r + 1}"
        A[("actual_rate", e)] = f"Assumptions!${col}${r + 2}"
    put(asm, f"F{r + 1}", "Budget rates frozen at the prior-year average (common practice): FX effects are then isolated in BvA", f_note)
    r += 4
    header(asm, r, ["Variance analysis & reforecast", "Unit", "Value", "", "", "Note"])
    put(asm, f"A{r + 1}", "Commentary threshold: absolute variance")
    put(asm, f"B{r + 1}", "kEUR")
    put(asm, f"C{r + 1}", 5502, f_input, NUM)
    put(asm, f"F{r + 1}", "Performance materiality of the simulated group (output/block_a_materiality.csv)", f_note)
    put(asm, f"A{r + 2}", "Commentary threshold: relative variance")
    put(asm, f"B{r + 2}", "%")
    put(asm, f"C{r + 2}", 0.05, f_input, PCT)
    put(asm, f"A{r + 3}", "Reforecast: weight of H1 run-rate applied to H2 budget")
    put(asm, f"B{r + 3}", "%")
    put(asm, f"C{r + 3}", 1.0, f_input, PCT, fill_key)
    put(asm, f"F{r + 3}", "100% = H2 budget scaled by the H1 actual/budget ratio; 0% = keep H2 budget", f_note)
    A["thr_abs"], A["thr_pct"], A["rf_w"] = f"Assumptions!$C${r + 1}", f"Assumptions!$C${r + 2}", f"Assumptions!$C${r + 3}"
    asm.column_dimensions["A"].width = 52
    asm.column_dimensions["B"].width = 16
    for c in "CDE":
        asm.column_dimensions[c].width = 13
    asm.column_dimensions["F"].width = 70

    # ---------------- PVM (budget revenue is built here, by family)
    put(pvm, "A1", "Price–volume–mix: revenue 2025 actual vs budget, by entity and product family (SIMULATED)", f_title)
    put(pvm, "A2", "Price effect = (actual price − budget price) × actual volume · Volume effect = (actual total − budget total volume) × budget mix × budget price · "
                   "Mix effect = actual total volume × (actual mix − budget mix) × budget price. The three add up to the total variance (column Q = 0).", f_note)
    cols = ["Product family", "Volume 2024 (t)", "Revenue 2024 (k LC)", "Price 2024 (LC/t)", "Budget volume 2025 (t)", "Budget price (LC/t)",
            "Budget revenue (k LC)", "Actual volume 2025 (t)", "Actual revenue 2025 (k LC)", "Actual price (LC/t)", "Budget mix", "Actual mix",
            "Price effect (k LC)", "Volume effect (k LC)", "Mix effect (k LC)", "Total variance (k LC)", "Check (must be 0)"]
    PV = {}
    row = 4
    for e in ENT:
        fams = sorted(vol[vol.entity == e].family.unique())
        put(pvm, f"A{row}", f"{ENT_NAME[e]}", f_bold)
        header(pvm, row + 1, cols)
        f0, f1 = row + 2, row + 1 + len(fams)
        tot = f1 + 1
        for i, fam in enumerate(fams):
            rr = f0 + i
            put(pvm, f"A{rr}", fam)
            crit = lambda y: f'{rngV["ent"]},"{e}",{rngV["yr"]},{y},{rngV["fam"]},$A{rr}'
            put(pvm, f"B{rr}", f"=SUMIFS({rngV['t']},{crit(2024)})", f_link, NUM)
            put(pvm, f"C{rr}", f"=SUMIFS({rngV['rev']},{crit(2024)})", f_link, NUM)
            put(pvm, f"D{rr}", f"=IF(B{rr}=0,0,C{rr}*1000/B{rr})", f_base, NUM1)
            put(pvm, f"E{rr}", f"=B{rr}*(1+{A[('vol', e)]})", f_base, NUM)
            put(pvm, f"F{rr}", f"=D{rr}*(1+{A[('price', e)]})", f_base, NUM1)
            put(pvm, f"G{rr}", f"=E{rr}*F{rr}/1000", f_base, NUM)
            put(pvm, f"H{rr}", f"=SUMIFS({rngV['t']},{crit(2025)})", f_link, NUM)
            put(pvm, f"I{rr}", f"=SUMIFS({rngV['rev']},{crit(2025)})", f_link, NUM)
            put(pvm, f"J{rr}", f"=IF(H{rr}=0,0,I{rr}*1000/H{rr})", f_base, NUM1)
            put(pvm, f"K{rr}", f"=IF($E${tot}=0,0,E{rr}/$E${tot})", f_base, PCT)
            put(pvm, f"L{rr}", f"=IF($H${tot}=0,0,H{rr}/$H${tot})", f_base, PCT)
            put(pvm, f"M{rr}", f"=(J{rr}-F{rr})*H{rr}/1000", f_base, NUM)
            put(pvm, f"N{rr}", f"=($H${tot}-$E${tot})*K{rr}*F{rr}/1000", f_base, NUM)
            put(pvm, f"O{rr}", f"=$H${tot}*(L{rr}-K{rr})*F{rr}/1000", f_base, NUM)
            put(pvm, f"P{rr}", f"=M{rr}+N{rr}+O{rr}", f_base, NUM)
            put(pvm, f"Q{rr}", f"=ROUND(P{rr}-(I{rr}-G{rr}),6)", f_base, NUM1)
        put(pvm, f"A{tot}", "Total", f_bold)
        for c in "BCEGHIKLMNOP":
            put(pvm, f"{c}{tot}", f"=SUM({c}{f0}:{c}{f1})", f_bold, PCT if c in "KL" else NUM)
        put(pvm, f"D{tot}", f"=IF(B{tot}=0,0,C{tot}*1000/B{tot})", f_bold, NUM1)
        put(pvm, f"F{tot}", f"=IF(E{tot}=0,0,G{tot}*1000/E{tot})", f_bold, NUM1)
        put(pvm, f"J{tot}", f"=IF(H{tot}=0,0,I{tot}*1000/H{tot})", f_bold, NUM1)
        put(pvm, f"Q{tot}", f"=ROUND(P{tot}-(I{tot}-G{tot}),6)", f_bold, NUM1)
        style_range(pvm, f"A{tot}:Q{tot}", fill=fill_sub)
        eur = tot + 1
        put(pvm, f"A{eur}", "Total in kEUR at budget rate", f_bold)
        for c in "GIMNOP":
            put(pvm, f"{c}{eur}", f"={c}{tot}/{A[('budget_rate', e)]}", f_bold, NUM)
        PV[e] = {"tot": tot, "eur": eur}
        row = eur + 3
    pvm.column_dimensions["A"].width = 30
    for c in range(2, 18):
        pvm.column_dimensions[L(c)].width = 13

    # ---------------- Budget 2025
    put(bud, "A1", "Budget 2025 by entity (SIMULATED) — built from 2024 actuals and the drivers in Assumptions", f_title)
    put(bud, "A2", "Revenue comes from PVM_2025 (volume × price by family). Local currency translated at the budget rate (2024 average).", f_note)
    hdr = ["Line (k local currency / kEUR)"]
    for e in ENT:
        hdr += [f"{e} actual 2024 (k LC)", f"{e} budget 2025 (k LC)", f"{e} budget rate", f"{e} budget 2025 (kEUR)"]
    hdr += ["Group budget 2025 (kEUR)", "Group actual 2024 (kEUR)"]
    header(bud, 4, hdr)
    rows = LINES + [("EBITDA", "EBITDA")] + POST + [("EBIT", "EBIT")]
    BR = {k: 5 + i for i, (k, _) in enumerate(rows)}
    gcol_b, gcol_a = L(2 + 4 * len(ENT)), L(3 + 4 * len(ENT))
    for k, lab in rows:
        rr = BR[k]
        put(bud, f"A{rr}", lab, f_bold if k in ("EBITDA", "EBIT") else f_base)
        for j, e in enumerate(ENT):
            ca, cb, cr, ce = (L(2 + 4 * j + x) for x in range(4))
            if k in ("EBITDA",):
                put(bud, f"{ca}{rr}", f"=SUM({ca}{BR['REV']}:{ca}{BR['OPEX']})", f_bold, NUM)
                put(bud, f"{cb}{rr}", f"=SUM({cb}{BR['REV']}:{cb}{BR['OPEX']})", f_bold, NUM)
            elif k == "EBIT":
                put(bud, f"{ca}{rr}", f"={ca}{BR['EBITDA']}+{ca}{BR['DA']}+{ca}{BR['IMP']}", f_bold, NUM)
                put(bud, f"{cb}{rr}", f"={cb}{BR['EBITDA']}+{cb}{BR['DA']}+{cb}{BR['IMP']}", f_bold, NUM)
            else:
                put(bud, f"{ca}{rr}", f'=SUMIFS({rngA["lc"]},{rngA["ent"]},"{e}",{rngA["yr"]},2024,{rngA["line"]},"{k}")', f_link, NUM)
                formula = {
                    "REV": f"=PVM_2025!G{PV[e]['tot']}",
                    "OI": f"={ca}{rr}*(1+{A[('oi', e)]})",
                    "INV": f"={A[('inv', e)]}",
                    "MAT": f"=-{cb}{BR['REV']}*(-{ca}{rr}/{ca}{BR['REV']}-{A[('eff', e)]})",
                    "PERS": f"={ca}{rr}*(1+{A[('pers', e)]})",
                    "OPEX": f"={ca}{rr}*(1+{A[('opex', e)]})",
                    "DA": f"={ca}{rr}*(1+{A[('da', e)]})",
                    "IMP": f"={A[('imp', e)]}",
                }[k]
                put(bud, f"{cb}{rr}", formula, f_link if k == "REV" else f_base, NUM)
            put(bud, f"{cr}{rr}", f"={A[('budget_rate', e)]}", f_link, RATE)
            put(bud, f"{ce}{rr}", f"={cb}{rr}/{cr}{rr}", f_bold if k in ("EBITDA", "EBIT") else f_base, NUM)
        put(bud, f"{gcol_b}{rr}", "=" + "+".join(f"{L(5 + 4 * j)}{rr}" for j in range(len(ENT))), f_bold, NUM)
        if k == "EBITDA":
            put(bud, f"{gcol_a}{rr}", f"=SUM({gcol_a}{BR['REV']}:{gcol_a}{BR['OPEX']})", f_bold, NUM)
        elif k == "EBIT":
            put(bud, f"{gcol_a}{rr}", f"={gcol_a}{BR['EBITDA']}+{gcol_a}{BR['DA']}+{gcol_a}{BR['IMP']}", f_bold, NUM)
        else:
            put(bud, f"{gcol_a}{rr}", f'=SUMIFS({rngA["eur"]},{rngA["yr"]},2024,{rngA["line"]},"{k}")', f_link, NUM)
        if k in ("EBITDA", "EBIT"):
            style_range(bud, f"A{rr}:{gcol_a}{rr}", fill=fill_sub)
    rr = BR["EBIT"] + 2
    put(bud, f"A{rr}", "EBITDA margin (budget, kEUR)", f_bold)
    put(bud, f"{gcol_b}{rr}", f"=IF({gcol_b}{BR['REV']}=0,0,{gcol_b}{BR['EBITDA']}/{gcol_b}{BR['REV']})", f_bold, PCT)
    put(bud, f"{gcol_a}{rr}", f"=IF({gcol_a}{BR['REV']}=0,0,{gcol_a}{BR['EBITDA']}/{gcol_a}{BR['REV']})", f_bold, PCT)
    bud.column_dimensions["A"].width = 36
    for c in range(2, 16):
        bud.column_dimensions[L(c)].width = 14
    bud.freeze_panes = "B5"

    # ---------------- BvA 2025
    put(bva, "A1", "Budget vs actual 2025 and vs prior year, with FX effect isolated (kEUR, SIMULATED)", f_title)
    put(bva, "A2", "Income +, expense −: a positive variance is always favourable. FX effect = actual at actual rates − actual at budget rates; "
                   "operational variance = actual at budget rates − budget. 'Commentary' flags variances above BOTH thresholds in Assumptions.", f_note)
    bcols = ["Line", "Actual 2025", "Budget 2025", "Variance vs budget", "Variance %", "Fav / Unfav", "Commentary required",
             "Actual 2025 at budget rates", "FX effect", "Operational variance", "Actual 2024", "Variance vs PY", "Variance vs PY %"]
    BV = {}
    row = 4
    for blk in ENT + ["GROUP"]:
        put(bva, f"A{row}", ENT_NAME.get(blk, "Group (sum of entities, intercompany excluded)"), f_bold)
        header(bva, row + 1, bcols)
        R = {k: row + 2 + i for i, (k, _) in enumerate(rows)}
        for k, lab in rows:
            rr = R[k]
            bold = k in ("EBITDA", "EBIT")
            put(bva, f"A{rr}", lab, f_bold if bold else f_base)
            for c in "BCHK":
                if k == "EBITDA":
                    put(bva, f"{c}{rr}", f"=SUM({c}{R['REV']}:{c}{R['OPEX']})", f_bold, NUM)
                elif k == "EBIT":
                    put(bva, f"{c}{rr}", f"={c}{R['EBITDA']}+{c}{R['DA']}+{c}{R['IMP']}", f_bold, NUM)
                elif blk == "GROUP":
                    put(bva, f"{c}{rr}", "=" + "+".join(f"{c}{BV[e][k]}" for e in ENT), f_base, NUM)
                else:
                    j = ENT.index(blk)
                    base_crit = f'{rngA["ent"]},"{blk}",{rngA["line"]},"{k}"'
                    f_ = {"B": f"=SUMIFS({rngA['eur']},{base_crit},{rngA['yr']},2025)",
                          "C": f"=Budget_2025!{L(5 + 4 * j)}{BR[k]}",
                          "H": f"=SUMIFS({rngA['lc']},{base_crit},{rngA['yr']},2025)/{A[('budget_rate', blk)]}",
                          "K": f"=SUMIFS({rngA['eur']},{base_crit},{rngA['yr']},2024)"}[c]
                    put(bva, f"{c}{rr}", f_, f_link, NUM)
            put(bva, f"D{rr}", f"=B{rr}-C{rr}", f_bold if bold else f_base, NUM)
            put(bva, f"E{rr}", f"=IF(C{rr}=0,0,D{rr}/ABS(C{rr}))", f_base, PCT)
            put(bva, f"F{rr}", f'=IF(D{rr}>=0,"Fav","Unfav")', f_base)
            put(bva, f"G{rr}", f'=IF(AND(ABS(D{rr})>={A["thr_abs"]},ABS(E{rr})>={A["thr_pct"]}),"YES","")', f_bold)
            put(bva, f"I{rr}", f"=B{rr}-H{rr}", f_base, NUM)
            put(bva, f"J{rr}", f"=H{rr}-C{rr}", f_base, NUM)
            put(bva, f"L{rr}", f"=B{rr}-K{rr}", f_base, NUM)
            put(bva, f"M{rr}", f"=IF(K{rr}=0,0,L{rr}/ABS(K{rr}))", f_base, PCT)
            if bold:
                style_range(bva, f"A{rr}:M{rr}", fill=fill_sub)
        mr = R["EBIT"] + 1
        put(bva, f"A{mr}", "EBITDA margin", f_bold)
        for c in "BCHK":
            put(bva, f"{c}{mr}", f"=IF({c}{R['REV']}=0,0,{c}{R['EBITDA']}/{c}{R['REV']})", f_bold, PCT)
        BV[blk] = R | {"margin": mr}
        row = mr + 3
    # Top-3 operational variances (entity lines only) via helper list
    put(bva, f"A{row}", "Top 3 operational variances (entity lines, at budget rates)", f_bold)
    header(bva, row + 1, ["Rank", "Entity – line", "Operational variance", "Cause (simulated case)", "Proposed action"])
    hr = row + 6
    put(bva, f"O{hr - 1}", "Helper: |operational variance| by entity–line", f_note)
    helper = []
    for e in ENT:
        for k, lab in LINES + POST:
            helper.append((f"{e} – {lab}", f"J{BV[e][k]}"))
    for i, (lab, ref) in enumerate(helper):
        put(bva, f"O{hr + i}", lab, f_base)
        put(bva, f"P{hr + i}", f"={ref}", f_base, NUM)
        put(bva, f"Q{hr + i}", f"=ABS(P{hr + i})+ROW()/1000000", f_base, NUM)  # tiny tie-breaker
    h0, h1 = hr, hr + len(helper) - 1
    TOP = row + 2
    for n in range(3):
        rr = TOP + n
        put(bva, f"A{rr}", n + 1)
        put(bva, f"B{rr}", f"=INDEX($O${h0}:$O${h1},MATCH(LARGE($Q${h0}:$Q${h1},{n + 1}),$Q${h0}:$Q${h1},0))")
        put(bva, f"C{rr}", f"=INDEX($P${h0}:$P${h1},MATCH(LARGE($Q${h0}:$Q${h1},{n + 1}),$Q${h0}:$Q${h1},0))", f_base, NUM)
    BV["TOP"] = TOP
    commentary = [
        ("Volumes 8% below budget in every family (volume effect −51.1m at budget rates); prices slightly below budget (−8.6m); "
         "mix +2.5m (shift towards spirits). Consistent with the published UK sales decline (−8.1% at constant currency).",
         "Rebase the H2 reforecast to the lower volume run-rate; customer-by-customer volume review; "
         "align the cost base (the UK restructuring booked in Oct-2025 goes in this direction)."),
        ("Price effect −25.1m: average price 3.5% below budget, mainly wine (−4.1% per tonne); volume −9.0m (−1.2%); mix −0.7m.",
         "Pricing review by family and customer; check energy-cost pass-through clauses before the next contract round; "
         "protect mix in spirits and food."),
        ("Not budgeted (budget kept 2024 level). Mirrors the published UK segment figure (33.3m vs 9.7m in 2024), whose nature "
         "is not disclosed (note 22, 'Otros').",
         "Identify the nature; if non-recurring, exclude it from underlying EBITDA and from the 2026 budget baseline."),
    ]
    for n, (cause, action) in enumerate(commentary):
        put(bva, f"D{TOP + n}", cause, f_base)
        put(bva, f"E{TOP + n}", action, f_base)
        bva[f"D{TOP + n}"].alignment = bva[f"E{TOP + n}"].alignment = Alignment(wrap_text=True, vertical="top")
        bva.row_dimensions[TOP + n].height = 60
    put(bva, f"A{TOP + 4}", "Commentary written for the default assumptions. If you change the drivers, the ranking updates automatically; "
                            "re-write the cause and action.", f_note)
    bva.column_dimensions["A"].width = 36
    bva.column_dimensions["B"].width = 34
    for c in range(3, 14):
        bva.column_dimensions[L(c)].width = 14
    bva.column_dimensions["D"].width = 60
    bva.column_dimensions["E"].width = 60
    bva.column_dimensions["O"].width = 40

    # ---------------- Reforecast 6+6
    put(rf, "A1", "Reforecast 6+6 (kEUR, SIMULATED): six months of actuals + six months of budget adjusted by the H1 run-rate", f_title)
    put(rf, "A2", "Budget phased by the 2024 monthly profile. H2 reforecast = H2 budget × (1 + weight × (H1 actual / H1 budget − 1)). "
                  "The last rows compare the reforecast made in July with the full-year actual.", f_note)
    header(rf, 4, ["Entity / measure"] + MONTHS + ["FY", "H1", "H2", "Variance %"])
    RFR = {}
    row = 5
    for blk in ENT + ["GROUP"]:
        for meas, crit_k in (("Revenue", f'{rngA["line"]},"REV"'), ("EBITDA", f'{rngA["eb"]},1')):
            name = ENT_NAME.get(blk, "Group")
            put(rf, f"A{row}", f"{name} — {meas}", f_bold)
            r24, rb, ra, rr_ = row + 1, row + 2, row + 3, row + 4
            labels = {r24: "Actual 2024 (phasing basis)", rb: "Budget 2025", ra: "Actual 2025", rr_: "Reforecast 6+6"}
            for r_, lab in labels.items():
                put(rf, f"A{r_}", f"  {lab}", f_bold if r_ == rr_ else f_base)
            bud_ref = f"BvA_2025!C{BV[blk]['REV' if meas == 'Revenue' else 'EBITDA']}"
            for m in range(1, 13):
                c = L(1 + m)
                if blk == "GROUP":
                    for r_ in (r24, rb, ra):
                        put(rf, f"{c}{r_}", "=" + "+".join(f"{c}{RFR[(e, meas)][k]}" for e in ENT for k in ([r_ - row - 1]) ), f_base, NUM)
                else:
                    ent_c = f'{rngA["ent"]},"{blk}"'
                    put(rf, f"{c}{r24}", f"=SUMIFS({rngA['eur']},{ent_c},{rngA['yr']},2024,{rngA['mo']},{m},{crit_k})", f_link, NUM)
                    put(rf, f"{c}{rb}", f"=IF($N${r24}=0,0,{bud_ref}*{c}{r24}/$N${r24})", f_base, NUM)
                    put(rf, f"{c}{ra}", f"=SUMIFS({rngA['eur']},{ent_c},{rngA['yr']},2025,{rngA['mo']},{m},{crit_k})", f_link, NUM)
                if m <= 6:
                    put(rf, f"{c}{rr_}", f"={c}{ra}", f_bold, NUM)
                else:
                    put(rf, f"{c}{rr_}", f"=IF($O${rb}=0,{c}{rb},{c}{rb}*(1+{A['rf_w']}*($O${ra}/$O${rb}-1)))", f_bold, NUM)
            for r_ in (r24, rb, ra, rr_):
                put(rf, f"N{r_}", f"=SUM(B{r_}:M{r_})", f_bold, NUM)
                put(rf, f"O{r_}", f"=SUM(B{r_}:G{r_})", f_base, NUM)
                put(rf, f"P{r_}", f"=SUM(H{r_}:M{r_})", f_base, NUM)
            v1, v2 = row + 5, row + 6
            put(rf, f"A{v1}", "  Reforecast vs budget (FY)", f_note)
            put(rf, f"N{v1}", f"=N{rr_}-N{rb}", f_base, NUM)
            put(rf, f"Q{v1}", f"=IF(N{rb}=0,0,N{v1}/ABS(N{rb}))", f_base, PCT)
            put(rf, f"A{v2}", "  Reforecast error vs final actual (FY)", f_note)
            put(rf, f"N{v2}", f"=N{rr_}-N{ra}", f_base, NUM)
            put(rf, f"Q{v2}", f"=IF(N{ra}=0,0,N{v2}/ABS(N{ra}))", f_base, PCT)
            style_range(rf, f"A{rr_}:P{rr_}", fill=fill_sub)
            RFR[(blk, meas)] = {0: r24, 1: rb, 2: ra, "rf": rr_, "v1": v1, "v2": v2}
            row = v2 + 2
    rf.column_dimensions["A"].width = 44
    for c in range(2, 18):
        rf.column_dimensions[L(c)].width = 11
    rf.freeze_panes = "B5"

    # ---------------- Forecast H1 2026 (PUBLISHED data)
    put(fc, "A1", "Forecast H1 2026 sales and back-test (kEUR, PUBLISHED data: Vidrala, S.A.)", f_title)
    put(fc, "A2", "Built with information published up to the FY2025 results (25-Feb-2026) and ECB rates to 31-Dec-2025; H1 2026 actuals used only "
                  "to score the forecast. Same method as src/forecast/forecast_h1_2026.py. Brazil excluded (perimeter change: Chile).", f_note)
    SEGF = [("Vidrala Europe", "EUR"), ("UK & Ireland", "GBP")]
    src = {("Q1", y): ("Ventas (gráfico, redondeado)", f"Q1 {y}", "Results presentation Q1 {y}, slide 7 (EURm, rounded)") for y in (2024, 2025)}
    header(fc, 4, ["Published inputs (kEUR)", "Q1 2024", "H1 2024", "9M 2024", "FY 2024", "Q1 2025", "H1 2025", "9M 2025", "FY 2025", "Actual H1 2026"])
    FR = {}
    for i, (s, ccy) in enumerate(SEGF):
        rr = 5 + i
        put(fc, f"A{rr}", s)
        vals = []
        for y in (2024, 2025):
            vals += [(B.p("Ventas (gráfico, redondeado)", f"Q1 {y}", s), f"Results presentation Q1 {y}, slide 7 (chart, rounded to EURm)"),
                     (B.p("Ingresos ordinarios del segmento", f"H1 {y}", s), f"CNMV half-year report H1 {y}, section IV.11"),
                     (B.p("Ventas (gráfico, redondeado)", f"9M {y}", s), f"Results presentation 9M {y}, slide 7 (chart, rounded to EURm)"),
                     (B.p("Ventas (sin prestación de servicios)", f"FY{y}", s), f"Annual report {y + (1 if y == 2024 else 0)}: FY2025 accounts p291 Annex I")]
        vals.append((B.p("Ingresos ordinarios del segmento", "H1 2026", s), "CNMV half-year report H1 2026, section IV.11 — used ONLY for the back-test"))
        for j, (v, note) in enumerate(vals):
            put(fc, f"{L(2 + j)}{rr}", round(v / 1000, 1), f_input, NUM, comment=f"PUBLISHED. Source: {note}")
        FR[s] = rr
    # quarters
    header(fc, 8, ["Quarterly sales (kEUR)", "Q1 2024", "Q2 2024", "Q3 2024", "Q4 2024", "Q1 2025", "Q2 2025", "Q3 2025", "Q4 2025"])
    put(fc, "K8", "Q2 = H1 − Q1 · Q3 = 9M − H1 · Q4 = FY − 9M", f_note)
    QR, RR, LR = {}, {}, {}
    for i, (s, ccy) in enumerate(SEGF):
        r_in, rr = FR[s], 9 + i
        put(fc, f"A{rr}", s)
        for y, off in ((2024, 0), (2025, 4)):
            q1, h1, m9, fy = (f"{L(2 + off + k)}{r_in}" for k in range(4))
            for k, f_ in enumerate([f"={q1}", f"={h1}-{q1}", f"={m9}-{h1}", f"={fy}-{m9}"]):
                put(fc, f"{L(2 + off + k)}{rr}", f_, f_base, NUM)
        QR[s] = rr
    header(fc, 12, ["Quarterly average rate (per EUR)"] + [f"Q{q} {y}" for y in (2024, 2025) for q in (1, 2, 3, 4)])
    for i, (s, ccy) in enumerate(SEGF):
        rr = 13 + i
        put(fc, f"A{rr}", f"{s} ({ccy})")
        k = 0
        for y in (2024, 2025):
            for q in (1, 2, 3, 4):
                d0 = dt.date(y, 3 * q - 2, 1)
                d1 = (pd.Timestamp(d0) + pd.offsets.QuarterEnd(0)).date()
                put(fc, f"{L(2 + k)}{rr}", avg_rate(ccy, d0, d1), f_link if ccy != "EUR" else f_base, RATE)
                k += 1
        RR[s] = rr
    header(fc, 16, ["Quarterly sales in local currency (k LC)"] + [f"Q{q} {y}" for y in (2024, 2025) for q in (1, 2, 3, 4)])
    for i, (s, ccy) in enumerate(SEGF):
        rr = 17 + i
        put(fc, f"A{rr}", s)
        for k in range(8):
            c = L(2 + k)
            put(fc, f"{c}{rr}", f"={c}{QR[s]}*{c}{RR[s]}", f_base, NUM)
        LR[s] = rr
    header(fc, 20, ["Constant-currency growth vs same quarter 2024", "Q1 2025", "Q2 2025", "Q3 2025", "Q4 2025"])
    YR = {}
    for i, (s, ccy) in enumerate(SEGF):
        rr = 21 + i
        put(fc, f"A{rr}", s)
        for k in range(4):
            put(fc, f"{L(2 + k)}{rr}", f"={L(6 + k)}{LR[s]}/{L(2 + k)}{LR[s]}-1", f_base, PCT)
        YR[s] = rr
    # drivers
    header(fc, 24, ["Drivers (set before seeing the actual)", "Growth pessimistic (weakest quarter)", "Growth base (avg Q3–Q4 2025)",
                    "Growth optimistic (strongest quarter)", "Rate 31-Dec-2025 (frozen)", "FX shock", "H1 2025 (k LC)"])
    DR = {}
    for i, (s, ccy) in enumerate(SEGF):
        rr = 25 + i
        y = YR[s]
        put(fc, f"A{rr}", s)
        put(fc, f"B{rr}", f"=MIN(B{y}:E{y})", f_base, PCT)
        put(fc, f"C{rr}", f"=AVERAGE(D{y}:E{y})", f_base, PCT, fill_key)
        put(fc, f"D{rr}", f"=MAX(B{y}:E{y})", f_base, PCT)
        if ccy == "EUR":
            put(fc, f"E{rr}", 1, f_base, RATE)
            put(fc, f"F{rr}", 0, f_input, PCT)
        else:
            put(fc, f"E{rr}", f"=INDEX({rate_col[ccy]},MATCH(DATE(2025,12,31),{rD},1))", f_link, RATE)
            put(fc, f"F{rr}", 0.05, f_input, PCT, comment="The 5% shock Vidrala uses in its own FX sensitivity (FY2025 accounts p230, note 6)")
        put(fc, f"G{rr}", f"=F{LR[s]}+G{LR[s]}", f_base, NUM)
        DR[s] = rr
    # scenarios
    header(fc, 28, ["Forecast H1 2026 (kEUR)", "Pessimistic", "Base", "Optimistic", "Seasonal naive (H1 2025)", "Actual H1 2026"])
    SR = {}
    for i, (s, ccy) in enumerate(SEGF):
        rr, d = 29 + i, DR[s]
        put(fc, f"A{rr}", s)
        put(fc, f"B{rr}", f"=G{d}*(1+B{d})/(E{d}*(1+F{d}))", f_base, NUM)
        put(fc, f"C{rr}", f"=G{d}*(1+C{d})/E{d}", f_bold, NUM)
        put(fc, f"D{rr}", f"=G{d}*(1+D{d})/(E{d}*(1-F{d}))", f_base, NUM)
        put(fc, f"E{rr}", f"=G{FR[s]}", f_base, NUM)
        put(fc, f"F{rr}", f"=J{FR[s]}", f_link, NUM)
        SR[s] = rr
    tr = 31
    put(fc, f"A{tr}", "Total", f_bold)
    for c in "BCDEF":
        put(fc, f"{c}{tr}", f"={c}29+{c}30", f_bold, NUM)
    style_range(fc, f"A{tr}:F{tr}", fill=fill_sub)
    # back-test
    header(fc, 33, ["Back-test", "Error base", "Error naive", "Actual avg rate H1 2026", "Actual growth (LC)", "Error from growth (pp)",
                    "Error from FX (pp)", "Actual within range?"])
    BTR = {}
    for i, (s, ccy) in enumerate(SEGF):
        rr, d, sr = 34 + i, DR[s], SR[s]
        put(fc, f"A{rr}", s)
        put(fc, f"B{rr}", f"=C{sr}/F{sr}-1", f_bold, PCT)
        put(fc, f"C{rr}", f"=E{sr}/F{sr}-1", f_base, PCT)
        put(fc, f"D{rr}", avg_rate(ccy, dt.date(2026, 1, 1), dt.date(2026, 6, 30)), f_link if ccy != "EUR" else f_base, RATE)
        put(fc, f"E{rr}", f"=F{sr}*D{rr}/G{d}-1", f_base, PCT)
        put(fc, f"F{rr}", f"=(G{d}*(1+C{d})-F{sr}*D{rr})/D{rr}/F{sr}", f_base, PCT)
        put(fc, f"G{rr}", f"=(G{d}*(1+C{d})/E{d}-G{d}*(1+C{d})/D{rr})/F{sr}", f_base, PCT)
        put(fc, f"H{rr}", f'=IF(AND(F{sr}>=B{sr},F{sr}<=D{sr}),"YES","NO")', f_bold)
        BTR[s] = rr
    put(fc, "A36", "Mean absolute error", f_bold)
    put(fc, "B36", "=AVERAGE(ABS(B34),ABS(B35))", f_bold, PCT)
    put(fc, "C36", "=AVERAGE(ABS(C34),ABS(C35))", f_bold, PCT)
    put(fc, "I33", "Error from growth + error from FX = total base error (see Checks)", f_note)
    # sensitivity
    header(fc, 38, ["Sensitivity of the base case (both segments)", "Impact (kEUR)", "% of base total"])
    sens = [("Vidrala Europe growth ±1 pp", f"=G{DR['Vidrala Europe']}*0.01/E{DR['Vidrala Europe']}"),
            ("UK & Ireland growth ±1 pp", f"=G{DR['UK & Ireland']}*0.01/E{DR['UK & Ireland']}"),
            ("GBP ±5% vs EUR", f"=G{DR['UK & Ireland']}*(1+C{DR['UK & Ireland']})*(1/(E{DR['UK & Ireland']}*0.95)-1/E{DR['UK & Ireland']})")]
    for i, (lab, f_) in enumerate(sens):
        rr = 39 + i
        put(fc, f"A{rr}", lab)
        put(fc, f"B{rr}", f_, f_base, NUM)
        put(fc, f"C{rr}", f"=B{rr}/$C$31", f_base, PCT)
    fc.column_dimensions["A"].width = 44
    for c in range(2, 12):
        fc.column_dimensions[L(c)].width = 16

    # ---------------- Checks
    put(chk, "A1", "Checks — every line must show TRUE", f_title)
    header(chk, 3, ["Check", "Value", "Expected", "OK?", "Source of expected value"])
    checks = [
        ("Group actual revenue 2025 (kEUR) = published continuing revenue", f"=BvA_2025!B{BV['GROUP']['REV']}", 1467277,
         "Vidrala FY2025 accounts p195: sales 1,465,160 + services 2,117", 1),
        ("Group actual revenue 2024 (kEUR) = published, excl. Italy", f"=BvA_2025!K{BV['GROUP']['REV']}", 1574161,
         "Vidrala FY2025 accounts p195 and p218: 1,591,177 less Italy 17,016", 1),
        ("Group actual EBITDA 2025 + UK restructuring = published APM EBITDA", f"=BvA_2025!B{BV['GROUP']['EBITDA']}+13668", 441046,
         "Vidrala FY2025 accounts p293 (APM excludes 13,668 restructuring)", 1),
    ]
    for e in ENT:
        checks.append((f"PVM {e}: price + volume + mix = total revenue variance", f"=PVM_2025!Q{PV[e]['tot']}", 0, "Identity", 0.001))
    checks.append(("BvA group revenue: FX effect + operational variance = total variance",
                   f"=BvA_2025!I{BV['GROUP']['REV']}+BvA_2025!J{BV['GROUP']['REV']}-BvA_2025!D{BV['GROUP']['REV']}", 0, "Identity", 0.001))
    for s in ("Vidrala Europe", "UK & Ireland"):
        r_ = BTR[s]
        checks.append((f"Forecast {s}: error from growth + error from FX = total base error",
                       f"=Forecast_H1_2026!F{r_}+Forecast_H1_2026!G{r_}-Forecast_H1_2026!B{r_}", 0, "Identity", 1e-9))
    py = {"Vidrala Europe": 371387.3, "UK & Ireland": 257424.9}
    for s, v in py.items():
        checks.append((f"Forecast base {s} = Python model (src/forecast)", f"=Forecast_H1_2026!C{SR[s]}", v, "output/forecast_h1_2026_scenarios.csv", 1))
    checks.append(("Budget: group budget EBITDA (kEUR) is computed", f"=Budget_2025!{gcol_b}{BR['EBITDA']}", None, "Must be a number", None))
    for i, (lab, f_, exp, srcnote, tol) in enumerate(checks, 4):
        put(chk, f"A{i}", lab)
        put(chk, f"B{i}", f_, f_link, NUM1)
        if exp is None:
            put(chk, f"D{i}", f"=ISNUMBER(B{i})", f_bold)
        else:
            put(chk, f"C{i}", exp, f_input, NUM1)
            put(chk, f"D{i}", f"=ABS(B{i}-C{i})<={tol}", f_bold)
        put(chk, f"E{i}", srcnote, f_note)
    last = 3 + len(checks)
    put(chk, f"A{last + 2}", "ALL CHECKS PASS", f_bold)
    put(chk, f"D{last + 2}", f"=AND(D4:D{last})", f_bold, fill=fill_key)
    chk.column_dimensions["A"].width = 70
    chk.column_dimensions["B"].width = 16
    chk.column_dimensions["C"].width = 16
    chk.column_dimensions["E"].width = 70

    # ---------------- Cover
    put(cover, "A1", "Group budget, variance & forecast model", f_title)
    put(cover, "A2", "Part of the portfolio case 'Group close, consolidation & financial analytics' — independent exercise, no relationship with Vidrala, S.A.", f_note)
    guide = [
        ("Assumptions", "Budget drivers, FX rates (ECB), thresholds. Change the BLUE cells and everything recalculates.", "Simulated drivers / Published FX"),
        ("Budget_2025", "Budget by entity built from 2024 actuals × drivers; local currency → EUR at budget rate.", "Simulated"),
        ("PVM_2025", "Revenue variance by product family split into price, volume and mix.", "Simulated"),
        ("BvA_2025", "Actual vs budget vs prior year by entity and group; FX effect isolated; commentary flags; top-3 variances.", "Simulated"),
        ("Reforecast_6+6", "Six months actual + six months budget adjusted by the H1 run-rate; accuracy vs full-year actual.", "Simulated"),
        ("Forecast_H1_2026", "Driver-based H1 2026 sales forecast with 3 scenarios, back-test, error decomposition and sensitivity.", "PUBLISHED (Vidrala)"),
        ("Checks", "Ties to published figures and internal identities. Must all be TRUE.", "—"),
        ("Data_Actuals / Data_Volumes", "Monthly actuals and volumes exported from the Block A database (do not edit).", "Simulated"),
        ("ECB_Rates", "Daily ECB reference rates GBP and BRL (do not edit).", "Published"),
    ]
    header(cover, 4, ["Sheet", "What it does", "Data"])
    for i, (a, b_, c) in enumerate(guide, 5):
        put(cover, f"A{i}", a, f_bold)
        put(cover, f"B{i}", b_)
        put(cover, f"C{i}", c)
    r = 5 + len(guide) + 1
    put(cover, f"A{r}", "Colour code", f_bold)
    put(cover, f"A{r + 1}", "1,000", f_input)
    put(cover, f"B{r + 1}", "Blue: hard-coded input you can change")
    put(cover, f"A{r + 2}", "1,000", f_base)
    put(cover, f"B{r + 2}", "Black: formula")
    put(cover, f"A{r + 3}", "1,000", f_link)
    put(cover, f"B{r + 3}", "Green: link to another sheet")
    put(cover, f"A{r + 4}", "1,000", f_input, fill=fill_key)
    put(cover, f"B{r + 4}", "Yellow fill: key assumption")
    put(cover, f"A{r + 6}", "Units: kEUR unless stated; k LC = thousands of local currency. Income +, expense −.", f_note)
    put(cover, f"A{r + 7}", "Example: set Assumptions!D6 (UK price change) from 1.5% to 3.0% → Budget_2025, PVM_2025 and BvA_2025 update.", f_note)
    cover.column_dimensions["A"].width = 26
    cover.column_dimensions["B"].width = 100
    cover.column_dimensions["C"].width = 22

    for ws in wb.worksheets:
        for row_ in ws.iter_rows():
            for c in row_:
                if c.font is None or c.font.name != F:
                    c.font = Font(name=F, size=c.font.size if c.font and c.font.size else 10, bold=c.font.bold if c.font else False,
                                  italic=c.font.italic if c.font else False, color=c.font.color if c.font else None)
    wb.save(OUT)
    return OUT, BV


if __name__ == "__main__":
    out, _ = build()
    print(out)
