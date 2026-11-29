"""Month-end close controls (detective controls). Each returns the exceptions it finds; an empty result = pass."""
import duckdb
import pandas as pd

from . import config as C

TRIVIAL_EUR = 1.00  # IC and sub-ledger reconciliations: differences above 1 EUR are exceptions (TOLERANCES.md s.2)


def q(con, sql):
    return con.execute(sql).df()


def c01_entries_balance(con):
    return q(con, "SELECT entry_id, entity, SUM(amount_lc_cents) AS imbalance_cents FROM fact_journal "
                  "GROUP BY ALL HAVING SUM(amount_lc_cents) <> 0")


def c02_trial_balance_zero(con):
    return q(con, "SELECT entity, month, SUM(balance_lc) AS tb_sum_lc FROM v_trial_balance_lc "
                  "GROUP BY ALL HAVING ABS(SUM(balance_lc)) > 0.005")


def c03_consolidated_balance_sheet_balances(con):
    return q(con, "SELECT month, SUM(balance_eur) AS assets_minus_liabilities_and_equity FROM v_consolidated_tb "
                  "GROUP BY ALL HAVING ABS(SUM(balance_eur)) > 0.01")


def c04_intercompany_reconciliation(con):
    """Receivable/income recorded by the parent vs payable/expense recorded by each subsidiary (EUR)."""
    return q(con, f"""
      WITH side AS (
        SELECT strftime(j.posting_date, '%Y-%m') AS month,
               CASE WHEN j.entity = 'EU01' THEN j.partner_entity ELSE j.entity END AS subsidiary,
               CASE WHEN j.account IN ('4330', '4030') THEN 'balance' ELSE 'pl' END AS kind,
               CASE WHEN j.entity = 'EU01' THEN 'parent' ELSE 'sub' END AS side,
               j.amount_lc_cents / 100.0 / CASE WHEN j.account IN ('4330', '4030') THEN fx.close_rate ELSE fx.avg_rate END AS eur
        FROM fact_journal j JOIN dim_entity e USING (entity)
        JOIN dim_fx_month fx ON fx.month = strftime(j.posting_date, '%Y-%m') AND fx.currency = e.currency
        WHERE j.account IN ('4330', '4030', '7050', '6230')
      ),
      monthly AS (
        SELECT m.month, s.subsidiary, s.kind,
               SUM(CASE WHEN s.side = 'parent' THEN s.eur ELSE 0 END) AS parent_eur,
               SUM(CASE WHEN s.side = 'sub' THEN s.eur ELSE 0 END) AS sub_eur
        FROM side s JOIN dim_month m USING (month) GROUP BY ALL
      )
      SELECT * FROM monthly WHERE kind = 'pl' AND ABS(parent_eur + sub_eur) > {TRIVIAL_EUR}
      UNION ALL
      SELECT month, subsidiary, 'balance', parent_bal, sub_bal FROM (
        SELECT m.month, CASE WHEN j.entity = 'EU01' THEN j.partner_entity ELSE j.entity END AS subsidiary,
               SUM(CASE WHEN j.entity = 'EU01' THEN j.amount_lc_cents / 100.0 ELSE 0 END) AS parent_bal,
               SUM(CASE WHEN j.entity <> 'EU01' THEN j.amount_lc_cents / 100.0 ELSE 0 END) / MAX(fx.close_rate) AS sub_bal
        FROM fact_journal j JOIN dim_month m ON j.posting_date <= m.month_end
        JOIN dim_entity e ON e.entity = CASE WHEN j.entity = 'EU01' THEN j.partner_entity ELSE j.entity END
        JOIN dim_fx_month fx ON fx.month = m.month AND fx.currency = e.currency
        WHERE j.account IN ('4330', '4030')
        GROUP BY ALL) WHERE ABS(parent_bal + sub_bal) > {TRIVIAL_EUR}
    """)


def c05_sales_cutoff(con):
    """Revenue must be posted in the month the goods were delivered (IFRS 15 transfer of control)."""
    return q(con, "SELECT entry_id, entity, doc_id, posting_date, delivery_date, amount_lc_cents FROM fact_journal "
                  "WHERE doc_type = 'SALES_INVOICE' AND account = '7000' "
                  "AND strftime(posting_date, '%Y-%m') <> strftime(CAST(delivery_date AS DATE), '%Y-%m')")


def c06_receivables_subledger_vs_gl(con):
    """Open items in the sales sub-ledger vs the general-ledger balance of account 430, per entity and month."""
    return q(con, f"""
      WITH sl AS (
        SELECT s.entity, m.month, SUM(s.cents) / 100.0 AS subledger_lc
        FROM subledger_sales_invoices s JOIN dim_month m
          ON s.invoice_date <= m.month_end AND s.collection_date > m.month_end
        GROUP BY ALL),
      gl AS (SELECT entity, month, balance_lc AS gl_lc FROM v_trial_balance_lc WHERE account = '4300')
      SELECT gl.entity, gl.month, gl.gl_lc, COALESCE(sl.subledger_lc, 0) AS subledger_lc,
             gl.gl_lc - COALESCE(sl.subledger_lc, 0) AS difference_lc
      FROM gl LEFT JOIN sl USING (entity, month)
      WHERE ABS(gl.gl_lc - COALESCE(sl.subledger_lc, 0)) > {TRIVIAL_EUR}
    """)


