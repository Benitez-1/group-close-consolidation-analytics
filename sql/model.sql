-- =====================================================================================================
-- Block A data model (DuckDB). Star schema:
--   fact_journal  (one row per journal line, local currency, integer cents)
--   dim_account, dim_entity, dim_fx_month, dim_customer, dim_supplier, dim_month
-- Views: trial balance (LC) -> translation to EUR (IAS 21) -> eliminations -> consolidated trial balance
-- =====================================================================================================

CREATE OR REPLACE TABLE dim_month AS
SELECT strftime(d, '%Y-%m') AS month, year(d) AS year, quarter(d) AS quarter,
       last_day(d) AS month_end
FROM range(DATE '2024-01-01', DATE '2026-01-01', INTERVAL 1 MONTH) t(d);

-- Monthly movement per entity, account and month (LC)
CREATE OR REPLACE VIEW v_movement_lc AS
SELECT entity, account, strftime(posting_date, '%Y-%m') AS month,
       SUM(CASE WHEN doc_type = 'OPEN' THEN amount_lc_cents ELSE 0 END) / 100.0 AS opening_lc,
       SUM(CASE WHEN doc_type <> 'OPEN' THEN amount_lc_cents ELSE 0 END) / 100.0 AS movement_lc
FROM fact_journal GROUP BY ALL;

-- Trial balance in local currency: one row per entity x account x month-end (cumulative balances)
CREATE OR REPLACE VIEW v_trial_balance_lc AS
WITH grid AS (
  SELECT e.entity, a.account, m.month
  FROM (SELECT DISTINCT entity FROM fact_journal) e
  CROSS JOIN (SELECT DISTINCT entity AS ent, account FROM fact_journal) a
  CROSS JOIN dim_month m
  WHERE a.ent = e.entity
)
SELECT g.entity, g.account, g.month,
       COALESCE(mv.opening_lc, 0) + COALESCE(mv.movement_lc, 0) AS movement_lc,
       SUM(COALESCE(mv.opening_lc, 0) + COALESCE(mv.movement_lc, 0))
           OVER (PARTITION BY g.entity, g.account ORDER BY g.month) AS balance_lc
FROM grid g LEFT JOIN v_movement_lc mv USING (entity, account, month);

-- Translation to EUR (IAS 21, closing-rate method)
--   balance-sheet items: closing rate of the month
--   equity (share capital, reserves) and investments: historical rate (opening at 31-Dec-2023 rate,
--     later movements at the average rate of the month in which they occur)
--   income and expenses: average rate of the month
CREATE OR REPLACE VIEW v_translated AS
WITH mv AS (
  SELECT mv.entity, mv.account, mv.month, mv.opening_lc, mv.movement_lc,
         fx.avg_rate, fx.close_rate, fo.close_rate AS open_rate, a.translation
  FROM v_movement_lc mv
  JOIN dim_entity e USING (entity)
  JOIN dim_account a USING (account)
  JOIN dim_fx_month fx ON fx.month = mv.month AND fx.currency = e.currency
  JOIN dim_fx_month fo ON fo.month = '2023-12' AND fo.currency = e.currency
),
flows AS (  -- EUR value of each month's flows under the historical / average conventions
  SELECT entity, account, month, translation,
         opening_lc / open_rate + movement_lc / avg_rate AS flow_eur
  FROM mv
),
grid AS (
  SELECT tb.entity, tb.account, tb.month, tb.balance_lc, tb.movement_lc, a.translation, a.statement,
         fx.close_rate, fx.avg_rate
  FROM v_trial_balance_lc tb
  JOIN dim_entity e USING (entity)
  JOIN dim_account a USING (account)
  JOIN dim_fx_month fx ON fx.month = tb.month AND fx.currency = e.currency
)
SELECT g.entity, g.account, g.month, g.statement, g.translation, g.balance_lc,
       CASE WHEN g.translation = 'close' THEN g.balance_lc / g.close_rate
            ELSE SUM(COALESCE(f.flow_eur, 0)) OVER (PARTITION BY g.entity, g.account ORDER BY g.month)
       END AS balance_eur,
       COALESCE(f.flow_eur, 0) AS movement_eur      -- for P&L accounts: the month's income/expense in EUR
