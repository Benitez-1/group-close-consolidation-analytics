# Requirements → Evidence Matrix

**Purpose:** acceptance criterion for the project. Every requirement in **Box 1** must have evidence in the repository before v1.0 is considered done.
**Sample:** 13 job offers for junior Financial Controlling / FP&A / Reporting roles in Spain, collected on 2026-11-18. Details and links: [`job_offers.csv`](job_offers.csv).
**Sample caveats:** only 2 offers (O1, O2) have a visible publication date in November 2026 *and* a live page; 2 more (O8, O9) are live on company career sites without a visible date; the rest come from aggregators and could not be verified as still open. O10 asks for 3+ years and is kept only as a consolidation benchmark. Requirements were taken only from the text of each offer; nothing was inferred.

**Boxes**
- **Box 1:** the project can demonstrate it → evidence required.
- **Box 2:** the project cannot demonstrate it, but something else in the CV does.
- **Box 3:** nothing can demonstrate it today → documented, not blocking.

| # | Requirement | Offers (n/13) | Box | Planned evidence | Block | Release | Status |
|---|---|---|---|---|---|---|---|
| 1 | Monthly management reporting (P&L, KPIs, reports for management) | O1 O2 O3 O5 O6 O8 O9 O10 O12 O13 (10) | 1 | Monthly close pack PDF: one-page executive summary, P&L, KPIs, entity view | A + B | v1.0 | pending |
| 2 | Variance analysis vs budget / forecast / prior year | O1 O2 O3 O5 O6 O8 O11 O13 (8) | 1 | Actual vs budget vs PY; top-3 variances with cause and action (A). Published YoY split into FX effect vs constant currency (B) | A + B | v1.0 | **done** — Block B (`docs/block_b_financial_analysis.md` §2–3, reproduces Vidrala's −5.4% / −1.4%); Excel `BvA_2025` with FX split, flags and top-3 variances with cause and action |
| 3 | Budget and forecast preparation | O1 O2 O3 O10 O11 O12 O13 (7) | 1 | Annual budget + one reforecast (v1.0); three scenarios (v1.1) | A | v1.0 / v1.1 | **done** — budget 2025 and 6+6 reforecast (Excel `Budget_2025`, `Reforecast_6+6`); 3-scenario forecast back-tested (`docs/forecast_h1_2026.md`, Excel `Forecast_H1_2026`) |
| 4 | Advanced Excel / Google Sheets | O1 O2 O3 O4 O8 O10 O11 (7) | 1 | Excel workbook with live formulas: budget, reforecast, variance bridge | A | **v1.0 (moved up from v1.1)** | **done** — `output/Group_Budget_Forecast_Model.xlsx` (1,568 formulas, 0 errors, all checks TRUE) |
| 5 | Monthly close support | O1 O2 O5 O10 O12 (5) | 1 | Close calendar (day by day), checklist, materiality thresholds, trial balance tests, cut-off test | A | v1.0 | **done** — `docs/block_a_close_and_consolidation.md` §3, controls C01–C09, `output/block_a_materiality.csv` |
| 6 | Process improvement / automation of reporting | O1 O2 O8 O9 O11 (5) | 1 | End-to-end pipeline run with one command; automated controls | A | v1.0 | **done** — `python run_all.py`; 34 automated tests |
| 7 | Multi-entity consolidation | O2 O6 O9 O10 (4) | 1 | FX translation (average / closing rate), intragroup eliminations, translation differences in equity, tests | A | v1.0 | **done** — `sql/model.sql`; C09 recomputes CTA independently |
| 8 | Reconciliations | O5 O7 O12 (3) | 1 | Intercompany reconciliation; reconciliation to published figures; injected-error table | A | v1.0 | **done** — C04, C06; `output/block_a_reconciliation_to_published.csv`; `output/block_a_error_injection.csv` |
| 9 | Profitability / margin analysis | O6 O8 O13 (3) | 1 | Contribution margin by product family (A, simulated); margin by segment (B, published) | A + B | v1.0 | **done** — segment margins and margin bridge (Block B §1, §3); price-volume-mix by product family (Excel `PVM_2025`) |
| 10 | Power BI | O3 O8 O10 (3) | 1 (v1.1) / 2 now | Power BI report on the star schema (v1.1). Until then: KPI dashboards built at Sinérgica | A | v1.1 | pending |
| 11 | Financial modelling | O1 O6 (2) | 1 | Same Excel workbook as #4 (traceable formulas, documented assumptions) | A | v1.0 | **done** — inputs in blue on `Assumptions`, sources in cell comments |
| 12 | IFRS / statutory accounts / audit support | O9 O10 (2) | 1 (partial) | Block B built from audited IFRS consolidated accounts; chart of accounts mapped IFRS ↔ PGC | A + B | v1.0 | **done** — PGC↔IFRS mapping (`src/block_a/coa.py`); Block B built on audited IFRS accounts, APM reconciliations (EBITDA, net debt, FCF) |
| 13 | Hands-on use of AI tools | O1 (1) | 1 | README section "How AI was used and how the output was verified" | — | v1.0 | pending |
| 14 | Degree in Business / Economics / Finance | O1 O2 O3 O5 O6 O8 O9 O10 O11 (9) | 2 | ADE, Universidad de Málaga (2026) | CV | — | covered |
| 15 | English | O1 O2 O3 O4 O8 O9 O10 O11 (8) | 2 | All deliverables in English (written); spoken level shown in CV / interview | CV | — | covered |
| 16 | ERP / financial systems (SAP in 3 offers: O3 nice, O8 nice, O10 required) | O1 O2 O3 O8 O9 O10 O12 O13 (8) | 2 / 3 | Odoo implementation at Sinérgica (Box 2). SAP specifically: Box 3 | CV | — | partial |
| 17 | At least 1 year of experience | O1 O2 O3 O5 O6 O7 O8 O9 O10 O12 O13 (11) | 3 | Not closable. Compensated by the Sinérgica internship + this project. O1 explicitly accepts first-job candidates whose projects show the skills | CV | — | documented |

## What the matrix changed in the plan
1. **Excel moves into v1.0.** It is the most requested tool (7/13); leaving it for v1.1 would ship without evidence for a top requirement.
2. **Variance analysis and budget/forecast are the core**, not consolidation: they appear in 8 and 7 offers; consolidation in 4. Consolidation stays as the differentiator.
3. **Power BI can wait** (3/13), and is partly covered by previous work.
4. **Experience is the main gap** (11/13) and no project closes it. The project's job is to make the "1 year" filter negotiable, which O1 states explicitly.
