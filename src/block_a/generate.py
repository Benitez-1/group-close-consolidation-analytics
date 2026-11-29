"""Generate the SIMULATED double-entry journal for the three entities (Jan-2024 to Dec-2025).

Conventions
- Amounts are integer cents in the entity's local currency (LC). Debit > 0, credit < 0.
- Every document is one journal entry whose lines sum to exactly 0.
- Annual P&L totals per entity are calibrated to the published segment figures (targets.py).
- Year-end trade receivables and trade payables are calibrated to the published group balances by scaling
  payment terms (one factor per year); everything else on the balance sheet is an outcome, not a target.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config as C
from . import targets as T


def cents(x) -> int:
    return int(round(float(x) * 100))


class Journal:
    def __init__(self):
        self.rows = []
        self.seq = {}

    def post(self, entity, date, doc_type, lines, doc_id=None, **meta):
        """lines: list of (account, amount_cents, extra_dict_or_None). The last line absorbs rounding."""
        total = sum(a for _, a, _ in lines)
        if total != 0:
            acc, amt, ex = lines[-1]
            lines = lines[:-1] + [(acc, amt - total, ex)]
        n = self.seq.get(entity, 0) + 1
        self.seq[entity] = n
        entry_id = f"{entity}-{n:07d}"
        for i, (acc, amt, ex) in enumerate(lines, 1):
            if amt == 0:
                continue
            r = {"entry_id": entry_id, "line_no": i, "entity": entity, "posting_date": pd.Timestamp(date),
                 "account": acc, "amount_lc_cents": int(amt), "doc_type": doc_type,
                 "doc_id": doc_id or entry_id}
            r.update(meta)
            if ex:
                r.update(ex)
            self.rows.append(r)
        return entry_id

    def frame(self) -> pd.DataFrame:
        df = pd.DataFrame(self.rows)
        for c in ("partner_entity", "customer_id", "supplier_id", "product_family", "delivery_date", "qty_tonnes"):
            if c not in df:
                df[c] = None
        df["currency"] = df.entity.map({e: m["currency"] for e, m in C.ENTITIES.items()})
        return df


# ----------------------------------------------------------------------------------------------------------
def build(seed: int = C.SEED, verbose: bool = True):
    rng = np.random.default_rng(seed)
    targets = T.monthly_targets()
    fxm, fxd = T.fx_tables()
    rm_change = T.raw_material_change()
    months = [f"{y}-{m:02d}" for y in C.YEARS for m in range(1, 13)]

    _t = targets.groupby(["entity", "month", "line"]).eur.sum().to_dict()

    def tgt(e, m, line):
        return float(_t.get((e, m, line), 0.0))

    def ccy(e):
        return C.ENTITIES[e]["currency"]

    _fx = fxm.set_index(["month", "currency"])

    def avg(e, m):
        return float(_fx.loc[(m, ccy(e)), "avg_rate"])

    def close(e, m):
        return float(_fx.loc[(m, ccy(e)), "close_rate"])

    def lc(e, m, eur):  # EUR target -> LC at monthly average rate
        return eur * avg(e, m)

    def month_end(m):
        return pd.Period(m).end_time.normalize()

    def bdays(m, n):
        days = pd.bdate_range(pd.Period(m).start_time, pd.Period(m).end_time)
        return sorted(rng.choice(days, size=n, replace=n > len(days)))

    # ------------------------------------------------------------------ master data
    customers, suppliers = [], []
    for e in C.ENTITIES:
        w = rng.dirichlet(np.full(C.N_CUSTOMERS[e], 0.6))
        fams = list(C.FAMILIES[e])
        for i in range(C.N_CUSTOMERS[e]):
            k = 1 if rng.random() < 0.6 else 2
            buys = list(rng.choice(fams, size=k, replace=False, p=[C.FAMILIES[e][f][0] for f in fams]))
            customers.append({"customer_id": f"{e}-C{i + 1:03d}", "entity": e, "weight": w[i],
                              "term_days": int(rng.choice(C.TERM_DAYS, p=C.TERM_PROBS[e])), "families": buys})
        ws = rng.dirichlet(np.full(C.N_SUPPLIERS[e], 0.8))
        for i in range(C.N_SUPPLIERS[e]):
            suppliers.append({"supplier_id": f"{e}-S{i + 1:03d}", "entity": e, "weight": ws[i]})
    cust = pd.DataFrame(customers)
    supp = pd.DataFrame(suppliers)

    def family_shares(e, y):
        base = {f: v[0] for f, v in C.FAMILIES[e].items()}
        if y == 2025:
            base = {f: max(0.01, s + C.MIX_SHIFT_2025[e][f]) for f, s in base.items()}
        tot = sum(base.values())
        return {f: s / tot for f, s in base.items()}

    def price(e, fam, y):
        p = C.FAMILIES[e][fam][1]
        return p * (1 + C.PRICE_CHANGE_2025[e][fam]) if y == 2025 else p

    # ------------------------------------------------------------------ sales invoices (document level)
    inv = []
    for e in C.ENTITIES:
        ce = cust[cust.entity == e]
        for m in months:
            y = int(m[:4])
            rev_lc = lc(e, m, tgt(e, m, "REV"))
            for fam, share in family_shares(e, y).items():
                buyers = ce[ce.families.apply(lambda f: fam in f)]
                if buyers.empty:
                    continue
                bw = buyers.weight.values / buyers.weight.sum()
                fam_amt = rev_lc * share
                for (_, c), cw in zip(buyers.iterrows(), bw):
                    parts = rng.dirichlet(np.ones(C.INVOICES_PER_CUSTOMER_MONTH))
                    for d, pw in zip(bdays(m, C.INVOICES_PER_CUSTOMER_MONTH), parts):
                        amt = fam_amt * cw * pw
                        pr = price(e, fam, y) * rng.uniform(0.98, 1.02)
                        inv.append({"entity": e, "month": m, "customer_id": c.customer_id, "product_family": fam,
                                    "invoice_date": pd.Timestamp(d), "amount_lc": amt, "price_lc_t": pr,
                                    "qty_tonnes": amt / pr, "term_days": c.term_days,
                                    "noise": rng.uniform(*C.COLLECTION_NOISE)})
    inv = pd.DataFrame(inv)
    # exact monthly totals in cents: largest invoice of each entity-month absorbs the rounding
    inv["cents"] = inv.amount_lc.map(cents)
    for (e, m), g in inv.groupby(["entity", "month"]):
        diff = cents(lc(e, m, tgt(e, m, "REV"))) - g.cents.sum()
        inv.loc[g.amount_lc.idxmax(), "cents"] += diff
    inv["invoice_id"] = [f"{e}-INV{i:06d}" for i, e in enumerate(inv.entity, 1)]

    # ------------------------------------------------------------------ AR calibration (payment-term factor)
    def ye_open_ar_eur(k, y):
        sub = inv[inv.invoice_date.dt.year == y]
        coll = sub.invoice_date + pd.to_timedelta(np.round(sub.term_days * k * sub.noise), unit="D")
        ye = pd.Timestamp(f"{y}-12-31")
        open_ = sub[(sub.invoice_date <= ye) & (coll > ye)]
        return sum(open_[open_.entity == e].cents.sum() / 100 / close(e, f"{y}-12") for e in C.ENTITIES)

    def solve(f, target, lo=0.2, hi=4.0):
        for _ in range(60):
            mid = (lo + hi) / 2
            if f(mid) < target:
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2

    k_ar = {y: solve(lambda k: ye_open_ar_eur(k, y),
                     T.pub("Clientes por ventas y prestación de servicios (bruto)", f"31/12/{y}")) for y in C.YEARS}
    inv["collection_date"] = inv.invoice_date + pd.to_timedelta(
        np.round(inv.term_days * inv.invoice_date.dt.year.map(k_ar) * inv.noise), unit="D")

    # ------------------------------------------------------------------ opening balances (1-Jan-2024)
    J = Journal()
    rev24 = {e: T.pub("Ventas y prestación de servicios", "FY2024", m["segment"]) for e, m in C.ENTITIES.items()}
    cons24 = {e: -T.pub("Consumos", "FY2024", m["segment"]) for e, m in C.ENTITIES.items()}
    rev_share = {e: v / sum(rev24.values()) for e, v in rev24.items()}
    cons_share = {e: v / sum(cons24.values()) for e, v in cons24.items()}
    seg_assets_ex_gw = {}
    gw_eur24 = {"EU01": 197_621_000.0, "UK01": 2_305_000.0, "BR01": 58_749_000.0}  # D25 p238 (published)
    for e, meta in C.ENTITIES.items():
        seg_assets_ex_gw[e] = T.pub("Activos del segmento", "31/12/2024", meta["segment"]) - gw_eur24[e]
    fa_share = {e: v / sum(seg_assets_ex_gw.values()) for e, v in seg_assets_ex_gw.items()}
    fa_end24 = sum(T.pub(x, "31/12/2024") for x in ("Inmovilizado material", "Activos por derechos de uso", "Otros activos intangibles"))
    inv_end24 = T.pub("Existencias", "31/12/2024")
    o = "2023-12"

    opening_ar_docs, opening_ap_docs, sub_equity_eur = [], [], {}
    for e in ["UK01", "BR01", "EU01"]:  # parent last: its investment = subsidiaries' opening equity
        c0 = close(e, o)
        c24 = close(e, "2024-12")
        capex24 = sum(lc(e, m, T.pub("Inversiones del ejercicio (capex)", "FY2024", C.ENTITIES[e]["segment"]) / 12) for m in months[:12])
        da24 = sum(-lc(e, m, tgt(e, m, "DA")) for m in months[:12])
        imp24 = -lc(e, "2024-12", tgt(e, "2024-12", "IMP"))
        fa_open = fa_end24 * fa_share[e] * c24 - capex24 + da24 + imp24
        var24 = sum(lc(e, m, tgt(e, m, "VAR_FG")) for m in months[:12])
        rm24 = sum(lc(e, m, rm_change[(e, 2024)] / 12) for m in months[:12])
        inv_open = inv_end24 * cons_share[e] * c24 - var24 - rm24
        ar_open = T.pub("Clientes por ventas y prestación de servicios (bruto)", "31/12/2023") * rev_share[e] * c0
        ap_open = T.pub("Acreedores comerciales", "31/12/2023") * cons_share[e] * c0
        cash_open = T.pub("Efectivo y equivalentes", "31/12/2023") * rev_share[e] * c0
        prov_open = T.pub("Provisiones no corrientes", "31/12/2023") * C.NONCURRENT_PROVISION_SPLIT[e] * c0
        tax_open = -sum(lc(e, m, tgt(e, m, "TAX")) for m in months[:12]) * 0.5
        gw_lc = gw_eur24[e] * c24  # goodwill is denominated in LC: constant LC amount (D25 p238)
        sub_debt = 0.0
        if e != "EU01" and C.SUB_DEBT_TO_SEGMENT_NET_ASSETS:
            seg = C.ENTITIES[e]["segment"]
            na_pub_lc = (T.pub("Activos del segmento", "31/12/2024", seg) - T.pub("Pasivos del segmento", "31/12/2024", seg)) * c24
            pl_lines = ("REV", "OTHINC", "VAR_FG", "CONS", "PERS", "DA", "IMP", "OTHEXP", "FININC", "FINEXP", "TAX")
            ni24 = sum(lc(e, m, tgt(e, m, l)) for m in months[:12] for l in pl_lines) \
                - sum(lc(e, m, tgt(e, m, "REV") * C.IC_FEE_RATE) for m in months[:12])
            na_open_wo_debt = (gw_lc + fa_open + inv_open + ar_open * (1 - C.BAD_DEBT_ALLOWANCE_RATE) + cash_open
                               - ap_open - prov_open - tax_open)
            sub_debt = max(0.0, na_open_wo_debt + ni24 - na_pub_lc)
        lines = [("2040", cents(gw_lc), None), ("2130", cents(fa_open), None),
                 ("3500", cents(inv_open * C.FG_SHARE_OF_INVENTORY), None),
                 ("3100", cents(inv_open * (1 - C.FG_SHARE_OF_INVENTORY)), None),
                 ("4300", cents(ar_open), None), ("4900", -cents(ar_open * C.BAD_DEBT_ALLOWANCE_RATE), None),
                 ("5720", cents(cash_open), None), ("4000", -cents(ap_open), None),
                 ("1400", -cents(prov_open), None), ("4752", -cents(tax_open), None),
                 ("1700", -cents(sub_debt), None)]
        if e == "EU01":
            debt = T.pub("Pasivos financieros no corrientes", "31/12/2023") + T.pub("Pasivos financieros corrientes", "31/12/2023")
            lines += [("1700", -cents(debt), None)]
            for s in C.SUBSIDIARIES:
                lines.append(("2403", cents(sub_equity_eur[s]), {"partner_entity": s}))
            lines.append(("1000", -cents(T.pub("Capital social", "31/12/2023")), None))
            net = sum(a for _, a, _ in lines)
            lines.append(("1130", -net, None))
        else:
            net = sum(a for _, a, _ in lines)
            cap = int(round(net * C.SUB_SHARE_CAPITAL_SHARE))
            lines += [("1000", -cap, None), ("1130", -(net - cap), None)]
            sub_equity_eur[e] = net / 100 / c0
        J.post(e, C.OPENING_DATE, "OPEN", lines, doc_id=f"{e}-OPENING")
        # opening receivables / payables as open items so that the sub-ledgers reconcile from day one
        ce = cust[cust.entity == e]
        for _, c in ce.iterrows():
            opening_ar_docs.append({"entity": e, "customer_id": c.customer_id, "cents": cents(ar_open * c.weight / ce.weight.sum()),
                                    "collection_date": pd.Timestamp("2024-01-10") + pd.Timedelta(days=int(rng.integers(0, 75)))})
        se = supp[supp.entity == e]
        for _, s in se.iterrows():
            opening_ap_docs.append({"entity": e, "supplier_id": s.supplier_id, "cents": cents(ap_open * s.weight / se.weight.sum()),
                                    "pay_date": pd.Timestamp("2024-01-10") + pd.Timedelta(days=int(rng.integers(0, 50)))})

    # ------------------------------------------------------------------ sales, collections, bad-debt allowance
    for r in inv.itertuples():
        ex = {"customer_id": r.customer_id, "product_family": r.product_family, "delivery_date": r.invoice_date,
              "qty_tonnes": round(r.qty_tonnes, 3)}
        J.post(r.entity, r.invoice_date, "SALES_INVOICE", [("4300", r.cents, ex), ("7000", -r.cents, ex)], doc_id=r.invoice_id)
        if r.collection_date <= pd.Timestamp("2025-12-31"):
            J.post(r.entity, r.collection_date, "CUSTOMER_RECEIPT", [("5720", r.cents, None), ("4300", -r.cents, {"customer_id": r.customer_id})],
                   doc_id=f"{r.invoice_id}-RCPT")
    for d in opening_ar_docs:
        J.post(d["entity"], d["collection_date"], "CUSTOMER_RECEIPT", [("5720", d["cents"], None), ("4300", -d["cents"], {"customer_id": d["customer_id"]})])

    bad_debt_lc = {}
    for e in C.ENTITIES:
        ar_e = inv[inv.entity == e]
        op = [d for d in opening_ar_docs if d["entity"] == e]
        prev = cents(sum(d["cents"] for d in op) / 100 * C.BAD_DEBT_ALLOWANCE_RATE)
        for m in months:
            me = month_end(m)
            gross = ar_e[(ar_e.invoice_date <= me) & (ar_e.collection_date > me)].cents.sum() + \
                sum(d["cents"] for d in op if d["collection_date"] > me)
            new = cents(gross / 100 * C.BAD_DEBT_ALLOWANCE_RATE)
            delta = new - prev
            bad_debt_lc[(e, m)] = delta
            J.post(e, me, "BAD_DEBT_ALLOWANCE", [("6940", delta, None), ("4900", -delta, None)])
            prev = new

    # ------------------------------------------------------------------ purchases & other external expenses (AP)
    ap = []
    for e in C.ENTITIES:
        se = supp[supp.entity == e]
        for m in months:
            y = int(m[:4])
            purch = -lc(e, m, tgt(e, m, "CONS")) + lc(e, m, rm_change[(e, y)] / 12)
            ext_other = -lc(e, m, tgt(e, m, "OTHEXP")) - bad_debt_lc[(e, m)] / 100
            pieces = [("6010", purch, False)]
            for acc, sh in C.OTHER_EXP_SPLIT.items():
                amt = ext_other * sh
                if acc in ("6220", "6290"):
                    pieces += [(acc, amt * (1 - C.ACCRUED_SHARE), False), (acc, amt * C.ACCRUED_SHARE, True)]
                else:
                    pieces.append((acc, amt, False))
            for acc, amt, accrued in pieces:
                for _, s in se.iterrows():
                    n_inv = 1 if accrued else 2
                    split = rng.dirichlet(np.ones(n_inv) * 3)
                    for d, sw in zip(bdays(m, n_inv), split):
                        a = amt * s.weight * sw
                        if accrued:  # service received in m, invoice dated 5th of next month
                            d = (pd.Period(m) + 1).start_time + pd.Timedelta(days=4)
                        ap.append({"entity": e, "month": m, "account": acc, "supplier_id": s.supplier_id,
                                   "invoice_date": pd.Timestamp(d), "cents": cents(a), "accrued": accrued,
                                   "noise": rng.uniform(0.9, 1.1)})
    ap = pd.DataFrame(ap)
    ap["invoice_id"] = [f"{e}-PINV{i:06d}" for i, e in enumerate(ap.entity, 1)]

    def ye_open_ap_eur(k, y):
        ye = pd.Timestamp(f"{y}-12-31")
        sub = ap[(ap.invoice_date.dt.year == y)]
        pay = sub.invoice_date + pd.to_timedelta(np.round(C.SUPPLIER_TERM_DAYS * k * sub.noise), unit="D")
        open_ = sub[(sub.invoice_date <= ye) & (pay > ye)]
        accrual = ap[(ap.month == f"{y}-12") & ap.accrued]  # December services accrued in 4009 at year end
        return sum((open_[open_.entity == e].cents.sum() + accrual[accrual.entity == e].cents.sum()) / 100 / close(e, f"{y}-12")
                   for e in C.ENTITIES)

    k_ap = {y: solve(lambda k: ye_open_ap_eur(k, y), T.pub("Acreedores comerciales", f"31/12/{y}")) for y in C.YEARS}
    ap["pay_date"] = ap.invoice_date + pd.to_timedelta(
        np.round(C.SUPPLIER_TERM_DAYS * ap.invoice_date.dt.year.map(k_ap) * ap.noise), unit="D")

    for r in ap.itertuples():
        ex = {"supplier_id": r.supplier_id}
        if r.accrued:
            me = month_end(r.month)
            J.post(r.entity, me, "ACCRUAL", [(r.account, r.cents, ex), ("4009", -r.cents, ex)], doc_id=f"{r.invoice_id}-ACR")
            if r.invoice_date <= pd.Timestamp("2025-12-31"):
                J.post(r.entity, me + pd.Timedelta(days=1), "ACCRUAL_REVERSAL", [("4009", r.cents, ex), (r.account, -r.cents, ex)],
                       doc_id=f"{r.invoice_id}-REV")
        if r.invoice_date <= pd.Timestamp("2025-12-31"):
            J.post(r.entity, r.invoice_date, "SUPPLIER_INVOICE", [(r.account, r.cents, ex), ("4000", -r.cents, ex)], doc_id=r.invoice_id)
            if r.pay_date <= pd.Timestamp("2025-12-31"):
                J.post(r.entity, r.pay_date, "SUPPLIER_PAYMENT", [("4000", r.cents, ex), ("5720", -r.cents, None)], doc_id=f"{r.invoice_id}-PAY")
    for d in opening_ap_docs:
        J.post(d["entity"], d["pay_date"], "SUPPLIER_PAYMENT", [("4000", d["cents"], {"supplier_id": d["supplier_id"]}), ("5720", -d["cents"], None)])

    # ------------------------------------------------------------------ monthly recurring entries
    payroll_acc = {e: 0 for e in C.ENTITIES}
    for m in months:
        y, mm = int(m[:4]), int(m[5:])
        me = month_end(m)
        for e in C.ENTITIES:
            L = lambda line: lc(e, m, tgt(e, m, line))
            # other operating income, finance income and expense (cash)
            J.post(e, me - pd.Timedelta(days=14), "OTHER_INCOME", [("5720", cents(L("OTHINC")), None), ("7590", -cents(L("OTHINC")), None)])
            J.post(e, me, "FINANCE_INCOME", [("5720", cents(L("FININC")), None), ("7690", -cents(L("FININC")), None)])
            J.post(e, me, "INTEREST", [("6620", cents(-L("FINEXP")), None), ("5720", -cents(-L("FINEXP")), None)])
            # depreciation, impairment, capex
            J.post(e, me, "DEPRECIATION", [("6810", cents(-L("DA")), None), ("2813", -cents(-L("DA")), None)])
            if mm == 12:
                J.post(e, me, "IMPAIRMENT", [("6910", cents(-L("IMP")), None), ("2813", -cents(-L("IMP")), None)])
            capex = lc(e, m, T.pub("Inversiones del ejercicio (capex)", f"FY{y}", C.ENTITIES[e]["segment"]) / 12)
            J.post(e, me, "CAPEX", [("2130", cents(capex), None), ("5230", -cents(capex), None)], doc_id=f"{e}-CAPEX-{m}")
            nxt = (pd.Period(m) + 1).start_time + pd.Timedelta(days=19)
            if nxt <= pd.Timestamp("2025-12-31"):
                J.post(e, nxt, "CAPEX_PAYMENT", [("5230", cents(capex), None), ("5720", -cents(capex), None)], doc_id=f"{e}-CAPEX-{m}-PAY")
            # inventories: finished goods (P&L 712) and raw materials (P&L 611)
            J.post(e, me, "INVENTORY_FG", [("3500", cents(L("VAR_FG")), None), ("7120", -cents(L("VAR_FG")), None)])
            drm = lc(e, m, rm_change[(e, y)] / 12)
            J.post(e, me, "INVENTORY_RM", [("3100", cents(drm), None), ("6110", -cents(drm), None)])
            # income tax: monthly accrual, previous year's liability paid in July
            J.post(e, me, "TAX_ACCRUAL", [("6300", cents(-L("TAX")), None), ("4752", -cents(-L("TAX")), None)])
            # payroll
            pers = -L("PERS")
            wages, ss = pers * C.WAGES_SHARE, pers * (1 - C.WAGES_SHARE)
            J.post(e, me - pd.Timedelta(days=3), "PAYROLL", [("6400", cents(wages), None), ("6420", cents(ss), None),
                                                             ("4650", -cents(wages), None), ("4760", -cents(ss), None)])
            if e == "EU01" and C.SPANISH_EXTRA_PAYS:
                paid = wages * 12 / 14
                payroll_acc[e] += wages - paid
                lines = [("4650", cents(paid), None), ("5720", -cents(paid), None)]
                if mm in (6, 12):
                    lines = [("4650", cents(paid + payroll_acc[e]), None), ("5720", -cents(paid + payroll_acc[e]), None)]
                    payroll_acc[e] = 0
            elif e == "BR01" and C.BRAZIL_13TH_SALARY:
                paid = wages * 12 / 13
                payroll_acc[e] += wages - paid
                lines = [("4650", cents(paid), None), ("5720", -cents(paid), None)]
                if mm == 12:
                    lines = [("4650", cents(paid + payroll_acc[e]), None), ("5720", -cents(paid + payroll_acc[e]), None)]
                    payroll_acc[e] = 0
            else:
                lines = [("4650", cents(wages), None), ("5720", -cents(wages), None)]
            J.post(e, me - pd.Timedelta(days=2), "SALARY_PAYMENT", lines)
            nxt15 = (pd.Period(m) + 1).start_time + pd.Timedelta(days=14)
            if nxt15 <= pd.Timestamp("2025-12-31"):
                J.post(e, nxt15, "SOCIAL_SECURITY_PAYMENT", [("4760", cents(ss), None), ("5720", -cents(ss), None)])
        # UK restructuring provision (published amount; month is an assumption)
        if m == C.UK_RESTRUCTURING_MONTH:
            amt = -lc("UK01", m, tgt("UK01", m, "RESTR"))
            J.post("UK01", month_end(m), "RESTRUCTURING_PROVISION", [("6410", cents(amt), None), ("5290", -cents(amt), None)])
            J.post("UK01", pd.Timestamp("2025-12-19"), "RESTRUCTURING_PAYMENT",
                   [("5290", cents(amt * C.UK_RESTRUCTURING_PAID_2025), None), ("5720", -cents(amt * C.UK_RESTRUCTURING_PAID_2025), None)])

    # ------------------------------------------------------------------ intercompany management fees
    for m in months:
        me = month_end(m)
        for s in C.SUBSIDIARIES:
            fee_eur = round(tgt(s, m, "REV") * C.IC_FEE_RATE, 2)
            fid = f"IC-FEE-{s}-{m}"
            J.post("EU01", me, "IC_FEE_INVOICE", [("4330", cents(fee_eur), {"partner_entity": s}),
                                                  ("7050", -cents(fee_eur), {"partner_entity": s})], doc_id=fid)
            fee_lc = fee_eur * avg(s, m)  # subsidiaries book foreign-currency invoices at the monthly average rate
            J.post(s, me, "IC_FEE_INVOICE", [("6230", cents(fee_lc), {"partner_entity": "EU01"}),
                                             ("4030", -cents(fee_lc), {"partner_entity": "EU01"})], doc_id=fid)
            # month-end remeasurement of the EUR-denominated payable at the closing rate
            remeasured = fee_eur * close(s, m)
            diff = cents(remeasured) - cents(fee_lc)
            fx_acc = "6680" if diff > 0 else "7680"
            J.post(s, me, "FX_REMEASUREMENT", [(fx_acc, diff, None), ("4030", -diff, {"partner_entity": "EU01"})], doc_id=f"{fid}-FX")
            pay = (pd.Period(m) + 1).start_time + pd.Timedelta(days=24)
            if pay <= pd.Timestamp("2025-12-31"):
                J.post("EU01", pay, "IC_SETTLEMENT", [("5720", cents(fee_eur), None), ("4330", -cents(fee_eur), {"partner_entity": s})],
                       doc_id=f"{fid}-SETTLE")
                paid_lc = fee_eur * float(fxd.loc[pay, ccy(s)])
                d2 = cents(paid_lc) - cents(remeasured)
                J.post(s, pay, "IC_SETTLEMENT", [("4030", cents(remeasured), {"partner_entity": "EU01"}),
                                                 ("6680" if d2 > 0 else "7680", d2, None), ("5720", -cents(paid_lc), None)],
                       doc_id=f"{fid}-SETTLE")

    df = J.frame()
    # ------------------------------------------------------------------ income-tax payments (July, previous 31-Dec balance)
    for e in C.ENTITIES:
        opening_tax = -df[(df.entity == e) & (df.account == "4752") & (df.doc_type == "OPEN")].amount_lc_cents.sum()
        accrued_2024 = -df[(df.entity == e) & (df.account == "4752") & (df.doc_type == "TAX_ACCRUAL")
                           & (df.posting_date.dt.year == 2024)].amount_lc_cents.sum()
        for y, bal in ((2024, opening_tax), (2025, accrued_2024)):
            J.post(e, pd.Timestamp(f"{y}-07-20"), "TAX_PAYMENT", [("4752", int(bal), None), ("5720", -int(bal), None)])

    # ------------------------------------------------------------------ treasury: dividends, cash sweep, revolving credit
    for y, total in ((2024, T.pub("Dividendos pagados", "FY2024")), (2025, T.pub("Dividendos pagados", "FY2025"))):
        for d in (f"{y}-07-15", f"{y}-12-15"):
            J.post("EU01", pd.Timestamp(d), "DIVIDEND", [("1130", cents(-total / 2), None), ("5720", -cents(-total / 2), None)])
    df = J.frame()
    for e in C.ENTITIES:
        floor = C.CASH_FLOOR_EUR * (1 if e == "EU01" else 0)
        for m in months:
            me = month_end(m)
            cash = df[(df.entity == e) & (df.account == "5720") & (df.posting_date <= me)].amount_lc_cents.sum() / 100
            rev = -df[(df.entity == e) & (df.account == "5201") & (df.posting_date <= me)].amount_lc_cents.sum() / 100
            loan = -df[(df.entity == e) & (df.account == "1700") & (df.posting_date <= me)].amount_lc_cents.sum() / 100
            new_lines = []
            if cash < floor:
                draw = floor - cash
                new_lines = [("5720", cents(draw), None), ("5201", -cents(draw), None)]
            elif e == "EU01" and cash > C.CASH_SWEEP_MAX_EUR:
                excess = cash - C.CASH_SWEEP_MAX_EUR
                r1 = min(excess, rev)
                r2 = min(excess - r1, loan)
                if r1 > 0:
                    new_lines += [("5201", cents(r1), None)]
                if r2 > 0:
                    new_lines += [("1700", cents(r2), None)]
                if new_lines:
                    new_lines.append(("5720", -sum(a for _, a, _ in new_lines), None))
            elif rev > 0 and cash > floor:  # subsidiaries / EU01: repay revolver with spare cash
                r1 = min(rev, cash - floor)
                new_lines = [("5201", cents(r1), None), ("5720", -cents(r1), None)]
            if new_lines:
                J.post(e, me, "TREASURY", new_lines)
                add = pd.DataFrame(J.rows[-len([l for l in new_lines if l[1] != 0]):])
                df = pd.concat([df, add.assign(currency=C.ENTITIES[e]["currency"])], ignore_index=True)

    journal = J.frame().sort_values(["entity", "posting_date", "entry_id", "line_no"]).reset_index(drop=True)
    op_ar = pd.DataFrame(opening_ar_docs)
    op_ar = op_ar.assign(invoice_id=[f"{e}-OPENAR{i:04d}" for i, e in enumerate(op_ar.entity, 1)],
                         invoice_date=pd.Timestamp("2023-12-31"), product_family=None, qty_tonnes=None, price_lc_t=None,
                         month="2023-12")
    subledger = pd.concat([inv, op_ar], ignore_index=True)
    info = {"k_ar": k_ar, "k_ap": k_ap, "customers": cust.drop(columns=["families"]).assign(
        families=cust.families.map(",".join)), "suppliers": supp, "sales_invoices": subledger}
    if verbose:
        print(f"journal lines: {len(journal):,} | entries: {journal.entry_id.nunique():,} | "
              f"AR term factor {k_ar} | AP term factor {k_ap}")
    return journal, info