FROM grid g LEFT JOIN flows f USING (entity, account, month);

-- Cumulative translation difference (CTA) per entity and month = the amount that makes the translated
-- trial balance sum to zero. It is recognised in equity (other comprehensive income).
CREATE OR REPLACE VIEW v_cta AS
SELECT entity, month, -SUM(balance_eur) AS cta_eur
FROM v_translated GROUP BY entity, month;

-- Eliminations (EUR, cumulative balances at each month-end)
CREATE OR REPLACE VIEW v_eliminations AS
-- 1) intercompany receivables / payables
SELECT 'IC_BALANCES' AS elimination, t.month, t.entity, t.account, -t.balance_eur AS balance_eur
FROM v_translated t JOIN dim_account a USING (account)
WHERE a.intercompany AND a.statement = 'BS' AND t.account IN ('4330', '4030')
UNION ALL
-- 2) intercompany income / expense (management fees)
SELECT 'IC_PL', t.month, t.entity, t.account, -t.balance_eur
FROM v_translated t JOIN dim_account a USING (account)
WHERE a.intercompany AND a.statement = 'PL'
UNION ALL
-- 3) parent's investment against the subsidiaries' equity at acquisition (historical rate)
SELECT 'INVESTMENT_EQUITY', t.month, t.entity, t.account, -t.balance_eur
FROM v_translated t
WHERE (t.entity = 'EU01' AND t.account = '2403') OR (t.entity <> 'EU01' AND t.account IN ('1000', '1130'));

-- Elimination differences: what does not net to zero is posted to a separate account and must be ~0
CREATE OR REPLACE VIEW v_elimination_differences AS
SELECT elimination, month, -SUM(balance_eur) AS difference_eur
FROM v_eliminations GROUP BY ALL;

-- Consolidated trial balance (EUR): translated entities + CTA + eliminations + elimination differences
CREATE OR REPLACE VIEW v_consolidated_tb AS
SELECT month, account, SUM(balance_eur) AS balance_eur FROM (
    SELECT month, account, balance_eur FROM v_translated
    UNION ALL SELECT month, '1350', cta_eur FROM v_cta
    UNION ALL SELECT month, account, balance_eur FROM v_eliminations
    UNION ALL SELECT month, 'ELIM_DIFF', difference_eur FROM v_elimination_differences
) GROUP BY ALL;

-- P&L by entity, year and IFRS line (EUR), before and after intercompany eliminations
CREATE OR REPLACE VIEW v_pl_entity_year AS
SELECT t.entity, m.year, a.ifrs_line, a.intercompany, -SUM(t.movement_eur) AS amount_eur
FROM v_translated t JOIN dim_account a USING (account) JOIN dim_month m USING (month)
WHERE a.statement = 'PL' GROUP BY ALL;

-- Consolidated income statement by year (published sign: income +, expense -)
CREATE OR REPLACE VIEW v_consolidated_pl AS
SELECT year, ifrs_line, SUM(amount_eur) AS amount_eur
FROM v_pl_entity_year WHERE NOT intercompany GROUP BY ALL;

-- Consolidated balance sheet at each year end (assets +, liabilities and equity shown positive)
CREATE OR REPLACE VIEW v_consolidated_bs AS
SELECT c.month,
       CASE WHEN c.account = '1350' THEN 'Otro resultado global'
            WHEN c.account = 'ELIM_DIFF' OR a.statement = 'PL' THEN 'Ganancias acumuladas'  -- result since 1-Jan-2024
            ELSE a.ifrs_line END AS ifrs_line,
       SUM(c.balance_eur) AS balance_eur      -- debit +, credit -
FROM v_consolidated_tb c LEFT JOIN dim_account a USING (account)
GROUP BY ALL;
