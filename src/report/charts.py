"""Static charts for the PDF pack. All values are read from the project outputs (no hand-typed numbers)."""
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import pandas as pd
from openpyxl import load_workbook

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "output"
CH = OUT / "charts"

for f in ("LiberationSans-Regular.ttf", "LiberationSans-Bold.ttf"):
    p = pathlib.Path("/usr/share/fonts/truetype/liberation") / f
    if p.exists():
        font_manager.fontManager.addfont(str(p))
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 10, "axes.edgecolor": "#c2c2c2",
                     "axes.labelcolor": "#666666", "xtick.color": "#666666", "ytick.color": "#666666",
                     "axes.spines.top": False, "axes.spines.right": False, "axes.titleweight": "bold",
                     "axes.titlesize": 11, "axes.titlecolor": "#191919"})
TEXT, TEXT2, GRID = "#191919", "#666666", "#e7e7e7"
UP, DOWN, TOTAL = "#257de0", "#ec4647", "#595959"  # diverging pair (blue/red) + neutral totals
S1, S2, S3 = "#257de0", "#f47230", "#00b894"       # categorical slots 1-3


def excel_values():
    wb = load_workbook(OUT / "Group_Budget_Forecast_Model.xlsx", data_only=True)
    bva, pvm = wb["BvA_2025"], wb["PVM_2025"]
    blocks, cur = {}, None
    for r in bva.iter_rows(min_row=1, max_row=bva.max_row, max_col=13, values_only=True):
        if r[0] and str(r[0]).startswith(("Group Europe", "Group UK", "Group Brazil", "Group (sum")):
            cur = {"Group Europe (EUR)": "EU01", "Group UK & Ireland (GBP)": "UK01", "Group Brazil (BRL)": "BR01"}.get(r[0], "GROUP")
            blocks[cur] = {}
        elif cur and r[0] in ("Revenue", "EBITDA", "EBITDA margin", "Other operating income", "Personnel", "Raw materials & energy",
                              "Other operating expenses", "Change in finished-goods inventories", "EBIT"):
            blocks[cur][r[0]] = {"actual": r[1], "budget": r[2], "var": r[3], "var_pct": r[4], "act_bud_rate": r[7],
                                 "fx": r[8], "oper": r[9], "py": r[10]}
    top = [r for r in bva.iter_rows(min_row=1, max_row=bva.max_row, max_col=5, values_only=True) if r[0] in (1, 2, 3)]
    pv, ent = {}, None
    for r in pvm.iter_rows(min_row=1, max_row=pvm.max_row, max_col=17, values_only=True):
        if r[0] and str(r[0]).startswith("Group "):
            ent = {"Group Europe (EUR)": "EU01", "Group UK & Ireland (GBP)": "UK01", "Group Brazil (BRL)": "BR01"}[r[0]]
        if r[0] == "Total in kEUR at budget rate":
            pv[ent] = {"price": r[12], "volume": r[13], "mix": r[14], "total": r[15]}
    rf = {}
    ws = wb["Reforecast_6+6"]
    blk = None
    for r in ws.iter_rows(min_row=1, max_row=ws.max_row, values_only=True):
        if r[0] and " — " in str(r[0]):
            blk = str(r[0])
        if r[0] and "error vs final actual" in str(r[0]):
            rf[blk] = r[16]
    chk = wb["Checks"]
    all_ok = [c.value for c in chk["D"] if isinstance(c.value, bool)]
    return blocks, top, pv, rf, all(all_ok), len(all_ok)


