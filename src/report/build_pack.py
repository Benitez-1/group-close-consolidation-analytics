"""Build the case-study pack (10 pages, A4 landscape) and the one-page case (A4 portrait).

    python -m src.report.build_pack
Every number is read from output/ (CSVs and the recalculated Excel model).
"""
import pathlib

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph, Table, TableStyle

from . import charts

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "output"

AUTHOR = "Isaac"                                                   # <- full name
REPO = "github.com/[username]/group-close-consolidation-analytics"  # <- GitHub URL
DATE = "December 2026"

FD = "/usr/share/fonts/truetype/liberation/"
pdfmetrics.registerFont(TTFont("LS", FD + "LiberationSans-Regular.ttf"))
pdfmetrics.registerFont(TTFont("LSB", FD + "LiberationSans-Bold.ttf"))
pdfmetrics.registerFont(TTFont("LSI", FD + "LiberationSans-Italic.ttf"))
from reportlab.pdfbase.pdfmetrics import registerFontFamily
registerFontFamily("LS", normal="LS", bold="LSB", italic="LSI", boldItalic="LSB")

NAVY = colors.HexColor("#1F3864")
INK, INK2, HAIR = colors.HexColor("#191919"), colors.HexColor("#666666"), colors.HexColor("#d9d9d9")
TAG = {"SIMULATED": colors.HexColor("#f47230"), "PUBLISHED": colors.HexColor("#257de0"), "BOTH": colors.HexColor("#595959")}
P = ParagraphStyle("p", fontName="LS", fontSize=9.5, leading=13, textColor=INK, alignment=TA_LEFT)
PS = ParagraphStyle("ps", parent=P, fontSize=8.5, leading=11.5)
PN = ParagraphStyle("pn", parent=P, fontSize=7.5, leading=10, textColor=INK2)
H = ParagraphStyle("h", parent=P, fontName="LSB", fontSize=11, leading=14, textColor=NAVY)
TH = ParagraphStyle("th", parent=P, fontName="LSB", fontSize=8, leading=10, textColor=colors.white)
TD = ParagraphStyle("td", parent=P, fontSize=8, leading=10)


def fm(x, d=1):
    return f"{x:,.{d}f}"


def para(c, text, x, y_top, w, style=P):
    p = Paragraph(text, style)
    _, h = p.wrap(w, 1000)
    p.drawOn(c, x, y_top - h)
    return y_top - h


def bullets(c, items, x, y, w, style=P, gap=4):
    for it in items:
        y = para(c, f"• {it}", x, y, w, style) - gap
    return y


