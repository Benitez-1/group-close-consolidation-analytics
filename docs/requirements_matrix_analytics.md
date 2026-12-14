# Requirements → Evidence: business / data analyst and consulting roles

**Why this second matrix:** the target roles moved from controlling towards business analytics, data analysis and consulting. This checks the same project against what those offers ask for.
**Sample:** 8 offers seen on 2026-12-14 through job aggregators (Jooble, Tecnoempleo, Glassdoor, freehire). Requirements were taken only from the visible offer text. Status (open or closed) was **not** verified on the employers' sites.

| ID | Role | Employer | Location | Seen / dated |
|---|---|---|---|---|
| A1 | Strategy Analyst: Data-Driven Insights | EY | Málaga (hybrid) | listed ~4 days before 14-Dec-2026 |
| A2 | Junior Data Analyst / BI Analyst (English C1) | Second Window | 100% remote | 10-Sep-2026 |
| A3 | Junior, Business Analytics team | Quental | 100% remote | 19-Feb-2026 |
| A4 | Junior Data Analyst | not shown | Madrid | Glassdoor listing |
| A5 | Analytics Consultant | not shown | Barcelona | Glassdoor listing |
| A6 | Data Analyst (Python & SQL) | IQVIA (via IMAN Global Consulting) | remote, Spain | 9-Nov-2026 |
| A7 | Procurement Analyst | ALDI Nord | Spain | Glassdoor listing |
| A8 | Revenue Growth & Customer Analytics (intern) | not shown | Madrid | Sep-2026 |

| Requirement | Offers | Evidence in this project | Status |
|---|---|---|---|
| SQL for querying and transforming data | A4 A5 A6 A8 | `sql/model.sql`: trial balance, translation, eliminations, consolidation in DuckDB | **covered** |
| Python (pandas, NumPy) for cleaning and analysis | A4 A5 A6 A8 | `src/`: data generation, analysis, forecast; 47 tests | **covered** |
| Excel / PowerPoint | A6 A7 A8 | Excel model with 1,568 live formulas; 10-page PDF pack | **covered** (PowerPoint: the pack plays that role) |
| Executive presentations, business cases, actionable recommendations | A1 A5 | Case pack: executive summary, top-3 variances with cause and action, one-page case | **covered** |
| Data validation and quality | A6 | 471 published figures tested by identities; Excel `Checks` sheet; injected errors | **covered** |
| Trend analysis and forecasting | A6 A7 | H1 2026 driver-based forecast back-tested on actuals; constant-currency trends | **covered** |
| Dashboards (Power BI / Tableau) | A2 A5 A6 | Not built yet. The data model (`output/block_a_journal.parquet`, CSV outputs) is ready for it | **gap → next step (v1.1)** |
| Consumer and market data (Nielsen, Kantar, customer analytics) | A7 A8 | Price-volume-mix by product family only (simulated); no external market data | **partial** |
| English | A2 A7 | All deliverables in English | covered (written) |
| ≥1 year of experience | A4 A6 | Sinérgica internship plus this project | not closable |

**Conclusion:** the project covers the technical core that analyst and consulting offers ask for (SQL, Python, Excel, forecasting, recommendations). The visible gap is a **dashboard**, and closing it is the highest-value next step after publishing.
