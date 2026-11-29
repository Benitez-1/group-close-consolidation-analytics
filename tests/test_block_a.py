"""Block A acceptance tests (TOLERANCES.md sections 2 and 3)."""
import pytest

from src.block_a import generate, database, controls, reconcile, inject_errors


@pytest.fixture(scope="session")
def built(tmp_path_factory):
    journal, info = generate.build(verbose=False)
    con = database.build_database(journal, info, tmp_path_factory.mktemp("db") / "test.duckdb")
    return journal, info, con


def test_every_entry_balances(built):
    assert controls.c01_entries_balance(built[2]).empty


def test_trial_balance_sums_to_zero_per_entity_and_month(built):
    assert controls.c02_trial_balance_zero(built[2]).empty


def test_assets_equal_liabilities_plus_equity_consolidated(built):
    assert controls.c03_consolidated_balance_sheet_balances(built[2]).empty


def test_assets_equal_liabilities_plus_equity_per_entity_in_eur(built):
    df = built[2].execute("SELECT entity, month, SUM(balance_eur) + MAX(c.cta_eur) AS s FROM v_translated "
                          "JOIN v_cta c USING (entity, month) GROUP BY ALL HAVING ABS(s) > 0.01").df()
    assert df.empty


def test_intercompany_is_zero_after_elimination(built):
    df = built[2].execute("SELECT c.month, c.account, c.balance_eur FROM v_consolidated_tb c JOIN dim_account a USING (account) "
                          "WHERE a.intercompany AND ABS(c.balance_eur) > 0.01").df()
    assert df.empty
    diff = built[2].execute("SELECT MAX(ABS(difference_eur)) FROM v_elimination_differences").fetchone()[0]
    assert diff <= 1.0


def test_translation_difference_recomputed_independently(built):
    assert controls.c09_cta_independent_recalculation(built[2]).empty


def test_all_close_controls_pass_on_clean_data(built):
    assert (controls.run_controls(built[2]).status == "PASS").all()


def test_reconciliation_to_published_within_tolerance(built):
    rec = reconcile.reconciliation(built[2])
    failed = rec[rec.status == "FAIL"]
    assert failed.empty, failed[["item", "period", "deviation_pct"]].to_string()


def test_every_injected_error_is_detected(built):
    res = inject_errors.run_error_injection(built[0], built[1])
    assert (res.detected == "YES").all(), res.to_string()