def waterfall(ax, steps, unit="EURm", fmt="{:,.1f}", ylim=None, total_idx=None):
    """steps: list of (label, value). Items in total_idx are absolute totals; others are deltas."""
    total_idx = set(total_idx or {0, len(steps) - 1})
    run, xs = 0.0, range(len(steps))
    for i, (lab, v) in enumerate(steps):
        if i in total_idx:
            bottom, height, color = 0, v, TOTAL
            run = v
            label_y = v
        else:
            bottom, height = (run, v) if v >= 0 else (run + v, -v)
            color = UP if v >= 0 else DOWN
            label_y = run + v if v >= 0 else run
            run += v
        ax.bar(i, height, bottom=bottom, color=color, width=0.62, edgecolor="white", linewidth=1.5)
        txt = fmt.format(v) if i in total_idx else (("+" if v >= 0 else "") + fmt.format(v))
        ax.text(i, (bottom + height) if (i in total_idx or v >= 0) else bottom, txt, ha="center",
                va="bottom" if (i in total_idx or v >= 0) else "top", fontsize=9, color=TEXT,
                fontweight="bold" if i in total_idx else "normal")
        if i < len(steps) - 1:
            ax.plot([i + 0.31, i + 0.69], [run, run], color="#c2c2c2", linewidth=0.8)
    ax.set_xticks(list(xs))
    ax.set_xticklabels([s[0] for s in steps], fontsize=9)
    ax.yaxis.grid(True, color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    ax.set_ylabel(unit)
    if ylim:
        ax.set_ylim(*ylim)


def save(fig, name):
    CH.mkdir(parents=True, exist_ok=True)
    fig.savefig(CH / name, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return CH / name


def build():
    blocks, top, pv, rf, ok, nchk = excel_values()
    G = blocks["GROUP"]
    files = {}

    # 1. Revenue: budget -> actual (FX, price, volume, mix)
    price = sum(pv[e]["price"] for e in pv) / 1000
    vol = sum(pv[e]["volume"] for e in pv) / 1000
    mix = sum(pv[e]["mix"] for e in pv) / 1000
    fx = G["Revenue"]["fx"] / 1000
    steps = [("Budget\n2025", G["Revenue"]["budget"] / 1000), ("Volume", vol), ("Price", price), ("Mix", mix),
             ("FX", fx), ("Actual\n2025", G["Revenue"]["actual"] / 1000)]
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    waterfall(ax, steps, ylim=(1300, 1650))
    ax.set_title("Group revenue: budget to actual 2025 (EURm; axis starts at 1,300)", loc="left")
    files["rev_bridge"] = save(fig, "rev_bridge.png")

    # 2. EBITDA: budget -> actual by entity
    e_steps = [("Budget\n2025", G["EBITDA"]["budget"] / 1000)]
    for e, lab in (("EU01", "Europe"), ("UK01", "UK &\nIreland"), ("BR01", "Brazil")):
        e_steps.append((lab, blocks[e]["EBITDA"]["var"] / 1000))
    e_steps.append(("Actual\n2025", G["EBITDA"]["actual"] / 1000))
    fig, ax = plt.subplots(figsize=(5.4, 3.4))
    waterfall(ax, e_steps, ylim=(380, 500))
    ax.set_title("Group EBITDA: budget to actual by entity\n(EURm; axis starts at 380)", loc="left")
    files["ebitda_bridge"] = save(fig, "ebitda_bridge.png")

    # 3. Reported vs constant-currency sales change (published)
    fxt = pd.read_csv(OUT / "block_b_fx_constant_currency.csv")
    fxt["label"] = fxt.segment.replace({"Group (continuing, excl. Italy)": "Group", "UK & Ireland": "UK & Ireland", "Vidrala Europe": "Europe"})
    fig, ax = plt.subplots(figsize=(5.4, 3.2))
    y = range(len(fxt))
    ax.barh([i + 0.2 for i in y], fxt.reported_change_pct, height=0.36, color=S1, label="Reported (EUR)")
    ax.barh([i - 0.2 for i in y], fxt.constant_currency_change_pct, height=0.36, color=S2, label="Constant currency")
    for i, (a, b) in enumerate(zip(fxt.reported_change_pct, fxt.constant_currency_change_pct)):
        ax.text(a - 0.2, i + 0.2, f"{a:.1f}%", va="center", ha="right", fontsize=8.5, color=TEXT)
        ax.text(b - 0.2, i - 0.2, f"{b:.1f}%", va="center", ha="right", fontsize=8.5, color=TEXT)
    ax.set_yticks(list(y))
    ax.set_yticklabels(fxt.label)
    ax.invert_yaxis()
    ax.axvline(0, color="#c2c2c2", linewidth=0.8)
    ax.set_xlim(-13.5, 0.5)
    ax.xaxis.grid(True, color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    ax.set_xlabel("Sales change FY2025 vs FY2024 (%)")
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.45, 1.16), ncol=2, fontsize=8.5)
    ax.set_title("Sales change: reported vs constant currency", loc="left", pad=24)
    files["fx_cc"] = save(fig, "fx_cc.png")

    # 4. Margin bridge 2024 -> 2025 (published, group)
    mb = pd.read_csv(OUT / "block_b_margin_bridge.csv")
    g = mb[mb.scope == "Group"].set_index("line")
    names = {"Variación de existencias PT y en curso": "Inventory\nchange", "Otros ingresos": "Other\nincome",
             "Consumos": "Materials\n& energy", "Gastos de personal": "Personnel", "Otros gastos": "Other\nopex"}
    m_steps = [("Margin\n2024", g.loc["EBITDA margin", "pct_of_sales_2024"])]
    for k, lab in names.items():
        m_steps.append((lab, g.loc[k, "margin_impact_pp"]))
    m_steps.append(("Margin\n2025", g.loc["EBITDA margin", "pct_of_sales_2025"]))
    fig, ax = plt.subplots(figsize=(5.8, 3.4))
    waterfall(ax, m_steps, unit="% of sales / pp", fmt="{:.1f}", ylim=(24, 35))
    ax.set_title("Group EBITDA margin bridge 2024 to 2025\n(% of sales; axis starts at 24%)", loc="left")
    files["margin_bridge"] = save(fig, "margin_bridge.png")

    # 5. EBITDA -> FCF 2025 (published)
    fcf = pd.read_csv(OUT / "block_b_ebitda_to_fcf_2025.csv").set_index("step")
    labels = [("EBITDA\n(APM)", "EBITDA (APM, excl. restructuring)"), ("Restruct.", "Restructuring costs (UK)"),
              ("Other\nnon-cash", "Other non-cash items and reconciling differences"), ("Working\ncapital", "Change in working capital"),
              ("Tax\npaid", "Income tax paid"), ("Capex", "Capex (PP&E + intangibles)"), ("Interest", "Net interest paid"),
              ("FCF", "Free cash flow after interest (cash-flow-statement build)")]
    f_steps = [(a, fcf.loc[b, "eurm"]) for a, b in labels]
    fig, ax = plt.subplots(figsize=(7.2, 3.4))
    waterfall(ax, f_steps, ylim=(0, 480))
    ax.set_title("From EBITDA to free cash flow, FY2025 (EURm)", loc="left")
    files["fcf"] = save(fig, "fcf.png")

    # 6. Forecast H1 2026: scenario range, base, naive, actual
    bt = pd.read_csv(OUT / "forecast_backtest_h1_2026.csv")
    fig, ax = plt.subplots(figsize=(6.2, 2.6))
    for i, seg in enumerate(["Vidrala Europe", "UK & Ireland"]):
        s = bt[bt.segment == seg].set_index("scenario")
        lo, hi = s.loc["pessimistic", "forecast_eurm"], s.loc["optimistic", "forecast_eurm"]
        ax.plot([lo, hi], [i, i], color="#b6d5f8", linewidth=10, solid_capstyle="round", zorder=1)
        ax.scatter(s.loc["base", "forecast_eurm"], i, s=70, color=S1, zorder=3, label="Base forecast" if i == 0 else None)
        ax.scatter(s.loc["seasonal naive (benchmark)", "forecast_eurm"], i, s=60, marker="D", color=TEXT2, zorder=3,
                   label="Naive (H1 2025)" if i == 0 else None)
        ax.scatter(s.loc["base", "actual_eurm"], i, s=110, marker="|", color=TEXT, linewidths=2.5, zorder=4,
                   label="Actual H1 2026" if i == 0 else None)
        ax.text(max(hi, s.loc["seasonal naive (benchmark)", "forecast_eurm"]) + 8, i, f"base error {s.loc['base', 'error_pct']:+.1f}%  ·  naive {s.loc['seasonal naive (benchmark)', 'error_pct']:+.1f}%",
                va="center", fontsize=8.5, color=TEXT)
    ax.set_yticks([0, 1])
    ax.set_yticklabels(["Europe", "UK & Ireland"])
    ax.set_ylim(-0.6, 1.6)
    ax.set_xlim(215, 520)
    ax.xaxis.grid(True, color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    ax.set_xlabel("H1 2026 sales (EURm) · light band = pessimistic to optimistic scenario")
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.3), ncol=3, fontsize=8.5)
    ax.set_title("H1 2026 forecast vs actual (EURm)", loc="left")
    files["forecast"] = save(fig, "forecast.png")
    return files, blocks, top, pv, rf, ok, nchk


if __name__ == "__main__":
    print(build()[0])