def c07_duplicate_supplier_invoices(con):
    return q(con, "SELECT entity, supplier_id, posting_date, amount_lc_cents, COUNT(DISTINCT entry_id) AS n "
                  "FROM fact_journal WHERE doc_type = 'SUPPLIER_INVOICE' AND account = '4000' "
                  "GROUP BY ALL HAVING COUNT(DISTINCT entry_id) > 1")


def c08_accruals_reversed(con):
    """Every month-end accrual (account 4009) must be reversed the following month (except the last month)."""
    return q(con, """
      SELECT a.entity, a.doc_id FROM fact_journal a
      LEFT JOIN fact_journal r ON r.doc_id = replace(a.doc_id, '-ACR', '-REV') AND r.account = '4009'
      WHERE a.doc_type = 'ACCRUAL' AND a.account = '4009' AND r.entry_id IS NULL
        AND strftime(a.posting_date, '%Y-%m') <> '2025-12'""")


def c09_cta_independent_recalculation(con):
    """Recompute the monthly CTA movement from local-currency data and rates only, and compare with the
    plug produced by the SQL translation (TOLERANCES.md: <= 1 EUR per entity and month)."""
    tb = q(con, """SELECT t.entity, t.month, a.translation, SUM(t.balance_lc) AS bal_lc, SUM(t.movement_lc) AS mov_lc
                   FROM v_trial_balance_lc t JOIN dim_account a USING (account) GROUP BY ALL""")
    fx = q(con, "SELECT f.month, e.entity, f.avg_rate, f.close_rate FROM dim_fx_month f JOIN dim_entity e ON e.currency = f.currency")
    cta = q(con, "SELECT entity, month, cta_eur FROM v_cta")
    out = []
    for e in C.SUBSIDIARIES:
        rates = fx[fx.entity == e].set_index("month")
        b_prev, c_prev, cta_prev = None, float(rates.loc["2023-12", "close_rate"]), 0.0
        for m in sorted(tb.month.unique()):
            t = tb[(tb.entity == e) & (tb.month == m)]
            B = t[t.translation == "close"].bal_lc.sum()
            flows = t[t.translation != "close"].mov_lc.sum()  # equity (historical) and P&L flows of the month
            c, a = float(rates.loc[m, "close_rate"]), float(rates.loc[m, "avg_rate"])
            if b_prev is None:  # first month: opening balances were translated at the 31-Dec-2023 rate
                opening = q(con, f"SELECT SUM(amount_lc_cents)/100.0 AS v FROM fact_journal j JOIN dim_account a USING (account) "
                                 f"WHERE entity = '{e}' AND doc_type = 'OPEN' AND a.translation = 'close'").v.iloc[0]
                b_prev = opening
                flows_open = -opening
                flows -= flows_open
            d_cta = -(b_prev * (1 / c - 1 / c_prev) + flows * (1 / a - 1 / c))
            sql_cta = float(cta[(cta.entity == e) & (cta.month == m)].cta_eur.iloc[0])
            out.append({"entity": e, "month": m, "recomputed_movement": d_cta, "sql_movement": sql_cta - cta_prev,
                        "difference": d_cta - (sql_cta - cta_prev)})
            b_prev, c_prev, cta_prev = B, c, sql_cta
    df = pd.DataFrame(out)
    return df[df.difference.abs() > 1.0]


CONTROLS = [
    ("C01", "Every journal entry balances (debits = credits)", c01_entries_balance),
    ("C02", "Trial balance sums to zero per entity and month", c02_trial_balance_zero),
    ("C03", "Consolidated balance sheet balances every month", c03_consolidated_balance_sheet_balances),
    ("C04", "Intercompany reconciliation (parent vs subsidiary)", c04_intercompany_reconciliation),
    ("C05", "Sales cut-off: posting month = delivery month", c05_sales_cutoff),
    ("C06", "Receivables sub-ledger = general ledger (430)", c06_receivables_subledger_vs_gl),
    ("C07", "No duplicate supplier invoices", c07_duplicate_supplier_invoices),
    ("C08", "Month-end accruals reversed next month", c08_accruals_reversed),
    ("C09", "Translation difference recomputed independently", c09_cta_independent_recalculation),
]


def run_controls(con) -> pd.DataFrame:
    rows = []
    for cid, desc, fn in CONTROLS:
        exc = fn(con)
        rows.append({"control": cid, "description": desc, "exceptions": len(exc), "status": "PASS" if exc.empty else "FAIL"})
    return pd.DataFrame(rows)
