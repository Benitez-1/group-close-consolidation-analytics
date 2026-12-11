"""Block B: recalculations vs figures reported by Vidrala (TOLERANCES.md section 4: within the rounding unit of the source)."""
import pytest
from src.block_b import analysis as B


def test_constant_currency_and_fx_effect_match_vidrala_bridge():
    g = B.fx_effect().set_index("segment").loc["Group (continuing, excl. Italy)"]
    assert g.constant_currency_change_pct == pytest.approx(B.p("Puente ventas: variación orgánica", "FY2025 vs FY2024"), abs=0.05)
    assert g.fx_effect_pct_of_2024 == pytest.approx(B.p("Puente ventas: efecto divisa", "FY2025 vs FY2024"), abs=0.05)


def test_segment_sales_add_up_to_proforma_base():
    assert B.fx_effect().set_index("segment").loc["Group (continuing, excl. Italy)", "sales_2024"] == \
        pytest.approx(B.p("Ventas 2024 proforma (perímetro comparable)", "FY2025 vs FY2024") / 1e6, abs=0.05)


def test_group_ebitda_margin_matches_reported():
    sp = B.segment_performance().set_index("segment").loc["Group (continuing, excl. Italy)"]
    assert sp.margin_2025_pct == pytest.approx(B.p("Margen EBITDA", "FY2025"), abs=0.05)


def test_margin_bridge_adds_up():
    mb = B.margin_bridge()
    for scope, g in mb.groupby("scope"):
        lines = g[g.line != "EBITDA margin"].margin_impact_pp.sum()
        assert lines == pytest.approx(g[g.line == "EBITDA margin"].margin_impact_pp.iloc[0], abs=0.05)


def test_fcf_bridge_ties_to_cash_flow_statement():
    df = B.fcf_bridge_2025().set_index("step")  # the function itself asserts OCF = published OCF
    parts = ["EBITDA (statutory)", "Other non-cash items and reconciling differences", "Change in working capital",
             "Income tax paid", "Capex (PP&E + intangibles)", "Net interest paid"]
    assert df.loc[parts, "eurm"].sum() == pytest.approx(df.loc["Free cash flow after interest (cash-flow-statement build)", "eurm"], abs=0.2)


def test_leverage_matches_reported_multiple():
    cl = B.capex_and_leverage()
    assert round(cl[(cl.year == 2025) & (cl.scope == "Group")].net_debt_to_ebitda.iloc[0], 1) == 0.2