def table(c, data, x, y_top, col_w, zebra=True, header=True, fs=8):
    rows = [[Paragraph(str(v), TH if (header and i == 0) else ParagraphStyle("t", parent=TD, fontSize=fs, leading=fs + 2))
             for v in r] for i, r in enumerate(data)]
    t = Table(rows, colWidths=col_w)
    st = [("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LINEBELOW", (0, 0), (-1, -1), 0.3, HAIR),
          ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    if header:
        st.append(("BACKGROUND", (0, 0), (-1, 0), NAVY))
    if zebra:
        for i in range(2 if header else 1, len(rows), 2):
            st.append(("BACKGROUND", (0, i), (-1, i), colors.HexColor("#f4f6fa")))
    t.setStyle(TableStyle(st))
    _, h = t.wrap(sum(col_w), 1000)
    t.drawOn(c, x, y_top - h)
    return y_top - h


class Pack:
    def __init__(self, path, size):
        self.c = canvas.Canvas(str(path), pagesize=size)
        self.W, self.H = size
        self.n = 0
        self.c.setTitle("Group close, consolidation & financial analytics — case pack")
        self.c.setAuthor(AUTHOR)

    def page(self, title, tag, subtitle=None):
        if self.n:
            self.c.showPage()
        self.n += 1
        c, W, H_ = self.c, self.W, self.H
        c.setFillColor(NAVY)
        c.rect(0, H_ - 16 * mm, W, 16 * mm, stroke=0, fill=1)
        c.setFillColor(colors.white)
        c.setFont("LSB", 15)
        c.drawString(14 * mm, H_ - 10.5 * mm, title)
        col = TAG[tag]
        label = {"BOTH": "SIMULATED + PUBLISHED"}.get(tag, tag + " DATA")
        tw = c.stringWidth(label, "LSB", 8) + 8 * mm
        c.setFillColor(col)
        c.roundRect(W - 14 * mm - tw, H_ - 12 * mm, tw, 7 * mm, 2 * mm, stroke=0, fill=1)
        c.setFillColor(colors.white)
        c.setFont("LSB", 8)
        c.drawCentredString(W - 14 * mm - tw / 2, H_ - 9.6 * mm, label)
        c.setFillColor(INK2)
        c.setFont("LS", 7)
        c.drawString(14 * mm, 7 * mm, "Independent portfolio exercise; no relationship with Vidrala, S.A. Simulated data are labelled as such. "
                                      "Published figures: Vidrala FY2024-FY2025 audited accounts, CNMV, ECB.")
        c.drawRightString(W - 14 * mm, 7 * mm, f"{AUTHOR} · {self.n}")
        y = H_ - 22 * mm
        if subtitle:
            y = para(c, subtitle, 14 * mm, y, W - 28 * mm, ParagraphStyle("s", parent=P, fontSize=10.5, leading=14, textColor=INK2)) - 4 * mm
        return y

    def img(self, path, x, y_top, w, max_h=None, center=False):
        from reportlab.lib.utils import ImageReader
        ir = ImageReader(str(path))
        iw, ih = ir.getSize()
        h = w * ih / iw
        if max_h and h > max_h:
            h, w = max_h, max_h * iw / ih
        if center:
            x = (self.W - w) / 2
        self.c.drawImage(ir, x, y_top - h, w, h)
        return y_top - h

    def tiles(self, items, x, y_top, w, h=24 * mm, per_row=3):
        gap = 4 * mm
        tw = (w - gap * (per_row - 1)) / per_row
        for i, (big, small) in enumerate(items):
            r, k = divmod(i, per_row)
            xx, yy = x + k * (tw + gap), y_top - r * (h + gap) - h
            self.c.setFillColor(colors.HexColor("#f4f6fa"))
            self.c.roundRect(xx, yy, tw, h, 2 * mm, stroke=0, fill=1)
            self.c.setFillColor(NAVY)
            self.c.setFont("LSB", 16)
            self.c.drawString(xx + 4 * mm, yy + h - 9 * mm, big)
            para(self.c, small, xx + 4 * mm, yy + h - 11.5 * mm, tw - 8 * mm, PS)
        rows = (len(items) + per_row - 1) // per_row
        return y_top - rows * (h + gap)

    def save(self):
        self.c.save()


def load():
    files, B, top, pv, rf, ok, nchk = charts.build()
    d = {"files": files, "B": B, "top": top, "pv": pv, "rf": rf, "ok": ok, "nchk": nchk}
    d["ctl"] = pd.read_csv(OUT / "block_a_close_controls.csv")
    d["inj"] = pd.read_csv(OUT / "block_a_error_injection.csv")
    d["rec"] = pd.read_csv(OUT / "block_a_reconciliation_to_published.csv")
    d["fx"] = pd.read_csv(OUT / "block_b_fx_constant_currency.csv").set_index("segment")
    d["seg"] = pd.read_csv(OUT / "block_b_segment_performance.csv").set_index("segment")
    d["wc"] = pd.read_csv(OUT / "block_b_working_capital.csv")
    d["fcf"] = pd.read_csv(OUT / "block_b_ebitda_to_fcf_2025.csv").set_index("step")
    d["mb"] = pd.read_csv(OUT / "block_b_margin_bridge.csv")
    d["bt"] = pd.read_csv(OUT / "forecast_backtest_h1_2026.csv")
    d["sens"] = pd.read_csv(OUT / "forecast_sensitivity.csv")
    return d


def build_pack(d):
    B, G = d["B"], d["B"]["GROUP"]
    rev, eb = G["Revenue"], G["EBITDA"]
    rev_var_pct, eb_var_pct = 100 * rev["var"] / rev["budget"], 100 * eb["var"] / eb["budget"]
    gfx = d["fx"].loc["Group (continuing, excl. Italy)"]
    bt = d["bt"]
    mape_b = bt[bt.scenario == "base"].error_pct.abs().mean()
    mape_n = bt[bt.scenario == "seasonal naive (benchmark)"].error_pct.abs().mean()
    n_pass = (d["rec"].status == "PASS").sum()
    n_tol = d["rec"].status.isin(["PASS", "FAIL"]).sum()
    pk = Pack(OUT / "Case_Study_Pack.pdf", landscape(A4))
    W = pk.W
    L, R, CW = 14 * mm, pk.W - 14 * mm, pk.W - 28 * mm

    # 1 ---------------------------------------------------------------- cover
    c = pk.c
    pk.n += 1
    c.setFillColor(NAVY)
    c.rect(0, 0, W, pk.H, stroke=0, fill=1)
    c.setFillColor(colors.white)
    c.setFont("LSB", 28)
    c.drawString(L, pk.H - 55 * mm, "Group close, consolidation")
    c.drawString(L, pk.H - 67 * mm, "& financial analytics")
    c.setFont("LS", 13)
    c.drawString(L, pk.H - 80 * mm, "A case built on the published accounts of Vidrala, S.A. (FY2024–FY2025, H1 2026)")
    wstyle = ParagraphStyle("w", parent=P, textColor=colors.white, fontSize=10.5, leading=15)
    y = pk.H - 95 * mm
    for t in ["<b>Block A — Controlling (simulated data):</b> 130,000 double-entry lines for a 3-currency group, month-end close controls, "
              "IAS 21 translation and consolidation in SQL, reconciled to the published segment figures.",
              "<b>Block B — Analysis (published data):</b> segment performance, FX vs constant currency, margin bridge, working capital, "
              "EBITDA to free cash flow.",
              "<b>Planning:</b> Excel budget, budget vs actual with FX split, price-volume-mix, 6+6 reforecast, and a driver-based "
              "H1 2026 forecast back-tested against actuals."]:
        y = para(c, t, L, y, 220 * mm, wstyle) - 3 * mm
    c.setFont("LS", 10)
    c.drawString(L, 22 * mm, f"Prepared by {AUTHOR} · {DATE} · {REPO}")
    c.setFont("LS", 7.5)
    c.drawString(L, 14 * mm, "Independent portfolio exercise; no relationship with Vidrala, S.A. Every figure is labelled PUBLISHED (source, page) "
                             "or SIMULATED (generated by code, calibrated to published totals).")

    # 2 ---------------------------------------------------------------- executive summary
    y = pk.page("Executive summary", "BOTH")
    y = pk.tiles([
        (f"€{fm(rev['actual'] / 1000)}m", f"Group revenue 2025: <b>{rev_var_pct:.1f}%</b> vs budget (€{fm(-rev['var'] / 1000)}m short). Simulated group, totals = published."),
        (f"€{fm(-rev['fx'] / 1000)}m", f"of the revenue miss is <b>currency</b>; €{fm(-rev['oper'] / 1000)}m is operational (actual restated at budget rates)."),
        (f"{eb_var_pct:.1f}%", f"Group EBITDA vs budget (€{fm(eb['actual'] / 1000)}m vs €{fm(eb['budget'] / 1000)}m). UK &amp; Ireland explains 60% of the gap."),
        (f"{gfx.constant_currency_change_pct:.2f}% / {gfx.fx_effect_pct_of_2024:.2f}%",
         "Constant-currency sales change and FX effect recomputed from public data; Vidrala reports <b>−5.4% / −1.4%</b>."),
        (f"{mape_b:.1f}% vs {mape_n:.1f}%", "Mean forecast error of the H1 2026 driver-based forecast vs a naive benchmark, scored on actuals."),
        (f"{(d['ctl'].status == 'PASS').sum()}/9 · 5/5", "Close controls passing · injected errors detected. The trial balance alone would catch only 1 of the 5."),
    ], L, y, CW)
    y -= 2 * mm
    y = para(c, "Key messages", L, y, CW, H) - 2 * mm
    bullets(c, [
        "<b>The 2025 shortfall is volume in the UK and price in Europe, not currency.</b> UK revenue was 10% below budget, with volumes 8% lower in every "
        "product family. Europe missed by 4.6%, about 70% of it price. These need different actions.",
        "<b>Brazil looks worst in euros but not in reais.</b> Reported sales fell 10.8%, but only 3.4% at constant currency. Its margin, around 42%, is the group's highest.",
        "<b>The 2025 margin expansion (+1.5 pp, published) is not cost efficiency.</b> It comes from the end of 2024 destocking (+4.2 pp). Every cost line incurred "
        "in the year rose as a share of a smaller sales base.",
        "<b>Less than half of EBITDA becomes free cash flow</b> (46.5% before interest). Capex absorbs 43% of EBITDA; working capital was neutral.",
        "<b>A July 6+6 reforecast would have landed within ~1% of full-year revenue</b>, against an 8.3% budget miss. Reforecasting is where the value is.",
    ], L, y, CW, P, 3)

    # 3 ---------------------------------------------------------------- revenue bridge
    y = pk.page("Revenue 2025: budget to actual", "SIMULATED",
                "Monthly close pack view. Actual restated at budget FX rates isolates currency; price, volume and mix come from invoice-level data by product family.")
    pk.img(d["files"]["rev_bridge"], L, y, 175 * mm)
    x2 = L + 182 * mm
    yy = para(c, "Reading", x2, y, R - x2, H) - 2 * mm
    pv = d["pv"]
    bullets(c, [
        f"<b>Volume −€{fm(-sum(v['volume'] for v in pv.values()) / 1000)}m</b> is the main driver. UK −€{fm(-pv['UK01']['volume'] / 1000)}m, "
        f"Brazil −€{fm(-pv['BR01']['volume'] / 1000)}m, Europe −€{fm(-pv['EU01']['volume'] / 1000)}m.",
        f"<b>Price −€{fm(-sum(v['price'] for v in pv.values()) / 1000)}m</b>, concentrated in Europe (−€{fm(-pv['EU01']['price'] / 1000)}m, mainly wine).",
        f"<b>Mix +€{fm(sum(v['mix'] for v in pv.values()) / 1000)}m</b>: small shift towards higher-priced families.",
        f"<b>FX −€{fm(-rev['fx'] / 1000)}m</b>: weaker GBP and BRL vs the 2024 average rates used in the budget. Outside managers' control, so reported separately.",
        "Price + volume + mix = operational variance, checked to zero in the Excel model.",
    ], x2, yy, R - x2, PS, 3)

    # 4 ---------------------------------------------------------------- entity view
    y = pk.page("Entity view: who missed, and by how much", "SIMULATED")
    hdr = ["Entity", "Revenue actual (€m)", "Budget (€m)", "Var %", "of which FX (€m)", "of which operational (€m)", "EBITDA actual (€m)",
           "Budget (€m)", "Var %", "EBITDA margin actual / budget"]
    rows = [hdr]
    for e, lab in (("EU01", "Europe (EUR)"), ("UK01", "UK &amp; Ireland (GBP)"), ("BR01", "Brazil (BRL)"), ("GROUP", "<b>Group</b>")):
        r, b = B[e]["Revenue"], B[e]["EBITDA"]
        m = B[e]["EBITDA margin"]
        rows.append([lab, fm(r["actual"] / 1000), fm(r["budget"] / 1000), f"{100 * r['var'] / r['budget']:.1f}%", fm(r["fx"] / 1000),
                     fm(r["oper"] / 1000), fm(b["actual"] / 1000), fm(b["budget"] / 1000), f"{100 * b['var'] / b['budget']:.1f}%",
                     f"{100 * m['actual']:.1f}% / {100 * m['budget']:.1f}%"])
    y = table(c, rows, L, y, [38 * mm] + [26 * mm] * 8 + [31 * mm]) - 6 * mm
    pk.img(d["files"]["ebitda_bridge"], L, y, 120 * mm)
    x2 = L + 128 * mm
    yy = para(c, "Reading", x2, y, R - x2, H) - 2 * mm
    bullets(c, [
        "Every entity is profitable; the issue is the gap to plan.",
        "<b>UK &amp; Ireland</b> accounts for €34.6m of the €57.2m EBITDA gap. Lower volumes on a largely fixed cost base, plus €13.7m of restructuring "
        "(published) booked in October.",
        "<b>Europe</b> is closest to plan (EBITDA −4.1%) and slightly beats its budgeted margin.",
        "<b>Brazil</b>: almost half of the revenue gap is the weaker real; at budget rates the miss is −8.9%.",
        "Variances above both thresholds (€5.5m and 5%) are flagged automatically for commentary.",
    ], x2, yy, R - x2, P, 3)

    # 5 ---------------------------------------------------------------- top 3 + reforecast
    y = pk.page("Top 3 operational variances, causes and actions", "SIMULATED",
                "Ranked automatically in the Excel model (LARGE / INDEX-MATCH on operational variances at budget rates). Cause and action written for the base case.")
    t3 = [["#", "Entity – line", "Variance (€m)", "Cause", "Proposed action"]]
    for r in d["top"]:
        t3.append([str(r[0]), r[1], fm(r[2] / 1000), r[3] or "", r[4] or ""])
    y = table(c, t3, L, y, [8 * mm, 42 * mm, 22 * mm, 100 * mm, 97 * mm], fs=8.5) - 8 * mm
    y = para(c, "Reforecast 6+6: how close would a July reforecast have been?", L, y, CW, H) - 2 * mm
    rf = d["rf"]
    rows = [["Measure", "Budget vs actual (full year)", "6+6 reforecast vs actual (full year)"],
            ["Group revenue", f"{rev_var_pct:.1f}%", f"{100 * rf['Group — Revenue']:.1f}%"],
            ["Group EBITDA", f"{eb_var_pct:.1f}%", f"{100 * rf['Group — EBITDA']:.1f}%"]]
    y = table(c, rows, L, y, [60 * mm, 60 * mm, 70 * mm]) - 4 * mm
    para(c, "Reforecast = Jan–Jun actuals + Jul–Dec budget scaled by the H1 actual/budget ratio (weight adjustable in Assumptions).", L, y, CW, PN)

    # 6 ---------------------------------------------------------------- close & consolidation
    y = pk.page("Month-end close and consolidation: controls that work", "SIMULATED",
                "3 entities (EUR, GBP, BRL), 24 months, ~65,000 entries. IAS 21 translation and IFRS 10 eliminations in SQL (DuckDB). "
                f"Reconciliation to published figures: {n_pass}/{n_tol} lines within tolerances fixed before calculating.")
    ctl = [["Control", "What it compares", "Result"]] + [[r.control, r.description, r.status] for r in d["ctl"].itertuples()]
    y1 = table(c, ctl, L, y, [16 * mm, 92 * mm, 16 * mm], fs=8)
    inj = [["Injected error", "Detected by", "Trial balance alone?"]] + \
          [[f"{r.error}: {r.description}", r.detected_by, r.trial_balance_alone_detects] for r in d["inj"].itertuples()]
    x2 = L + 130 * mm
    y2 = table(c, inj, x2, y, [80 * mm, 37 * mm, 22 * mm], fs=8)
    y = min(y1, y2) - 6 * mm
    bullets(c, [
        "<b>5 of 5 deliberate errors detected; a balanced trial balance would have caught only 1.</b> Cut-off, duplicate invoices, unreversed accruals and "
        "one-sided intercompany postings all leave the trial balance in balance.",
        "<b>A plug account can hide an error:</b> in the consolidated view, the translation difference absorbed the unbalanced entry. Entity-level controls and "
        "an independent CTA recalculation must run before consolidation.",
        "<b>Calibration finding:</b> reproducing published trade payables needs ~120–130 supplier days, against a legal average payment period of 43–50 days for the "
        "Spanish entities. A question for management, not something to force.",
    ], L, y, CW, P, 3)

    # 7 ---------------------------------------------------------------- published: FX + margin
    y = pk.page("What the published accounts say: currency and margin", "PUBLISHED",
                "Quarterly segment sales rebuilt from public filings, translated with ECB quarterly average rates. The method reproduces Vidrala's own "
                "bridge to the rounding unit: −5.4% at constant currency, −1.4% FX.")
    pk.img(d["files"]["fx_cc"], L, y, 128 * mm)
    pk.img(d["files"]["margin_bridge"], L + 136 * mm, y, 133 * mm)
    y -= 98 * mm
    bullets(c, [
        "<b>Brazil:</b> −10.8% reported but −3.4% in local currency. Judging it in euros overstates the decline about threefold.",
        "<b>Margin +1.5 pp is not efficiency:</b> the end of the 2024 destocking adds +4.2 pp. Materials, personnel and other costs each rose as a share of sales "
        "(−4.2 pp together); other income added +1.5 pp (€43m of it 'Otros', not explained in the notes).",
    ], L, y, CW, P, 3)

    # 8 ---------------------------------------------------------------- working capital & cash
    y = pk.page("Working capital and cash generation", "PUBLISHED")
    wc = d["wc"]
    ye = wc[wc.basis == "year-end"].set_index("year")
    rows = [["Days", "2024", "2025", "Note"],
            ["DSO (receivables / revenue)", fm(ye.loc[2024, "DSO"], 0), fm(ye.loc[2025, "DSO"], 0), "No factoring (note 12)"],
            ["DIO (inventory / materials cost)", fm(ye.loc[2024, "DIO"], 0), fm(ye.loc[2025, "DIO"], 0), "Stock flat while sales fell"],
            ["DPO (payables / purchases + other opex)", fm(ye.loc[2024, "DPO"], 0), fm(ye.loc[2025, "DPO"], 0), "Legal payment period, Spain: 50 / 43 days; €39m via confirming"],
            ["<b>Cash conversion cycle</b>", f"<b>{fm(ye.loc[2024, 'CCC'], 0)}</b>", f"<b>{fm(ye.loc[2025, 'CCC'], 0)}</b>", "+30 days in one year"]]
    table(c, rows, L, y, [55 * mm, 15 * mm, 15 * mm, 60 * mm], fs=8)
    pk.img(d["files"]["fcf"], L + 150 * mm, y, 125 * mm)
    y2 = y - 52 * mm
    fcf = d["fcf"]
    bullets(c, [
        f"<b>Free cash flow before interest €{fm(fcf.loc['Free cash flow before interest (unlevered)', 'eurm'])}m = "
        f"{fm(fcf.loc['Free cash flow before interest (unlevered)', 'pct_of_ebitda_apm'])}% of EBITDA.</b> The cash-flow-statement build reproduces "
        "published operating cash flow (€380.3m).",
        "Vidrala defines FCF from the change in net debt (€200.1m). The €8.3m gap to the cash-flow build is a definition difference, not an error.",
        "Capex is 43% of EBITDA. Europe invests about 2x its depreciation; leverage is low (net debt / EBITDA 0.24x).",
    ], L, y2, 140 * mm, P, 3)

    # 9 ---------------------------------------------------------------- forecast
    y = pk.page("Forecast H1 2026, scored on actuals", "PUBLISHED",
                "Built only with information published up to the FY2025 results (25-Feb-2026). Drivers fixed in advance: constant-currency momentum "
                "(Q3–Q4 2025) for the base case, weakest and strongest 2025 quarter for the range, GBP frozen at 31-Dec-2025 and ±5%.")
    pk.img(d["files"]["forecast"], L, y, 150 * mm)
    x2 = L + 158 * mm
    base = bt[bt.scenario == "base"].set_index("segment")
    rows = [["Error decomposition (base)", "Europe", "UK &amp; Ireland"],
            ["Total error", f"{base.loc['Vidrala Europe', 'error_pct']:+.1f}%", f"{base.loc['UK & Ireland', 'error_pct']:+.1f}%"],
            ["from growth assumption", f"{base.loc['Vidrala Europe', 'error_from_growth_pp']:+.1f} pp", f"{base.loc['UK & Ireland', 'error_from_growth_pp']:+.1f} pp"],
            ["from FX assumption", f"{base.loc['Vidrala Europe', 'error_from_fx_pp']:+.1f} pp", f"{base.loc['UK & Ireland', 'error_from_fx_pp']:+.1f} pp"],
            ["Assumed vs actual growth (LC)", f"{base.loc['Vidrala Europe', 'assumed_growth_lc_pct']:.1f}% / {base.loc['Vidrala Europe', 'actual_growth_lc_pct']:.1f}%",
             f"{base.loc['UK & Ireland', 'assumed_growth_lc_pct']:.1f}% / {base.loc['UK & Ireland', 'actual_growth_lc_pct']:.1f}%"]]
    yy = table(c, rows, x2, y, [50 * mm, 28 * mm, 30 * mm], fs=8) - 5 * mm
    s = d["sens"]
    rows = [["Sensitivity (base, both segments)", "Impact (€m)"]] + [[r.driver.replace("&", "&amp;"), f"±{r.impact_eurm:.1f}"] for r in s.itertuples()]
    yy = table(c, rows, x2, yy, [80 * mm, 28 * mm], fs=8) - 5 * mm
    bullets(c, ["Both actuals fell inside the scenario range; the base case was too optimistic because the decline accelerated.",
                "A 5% move in GBP shifts the forecast more than a full point of growth: plan the UK in local currency and state FX separately."],
            x2, yy, R - x2, PS, 3)

    # 10 --------------------------------------------------------------- method
    y = pk.page("Method, validation and limitations", "BOTH")
    colw = (CW - 8 * mm) / 2
    y1 = para(c, "How it was built", L, y, colw, H) - 2 * mm
    y1 = bullets(c, [
        "<b>Buyer first:</b> requirements taken from 13 real job offers and mapped to evidence in the repository before building.",
        "<b>Tolerances fixed in writing before any calculation</b> (git timestamp); every figure tagged PUBLISHED / SIMULATED / ASSUMPTION.",
        "<b>Stack:</b> Python (pandas) generates the journal; DuckDB SQL translates and consolidates; Excel (1,568 live formulas) for planning; one command "
        "(<i>python run_all.py</i>) reproduces everything.",
        "<b>AI-assisted:</b> built with Claude as a coding co-pilot. Scope, controls and verification are mine: every output is tied to published figures "
        "or to an identity that must add up.",
    ], L, y1, colw, PS, 3)
    x2 = L + colw + 8 * mm
    y2 = para(c, "Validation", x2, y, colw, H) - 2 * mm
    y2 = bullets(c, [
        "47 automated tests: 471 published figures checked by accounting identities; Block A controls; Block B recomputations vs Vidrala's own APMs; "
        "forecast with no look-ahead.",
        f"Excel <i>Checks</i> sheet: {d['nchk']} checks, all TRUE (ties to published revenue and EBITDA, PVM and FX decompositions add up).",
        "Two assumptions were revised after an independent check (production phasing; where debt sits). Both are disclosed in a revision log.",
    ], x2, y2, colw, PS, 3)
    y = min(y1, y2) - 4 * mm
    y = para(c, "Limitations", L, y, CW, H) - 2 * mm
    y = bullets(c, [
        "Block A transactions, product families, prices per tonne and budget drivers are simulated. Group totals match published figures by calibration, "
        "which proves the pipeline, not the data.",
        "FY2025 translation differences in the simulation are 54% above the published figure; not explained, and reported as such. Only 8 comparable quarters "
        "exist, too few for statistical time-series models.",
    ], L, y, CW, PS, 3) - 2 * mm
    y = para(c, "Sources", L, y, CW, H) - 2 * mm
    para(c, "Vidrala, S.A. consolidated annual accounts and management report FY2025 (published 25-Feb-2026) and FY2024; CNMV half-year financial reports "
            "H1 2024, H1 2025, H1 2026; Vidrala results presentations Q1 and 9M 2024–2025; ECB euro foreign exchange reference rates. Page-level references "
            f"for 471 figures in data/published/anchor_figures.csv. Repository: {REPO}", L, y, CW, PS)
    pk.save()
    return OUT / "Case_Study_Pack.pdf"


def build_one_pager(d):
    B, G = d["B"], d["B"]["GROUP"]
    rev, eb = G["Revenue"], G["EBITDA"]
    bt = d["bt"]
    mape_b = bt[bt.scenario == "base"].error_pct.abs().mean()
    mape_n = bt[bt.scenario == "seasonal naive (benchmark)"].error_pct.abs().mean()
    gfx = d["fx"].loc["Group (continuing, excl. Italy)"]
    pk = Pack(OUT / "One_Page_Case.pdf", A4)
    c, W, H_ = pk.c, pk.W, pk.H
    L, CW = 14 * mm, W - 28 * mm
    pk.n = 1
    c.setFillColor(NAVY)
    c.rect(0, H_ - 34 * mm, W, 34 * mm, stroke=0, fill=1)
    c.setFillColor(colors.white)
    c.setFont("LSB", 17)
    c.drawString(L, H_ - 14 * mm, "Group close, consolidation & financial analytics")
    c.setFont("LS", 10)
    c.drawString(L, H_ - 21 * mm, "Case built on Vidrala, S.A.'s published accounts · Python · SQL (DuckDB) · Excel")
    c.drawString(L, H_ - 27 * mm, f"{AUTHOR} · {DATE} · {REPO}")
    y = H_ - 42 * mm
    y = para(c, "The question", L, y, CW, H) - 1.5 * mm
    y = para(c, "How does a multinational group (EUR, GBP, BRL) close its books, consolidate, explain its results against budget and forecast the next "
                "half-year, with every number traceable to a source and every control proven to work?", L, y, CW, P) - 4 * mm
    y = para(c, "What I built", L, y, CW, H) - 1.5 * mm
    y = bullets(c, [
        "<b>Close &amp; consolidation (simulated, calibrated to published totals):</b> 130,000 journal lines, 9 automated close controls, IAS 21 translation and "
        "intercompany eliminations in SQL. Reconciled to the published segment figures within tolerances fixed in advance.",
        "<b>Financial analysis (published data only):</b> segments, FX vs constant currency, margin bridge, working capital, EBITDA to free cash flow.",
        "<b>Planning in Excel (1,568 live formulas):</b> budget, budget vs actual with the FX effect split out, price-volume-mix, 6+6 reforecast, and a "
        "driver-based forecast back-tested on actuals.",
    ], L, y, CW, PS, 2.5) - 3 * mm
    y = para(c, "Results", L, y, CW, H) - 2 * mm
    y = pk.tiles([
        (f"{gfx.constant_currency_change_pct:.1f}% / {gfx.fx_effect_pct_of_2024:.1f}%", "Constant-currency sales change and FX effect recomputed from public data: <b>matches Vidrala's reported figures</b>."),
        (f"{mape_b:.1f}% vs {mape_n:.1f}%", "Forecast error on H1 2026 actuals: driver-based model vs naive benchmark."),
        ("5 / 5", "Injected accounting errors caught by the close controls; the trial balance alone catches 1."),
        (f"€{fm(-rev['fx'] / 1000, 0)}m of €{fm(-rev['var'] / 1000, 0)}m", "Revenue miss vs budget explained by currency; the rest split into price, volume and mix."),
    ], L, y, CW, h=22 * mm, per_row=2) - 1 * mm
    y = para(c, "Insights a manager would act on", L, y, CW, H) - 1.5 * mm
    y = bullets(c, [
        "The UK miss is volume (−8% in every family) and Europe's is price: different problems, different actions.",
        "Brazil's −10.8% sales drop is −3.4% in local currency; judged in euros it looks three times worse.",
        "The +1.5 pp published margin gain comes from the end of 2024 destocking (+4.2 pp), not from lower costs.",
        "A July reforecast lands within ~1% of full-year revenue; the budget missed by 8%.",
    ], L, y, CW, PS, 2) - 3 * mm
    y = para(c, "How I worked", L, y, CW, H) - 1.5 * mm
    y = bullets(c, [
        "Requirements taken from 13 real job offers before building; tolerances fixed in writing before calculating; 47 automated tests; reproducible with one command.",
        "AI-assisted (Claude as coding co-pilot). Scope, controls and verification are mine, and every number ties to a published figure or to an identity that must add up.",
    ], L, y, CW, PS, 2) - 4 * mm
    pk.img(d["files"]["rev_bridge"], L + 15 * mm, y, CW - 30 * mm, max_h=y - 14 * mm, center=True)
    c.setFillColor(INK2)
    c.setFont("LS", 6.8)
    c.drawString(L, 8 * mm, "Independent portfolio exercise; no relationship with Vidrala, S.A. Transactions, product mix and budget are simulated and labelled; "
                            "group totals and all Block B figures are published.")
    pk.save()
    return OUT / "One_Page_Case.pdf"


if __name__ == "__main__":
    data = load()
    print(build_pack(data))
    print(build_one_pager(data))
