# Block B — Financial analysis of Vidrala, S.A. (PUBLISHED data only)

> Inputs are published figures only: audited consolidated accounts 2025 (D25), CNMV half-year reports, results presentations and ECB reference rates. Each input has a document and page in `data/published/anchor_figures.csv`. The outputs are calculations on those inputs (`src/block_b/analysis.py`, tables in `output/block_b_*.csv`). Independent exercise; no relationship with Vidrala, S.A.

**Perimeter:** continuing operations, i.e. Vidrala Europe, UK & Ireland and Brazil. Italy, sold in 2024, is excluded from comparisons, as in Vidrala's own "comparable perimeter".

## 1. Segment performance, FY2025 vs FY2024 (EURm)
| Segment | Sales 2024 | Sales 2025 | Δ sales | EBITDA 2024 | EBITDA 2025 | Margin 2024 | Margin 2025 | Share of 2025 sales |
|---|---|---|---|---|---|---|---|---|
| Vidrala Europe | 740.1 | 713.5 | −3.6% | 222.2 | 231.1 | 30.0% | 32.4% | 48.7% |
| UK & Ireland* | 631.8 | 573.9 | −9.2% | 145.8 | 134.6 | 23.1% | 23.5% | 39.2% |
| Brazil | 199.4 | 177.8 | −10.8% | 81.4 | 75.4 | 40.8% | 42.4% | 12.1% |
| **Group** | **1,571.3** | **1,465.2** | **−6.8%** | **449.4** | **441.1** | **28.6%** | **30.1%** | 100% |

\*UK 2025 EBITDA excludes 13.7 EURm of restructuring costs, as Vidrala reports it.

**Reading:** sales fell in all three segments, yet the margin rose in all three. Brazil has the highest margin (42%) but is the smallest segment. Europe is the only segment whose EBITDA grew.

## 2. How much of the sales decline is currency? (FX effect vs constant currency)
**Method:**
1. Rebuild quarterly sales per segment from the published Q1 and 9M figures (presentations), H1 (CNMV) and the full year (annual report).
2. Convert each quarter to local currency with that quarter's ECB average rate.
3. Translate the 2025 quarters back at the 2024 rates of the same quarter.

| Segment | Reported Δ | Δ at constant currency | FX effect |
|---|---|---|---|
| Vidrala Europe (EUR) | −3.6% | −3.6% | 0.0% |
| UK & Ireland (GBP) | −9.2% | −8.1% | −1.1% |
| Brazil (BRL) | −10.8% | −3.4% | **−7.5%** |
| **Group** | −6.8% | **−5.36%** | **−1.40%** |

**Validation:** Vidrala reports −5.4% at constant currency and comparable perimeter, and −1.4% FX effect (D25 p274). The recalculation reproduces both to the rounding unit of the source (test `test_constant_currency_and_fx_effect_match_vidrala_bridge`).

**Reading:** Brazil's reported decline is mostly currency. In local currency its sales fell 3.4%, not 10.8%. Judging the Brazilian business on euro figures would overstate its decline by a factor of three.

## 3. Why did the EBITDA margin rise while sales fell? (margin bridge by cost line, group)
| Line (as % of sales) | 2024 | 2025 | Impact on margin |
|---|---|---|---|
| Change in finished-goods inventories | −4.36% | −0.13% | **+4.23 pp** |
| Other operating income | +1.78% | +3.27% | +1.49 pp |
| Raw materials and consumables | −38.06% | −39.68% | −1.62 pp |
| Personnel (excl. restructuring) | −17.90% | −19.54% | −1.64 pp |
| Other operating expenses | −12.92% | −13.85% | −0.93 pp |
| **EBITDA margin** | **28.55%** | **30.06%** | **+1.51 pp** |

**Reading:** the arithmetic shows that the margin expansion does not come from costs falling faster than sales.
- In a P&L by nature, a reduction of finished-goods stock is recorded as a cost. In 2024, finished-goods inventory fell by 68.6 EURm (4.4% of sales); in 2025 it was almost unchanged. That swing alone adds 4.2 pp to the 2025 margin.
- Other operating income added 1.5 pp. Note 22 does not explain 43.1 EURm of it ("Otros").
- Every cost line incurred in the year *rose* as a share of the smaller sales base: −4.2 pp combined. This is operating deleverage.

