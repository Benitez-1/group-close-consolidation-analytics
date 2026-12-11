# Forecast & analytics — H1 2026 sales, back-tested against actuals

> **Question:** standing at the publication of the FY2025 results (25-Feb-2026), what H1 2026 sales should we expect for Vidrala Europe and UK & Ireland? And how wrong would we have been?
> **Information set:** only figures published up to the FY2025 results, plus ECB rates up to 31-Dec-2025. The H1 2026 actuals (CNMV half-year report) were used **only** to score the forecast. Code: `src/forecast/forecast_h1_2026.py`; tables: `output/forecast_*.csv`.

**Scope:** Brazil is excluded from the back-test. In H1 2026 Vidrala reports a "South America" segment that already includes Chile (acquisition agreed in Dec-2025), so actual and forecast would not measure the same perimeter.

## 1. Method (driver-based, as an FP&A or strategy team would build it)
1. **Rebuild quarterly sales by segment (2024–2025)** from the published Q1, H1, 9M and FY figures.
2. **Remove currency.** Convert each quarter to local currency with that quarter's ECB average rate, so that growth reflects the business and not the exchange rate.
3. **Measure momentum.** Compute year-on-year growth by quarter at constant currency:

| Segment | Q1 2025 | Q2 2025 | Q3 2025 | Q4 2025 |
|---|---|---|---|---|
| Vidrala Europe | −4.1% | −4.2% | +1.4% | −7.7% |
| UK & Ireland (in GBP) | −10.2% | −12.2% | −1.9% | −8.1% |

4. **Set the drivers before looking at the answer:**

| Driver | Pessimistic | Base | Optimistic |
|---|---|---|---|
| Local-currency growth | weakest 2025 quarter | average of Q3–Q4 2025 (latest momentum) | strongest 2025 quarter |
| EUR/GBP rate | GBP 5% weaker | closing rate 31-Dec-2025 (0.8726), frozen | GBP 5% stronger |

The ±5% is the shock Vidrala itself uses in its FX sensitivity (D25 p230).

5. **Forecast:** H1 2026 (EUR) = H1 2025 in local currency × (1 + growth) ÷ assumed rate.
6. **Benchmark:** seasonal naive, i.e. "H1 2026 = H1 2025". A model is only useful if it beats this.

## 2. Result (EURm)
| Segment | Pessimistic | **Base** | Optimistic | Seasonal naive | **Actual H1 2026** |
|---|---|---|---|---|---|
| Vidrala Europe | 353.8 | **371.4** | 389.0 | 383.4 | **364.4** |
| UK & Ireland | 226.7 | **257.4** | 279.8 | 280.7 | **249.8** |
| **Total** | 580.5 | **628.8** | 668.8 | 664.1 | **614.1** |

| Accuracy | Base | Seasonal naive |
|---|---|---|
| Error, Vidrala Europe | +1.9% | +5.2% |
| Error, UK & Ireland | +3.1% | +12.4% |
| **Mean absolute error** | **2.5%** | **8.8%** |
| Actual inside the pessimistic–optimistic range? | Yes, both segments | — |

## 3. Why the base case was wrong: error decomposition
The error splits exactly into a growth part and an FX part (test `test_error_decomposition_adds_up`):

| Segment | Assumed growth (LC) | Actual growth (LC) | Error from growth | Assumed rate | Actual avg rate | Error from FX | Total error |
|---|---|---|---|---|---|---|---|
| Vidrala Europe | −3.1% | −5.0% | +1.9 pp | 1.000 | 1.000 | 0.0 pp | +1.9% |
| UK & Ireland | −5.0% | −8.4% | +3.7 pp | 0.8726 | 0.8672 | −0.6 pp | +3.1% |

**Reading:**
- The base case was too optimistic in both segments because **the decline accelerated**. Local-currency sales fell 5.0% in Europe and 8.4% in the UK, against assumed declines of 3.1% and 5.0%.
- The FX assumption (freeze the year-end rate) was close. GBP was slightly stronger than assumed, which *reduced* the UK error by 0.6 pp.
- For Europe, the annual report already flagged storm Kristin (Portuguese plants, early 2026; preliminary economic impact of 10–15 EURm, D25 p269). A reviewer should ask whether the base case should have priced that in. Here it was not, to keep the drivers mechanical and set in advance.

## 4. Sensitivity: which assumption matters most? (base case, both segments)
| Driver | Impact on H1 2026 sales |
|---|---|
| GBP ±5% vs EUR | ±13.5 EURm (±2.2%) |
| Vidrala Europe growth ±1 pp | ±3.8 EURm (±0.6%) |
| UK & Ireland growth ±1 pp | ±2.7 EURm (±0.4%) |

**Reading:** a plausible currency move (5%) moves the forecast more than a full point of growth in either segment. Management should report and target the UK in **local currency**, and treat FX as a separate, explicitly stated assumption.

## 5. Limitations
- Only 8 quarters of comparable history, which is too short for statistical time-series models (ARIMA, Prophet). With this much data, a transparent driver-based model with stated assumptions is more defensible.
- Q1 figures come from presentation charts rounded to EURm.
- H1 includes services revenue (<0.3% of sales).
- Translation of H1 2026 actuals to local currency uses the half-year average rate.
- Scenario ranges come from 2025 dispersion. They are not probabilistic confidence intervals.
