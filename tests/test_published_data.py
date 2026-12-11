"""Integrity tests on the hand-extracted published figures (Block B).

If a value was mistyped when copying it from the PDF, one of these
accounting identities breaks. Tolerances: TOLERANCES.md section 4.
"""
import pathlib
import pandas as pd
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
A = pd.read_csv(ROOT / "data/published/anchor_figures.csv")


def v(metric, period, scope="Group", source=None):
    q = A[(A.metric == metric) & (A.period == period) & (A.scope == scope)]
    if source:
        q = q[q.source == source]
    assert len(q) == 1, f"{metric} {period} {scope}: {len(q)} rows"
    return float(q.value.iloc[0])


PL_LINES = ["Ventas", "Prestación de servicios", "Otros ingresos", "Variación de existencias PT y en curso",
            "Consumos de mercaderías, materias primas y consumibles", "Gastos por retribuciones a los empleados",
            "Gastos por amortización", "Pérdidas por deterioro de activos no corrientes", "Otros gastos"]


@pytest.mark.parametrize("fy", ["FY2023", "FY2024", "FY2025"])
def test_income_statement_adds_up(fy):
    op = sum(v(m, fy) for m in PL_LINES)
    assert op == v("Resultado de explotación", fy)
    pbt = op + v("Ingresos financieros", fy) + v("Gastos financieros", fy) + v("Participación en resultados puesta en equivalencia", fy)
    assert pbt == v("Beneficio antes de impuestos act. continuadas", fy)
    assert pbt + v("Gasto por impuesto sobre las ganancias", fy) == v("Beneficio act. continuadas", fy)
    assert v("Beneficio act. continuadas", fy) + v("Beneficio act. discontinuadas", fy) == v("Beneficio del ejercicio", fy)


NCA = ["Inmovilizado material", "Activos por derechos de uso", "Fondo de comercio", "Otros activos intangibles",
       "Otros activos financieros", "Inversiones método participación", "Activos por impuestos diferidos",
       "Derivados (no corriente, activo)", "Otros activos no corrientes"]
CA = ["Existencias", "Deudores comerciales y otras cuentas a cobrar", "Activos por impuesto corriente",
      "Derivados (corriente, activo)", "Otros activos corrientes", "Efectivo y equivalentes"]
EQ = ["Capital social", "Otras reservas", "Ganancias acumuladas", "Acciones propias", "Otro resultado global", "Dividendo a cuenta"]
NCL = ["Ingresos diferidos", "Pasivos financieros no corrientes", "Derivados (no corriente, pasivo)",
       "Pasivos por impuestos diferidos", "Provisiones no corrientes", "Otros pasivos no corrientes"]
CL = ["Pasivos financieros corrientes", "Derivados (corriente, pasivo)", "Acreedores comerciales y otras cuentas a pagar",
      "Pasivos por impuesto corriente", "Provisiones corrientes", "Otros pasivos corrientes"]


@pytest.mark.parametrize("d", ["31/12/2023", "31/12/2024", "31/12/2025"])
def test_balance_sheet_balances(d):
    assert sum(v(m, d) for m in NCA) == v("Total activos no corrientes", d)
    assert sum(v(m, d) for m in CA) == v("Total activos corrientes", d)
    assert v("Total activos no corrientes", d) + v("Total activos corrientes", d) == v("Total activo", d)
    assert sum(v(m, d) for m in EQ) == v("Patrimonio neto", d)
    assert sum(v(m, d) for m in NCL) == v("Total pasivos no corrientes", d)
    assert sum(v(m, d) for m in CL) == v("Total pasivos corrientes", d)
    assert v("Total pasivos no corrientes", d) + v("Total pasivos corrientes", d) == v("Total pasivo", d)
    assert v("Total activo", d) == v("Patrimonio neto", d) + v("Total pasivo", d) == v("Total patrimonio neto y pasivo", d)


SEG_TO_GROUP = {"Ventas y prestación de servicios": ["Ventas", "Prestación de servicios"],
                "Otros ingresos": ["Otros ingresos"], "Consumos": ["Consumos de mercaderías, materias primas y consumibles"],
                "Gastos de personal": ["Gastos por retribuciones a los empleados"], "Amortización": ["Gastos por amortización"],
                "Otros gastos": ["Otros gastos"], "Beneficio antes de impuestos": ["Beneficio antes de impuestos act. continuadas"]}


@pytest.mark.parametrize("fy,segs", [("FY2025", ["Vidrala Europe", "UK & Ireland", "Brazil"]),
                                     ("FY2024", ["Vidrala Europe", "Italy", "UK & Ireland", "Brazil"])])
def test_segments_add_up_to_group(fy, segs):
    for seg_metric, group_metrics in SEG_TO_GROUP.items():
        assert sum(v(seg_metric, fy, s) for s in segs) == sum(v(m, fy) for m in group_metrics), seg_metric


def segment_ebitda(fy, s):
    return sum(v(m, fy, s) for m in ["Ventas y prestación de servicios", "Otros ingresos", "Variación de existencias PT y en curso",
                                     "Consumos", "Gastos de personal", "Otros gastos"])


