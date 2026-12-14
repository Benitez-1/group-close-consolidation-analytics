# 15 technical questions you should be able to answer (with the numbers)

Each answer is short on purpose: say it in about 30 seconds, then open the file if they want more.

## Data and method
**1. Is the data real?**
Two layers, labelled.
- **Block B and the forecast use only published data:** Vidrala's audited accounts, CNMV half-year reports and ECB rates. There are 471 figures, each with document and page.
- **Block A's transactions are simulated**, because no company publishes its journal entries. They are calibrated so that the group totals equal the published figures. For example, consolidated revenue is exactly €1,467.3m in 2025.

**2. If you calibrate the simulation to the published totals, doesn't the reconciliation prove nothing?**
It proves the pipeline, not the data. The pipeline runs from local-currency entries through translation and eliminations to the consolidated statements, and the reconciliation shows it loses and duplicates nothing. I said so in writing before calculating (`TOLERANCES.md`). The figures I did **not** calibrate are reported as independent checks. Fixed assets at year-end 2025 come within 0.04%; 2025 translation differences are off by 54%, and I report that rather than force it.

**3. How did you use AI?**
I used Claude as a coding co-pilot. I set the questions, the structure, the controls and the tolerances, and I verified the output: 47 automated tests, an Excel `Checks` sheet, and figures that tie to the published accounts. I can explain any formula.

## Close and consolidation (Block A)
**4. How do you translate a GBP subsidiary into euros, and where does the difference go?**
Under IAS 21: assets and liabilities at the closing rate, P&L at the average rate, equity at historical rates. The balancing difference is the CTA and goes to OCI in equity, not to the P&L. I recompute it independently (control C09) and it matches to the euro.

**5. What do you eliminate on consolidation?**
- Intercompany balances: the parent's receivable against the subsidiary's payable.
- Intercompany income and expense: management fees.
- The parent's investment against the subsidiary's equity.

After elimination, the intercompany accounts are exactly zero. FX differences on intercompany payables are **not** eliminated (IAS 21.45).

**6. Your trial balance balances. Is the close right?**
Not necessarily. Of 5 injected errors, the trial balance caught only 1, the unbalanced entry. A cut-off error, a duplicate invoice, an unreversed accrual and a one-sided intercompany posting all leave it in balance. They need specific controls: C05, C07, C08 and C04.

**7. What is an accrual and how did you test it?**
An accrual records a cost in the month it is incurred even if the invoice arrives later (PGC 4009, invoices pending receipt). It must be reversed the next month. Control C08 checks every reversal, and the injected error E5 proved the control works.

## Variance analysis (Excel)
**8. Why use a fixed budget exchange rate?**
To separate currency from performance. I restate actuals at budget rates:
- FX effect = actual − actual at budget rates.
- Operational variance = actual at budget rates − budget.

Group revenue missed budget by €132.2m: **€21.3m FX, €110.9m operational.**

**9. How do you split a revenue variance into price, volume and mix?**
- **Price** = (actual price − budget price) × actual volume.
- **Volume** = (actual − budget total volume) × budget mix × budget price.
- **Mix** = actual total volume × (actual − budget mix) × budget price.

They add up exactly. For the UK: volume −€51.1m, price −€8.6m, mix +€2.5m = −€57.3m. That is a volume problem.

**10. Which variances do you comment on?**
Only those above both thresholds, €5.5m (performance materiality) **and** 5%. The absolute filter avoids noise on big lines; the relative filter avoids normal fluctuations.

**11. What is a 6+6 reforecast and was it useful here?**
Six months of actuals plus six months of budget scaled by the H1 actual/budget ratio. It landed within 1.0% of full-year revenue, while the budget had missed by 8.3%.

## Financial analysis (Block B, published)
**12. Vidrala's sales fell 6.8%. How much was currency?**
I rebuilt quarterly sales by segment from the filings and translated them with ECB quarterly average rates. Constant currency comes out at −5.36% and FX at −1.40%. Vidrala reports −5.4% and −1.4%. Brazil alone: −10.8% reported, −3.4% in reais.

**13. The EBITDA margin rose 1.5 pp while sales fell. Is that efficiency?**
No. The margin bridge shows that the end of the 2024 destocking adds +4.2 pp: inventory reductions are a cost in a P&L by nature. Materials, personnel and other costs all rose as a share of sales (−4.2 pp together), and other income added +1.5 pp. I would ask management how much of it is sustainable.

**14. How much of EBITDA becomes cash?**
The steps from €441.0m of EBITDA: restructuring −13.7, other non-cash items +6.2, working capital +0.8, tax paid −40.8, capex −188.5, interest −13.3. That leaves €205.1m before interest (46.5% of EBITDA) and €191.8m after. Vidrala reports €200.1m because it defines FCF from the change in net debt. The difference is definitional, not an error.

## Forecast
**15. How did you forecast H1 2026 and how good was it?**
A driver-based model with assumptions fixed in advance:
- constant-currency growth (momentum of Q3–Q4 2025 for the base case; weakest and strongest quarter for the range);
- GBP frozen at the year-end rate, ±5% for the scenarios.

Scored on actuals: **2.5% average error vs 8.8% for "same as last year"**, and the actuals fell inside the range. The miss came from the decline accelerating (UK −8.4% in GBP against an assumed −5.0%), not from FX. The biggest sensitivity is GBP ±5%, at ±€13.5m.