**Question to ask management:** how much of the 2025 margin is sustainable once inventory levels and other income normalise?

## 4. Working capital
| | 2024 (year-end) | 2025 (year-end) | 2025 (average balances) |
|---|---|---|---|
| DSO: gross trade receivables / revenue × 365 | 79 | 76 | 81 |
| DIO: inventories / (consumption − change in finished goods) × 365 | 135 | 158 | 157 |
| DPO: trade payables / (net purchases + other expenses) × 365 | 122 | 113 | 117 |
| **Cash conversion cycle (DSO + DIO − DPO)** | **92** | **122** | **120** |

**Reading and caveats:**
- **DIO is high and rose** (135 → 158 days at year-end). The inventory balance (252 EURm) is valued at full production cost, while the denominator uses materials cost only, so DIO is overstated in absolute terms. The *increase* is the signal: stock stayed flat while sales fell.
- **DPO looks long against the legal benchmark.** It is 113–122 days, while the legal average payment period for the Spanish entities is 43–50 days (D25 p261). Three reasons:
  - the trade-payables line probably includes items outside the purchase base;
  - 39.2 EURm of it is paid through *confirming*, a supplier-finance arrangement that sits in payables;
  - the legal figure covers Spanish entities only.
  Block A hits the same wall: reproducing the published payables balance requires ~120–130-day supplier terms.
- **No factoring:** Vidrala states that no receivables were discounted (D25 p250), so DSO is not flattered by selling receivables.

## 5. From EBITDA to free cash flow, FY2025 (EURm)
| Step | EURm | % of EBITDA |
|---|---|---|
| EBITDA (APM, excl. restructuring) | 441.0 | 100% |
| Restructuring costs (UK) | −13.7 | |
| EBITDA (statutory) | 427.4 | |
| Other non-cash items and reconciling differences | +6.2 | |
| Change in working capital | +0.8 | |
| Income tax paid | −40.8 | |
| **Operating cash flow before interest** | **393.6** | 89% |
| Capex (PP&E + intangibles) | −188.5 | |
| **Free cash flow before interest** | **205.1** | **46.5%** |
| Net interest paid | −13.3 | |
| **Free cash flow after interest (cash-flow-statement build)** | **191.8** | 43.5% |
| *Free cash flow as defined by Vidrala* | *200.1* | *45.4%* |

**Checks:**
- The build reproduces the published operating cash flow, 380.3 EURm (asserted in code).
- Vidrala builds FCF differently: the change in net debt (including leases) plus dividends, buybacks, FX on debt and the IFRS 16 change (D25 p293). Its 200.1 is therefore 8.3 EURm above the cash-flow-statement build. The gap is a **definition difference, not an error**. Debt-based definitions also capture non-cash movements in debt, such as new leases, FX revaluation and accrued interest.

**Reading:** a little under half of EBITDA becomes free cash flow. Capex, at 43% of EBITDA, is the main use. Working capital was neutral in 2025.

## 6. Capital intensity and leverage
| | 2024 | 2025 |
|---|---|---|
| Capex / sales: Vidrala Europe | 16.0% | 16.3% |
| Capex / sales: UK & Ireland | 6.4% | 8.1% |
| Capex / sales: Brazil | 10.3% | 12.6% |
| Capex / D&A: Vidrala Europe | 2.3x | 2.0x |
| Capex / D&A: UK & Ireland | 0.8x | 0.9x |
| Net debt / EBITDA (excl. IFRS 16) | 0.55x | **0.24x** (Vidrala reports 0.2x) |

**Reading:** Europe invests about twice its depreciation, consistent with an investment phase. The UK invests below depreciation. Leverage is low, which leaves room for the Chilean acquisition (agreed in December 2025, enterprise value about 77 EURm, D25 p269).

## 7. Exposure to currencies (published, D25 p230)
48.8% of 2025 sales and 49.6% of EBITDA were generated in currencies other than the euro. Vidrala's published sensitivity: a 5% depreciation of GBP reduces profit by 1.5%, and of BRL by 0.8%.