@pytest.mark.parametrize("fy", ["FY2024", "FY2025"])
@pytest.mark.parametrize("s", ["Vidrala Europe", "UK & Ireland", "Brazil"])
def test_segment_ebitda_recomputed_matches_management_report(fy, s):
    """EBITDA rebuilt from the audited segment note vs EBITDA in the management report (EURm, 1 decimal)."""
    e = segment_ebitda(fy, s)
    if s == "UK & Ireland" and fy == "FY2025":
        e -= v("Costes de reestructuración incluidos en el segmento", fy, s)  # reported EBITDA excludes it
        reported = v("EBITDA (excl. restructuring 13.7m)", fy, s)
    else:
        reported = v("EBITDA", fy, s)
    assert abs(e / 1000 - reported) <= 0.05 + 1e-9, (e / 1000, reported)


def test_group_ebitda_apm_reconciliation_2025():
    fy = "FY2025"
    e = (v("Beneficio antes de impuestos act. continuadas", fy) - v("Gastos por amortización", fy) - v("Ingresos financieros", fy)
         - v("Gastos financieros", fy) - v("Pérdidas por deterioro de activos no corrientes", fy)
         - v("Participación en resultados puesta en equivalencia", fy) + 13668)
    assert e == v("EBITDA recurrente (APM)", fy)


def test_net_debt_apm_2025():
    d = "31/12/2025"
    nd = v("Pasivos financieros no corrientes", d) + v("Pasivos financieros corrientes", d) - v("Efectivo y equivalentes", d) - 49300
    assert nd == v("Deuda neta (excl. NIIF 16)", d)


@pytest.mark.parametrize("year", ["2024", "2025"])
@pytest.mark.parametrize("s", ["Vidrala Europe", "UK & Ireland", "Brazil"])
def test_q4_derived_from_9m_matches_reported_q4(year, s):
    """FY (annual report) - 9M (presentation) vs Q4 (annual report). Chart figures are rounded to EURm -> tolerance 1.0."""
    q4 = v("Ventas (sin prestación de servicios)", f"FY{year}", s) - v("Ventas (gráfico, redondeado)", f"9M {year}", s)
    assert abs(q4 - v("Ventas (sin prestación de servicios)", f"Q4 {year}", s)) <= 1.0


def test_translation_reserve_rollforward():
    assert v("Diferencias de conversión acumuladas", "31/12/2024") + v("Diferencias de conversión (OCI del ejercicio)", "FY2025") \
        == v("Diferencias de conversión acumuladas", "31/12/2025")
    assert v("Diferencias de conversión acumuladas", "31/12/2023") + v("Diferencias de conversión (OCI del ejercicio)", "FY2024") \
        == v("Diferencias de conversión acumuladas", "31/12/2024")


def test_cash_rollforward():
    assert v("Efectivo y equivalentes", "31/12/2024") + v("Aumento neto de efectivo", "FY2025") == v("Efectivo y equivalentes", "31/12/2025")
    assert v("Efectivo y equivalentes", "31/12/2023") + v("Aumento neto de efectivo", "FY2024") == v("Efectivo y equivalentes", "31/12/2024")


def test_inventory_note_ties_to_balance_sheet():
    for d in ["31/12/2023", "31/12/2024", "31/12/2025"]:
        assert v("Existencias brutas", d) + v("Corrección valorativa existencias", d) == v("Existencias", d)


def test_cash_flow_statement_adds_up():
    for fy in ["FY2024", "FY2025"]:
        inv = sum(v(m, fy) for m in ["Pagos por adquisición de inmovilizado material", "Pagos por adquisición de activos intangibles",
                                     "Adquisición de sociedades puesta en equivalencia", "Flujos por pérdida de control de dependientes",
                                     "Otros efectos enajenación"])
        assert inv == v("Efectivo neto actividades de inversión", fy)
        fin = sum(v(m, fy) for m in ["Cobros deudas con entidades de crédito", "Cobros otras deudas", "Pagos por rescate de acciones propias",
                                     "Pagos deudas con entidades de crédito", "Pagos otras deudas", "Dividendos pagados"])
        assert fin == v("Efectivo neto actividades de financiación", fy)
        assert v("Efectivo neto actividades de explotación", fy) + inv + fin == v("Aumento neto de efectivo", fy)


def test_vidrala_fcf_reconciliation_2025():
    parts = ["FCF rec: diferencia de deuda neta", "FCF rec: dividendos pagados", "FCF rec: prima asistencia JGA",
             "FCF rec: efecto divisa sobre la deuda", "FCF rec: compra acciones propias", "FCF rec: diferencia impacto NIIF 16"]
    assert sum(v(m, "FY2025") for m in parts) == v("Free cash flow (definición Vidrala)", "FY2025")
    # Vidrala's "difference in net debt" is measured INCLUDING lease liabilities (IFRS 16); the change in the
    # lease liability is then added back as a separate line ("Diferencia impacto NIIF 16")
    nd = lambda d: v("Pasivos financieros no corrientes", d) + v("Pasivos financieros corrientes", d) - v("Efectivo y equivalentes", d)
    assert nd("31/12/2024") - nd("31/12/2025") == v("FCF rec: diferencia de deuda neta", "FY2025")


def test_sales_bridge_2025():
    base = v("Ventas 2024 proforma (perímetro comparable)", "FY2025 vs FY2024")
    assert base == pytest.approx(v("Ventas", "FY2024") / 1000 - 17.0, abs=0.1)  # 2024 less Italy (17.0m)
    implied = base * (1 + (v("Puente ventas: variación orgánica", "FY2025 vs FY2024") + v("Puente ventas: efecto divisa", "FY2025 vs FY2024")) / 100)
    assert implied == pytest.approx(v("Ventas", "FY2025") / 1000, rel=0.002)
