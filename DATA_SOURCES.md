# Data sources

All published figures used in the project are in [`data/published/anchor_figures.csv`](data/published/anchor_figures.csv) (471 figures). Each row gives the document, page or form field, unit and use. The figures were copied by hand and checked by 25 accounting-identity tests (`tests/test_published_data.py`). For example, the segment EBITDA rebuilt from the audited segment note matches the management report to 0.1 EURm in all six segment-years.

| Code | Document | Publisher | Date |
|---|---|---|---|
| D25 | Consolidated annual accounts and management report 2025 (IFRS-EU), audited | Vidrala, S.A. (filed with CNMV) | Authorised for issue 24-Feb-2026; published 25-Feb-2026 |
| D24 | Consolidated annual accounts and management report 2024 (IFRS-EU), audited | Vidrala, S.A. (filed with CNMV) | Filed 28-Feb-2025 |
| H24 / H25 / H26 | Half-yearly financial report (CNMV standard form), H1 2024 / H1 2025 / H1 2026 | CNMV | Periods ending 30-Jun of each year |
| P1Q24, P9M24, P1Q25, P9M25 | Results presentations Q1 2024, 9M 2024, Q1 2025, 9M 2025 | Vidrala, S.A. | 30-Apr-2024, 25-Oct-2024, 29-Apr-2025, 29-Oct-2025 |
| ECB | Euro foreign exchange reference rates (GBP, BRL), daily | European Central Bank | Series to 27-Nov-2026; subset in `data/published/ecb_eur_reference_rates_gbp_brl.csv` |

The original PDFs are not redistributed in this repository. They can be downloaded from the CNMV and from Vidrala's investor relations website.

## Decisions taken from the documents

1. **Perimeter of the simulated group (Block A): FY2024–FY2025, three segments.** These are Vidrala Europe (EUR), UK & Ireland (GBP) and Brazil (BRL), the segments defined in D25 note 4.
   - **Italy** was sold in July 2024 and is reported as discontinued from March 2024 (D25 p222). It contributes 17.0 EURm of sales in January–February 2024 and is **excluded** from the simulated group.
   - **Chile** (Cristalerías Toro) was agreed on 11-Dec-2025 and was expected to close afterwards (D25 p269, note 30). It is **outside** the 24 months.
2. **The forecast is tested against H1 2026 on Vidrala Europe and UK & Ireland only.** In H1 2026 the former Brazil segment is reported as "South America" and already includes Chile, so it is not comparable. Vidrala Europe H1 2026 was also affected by storm Kristin in the Portuguese plants (D25 p269), which the test must explain rather than hide.
3. **FX rates come from the ECB.** GBP averages match Vidrala's disclosed averages to the third decimal. BRL averages differ by up to 0.47% ([`docs/fx_check.md`](docs/fx_check.md)).
4. **Definitions follow Vidrala's APMs** (D25 p292–293):
   - EBITDA excludes impairments and, in 2025, 13.7 EURm of UK restructuring costs.
   - Net debt excludes IFRS 16 leases.
   - Free cash flow is defined as the change in net debt plus dividends and buybacks. This is **not** the textbook EBITDA-to-FCF bridge; Block B builds both and reconciles them.

## Open item
- The H1 2025 consolidated result is 107,842 kEUR in the H1 2025 report (H25, field 1288). In the H1 2026 report, the same comparative is split into 141,311 continuing and −33,469 discontinued (H26, fields 1280/1285). The form does not explain the split, and the interim financial statements that would explain it are not among the documents used. The project uses only revenue from these forms, which is identical in both filings (751,140 kEUR).
