"""Curated list of PUBLISHED figures (Block B and Block A calibration).

Every value was copied by hand from the source document and location given.
Units: kEUR unless stated. Signs as in the source (expenses negative).
Sources (PDF page numbers = page in the PDF file, not the printed folio):
  D25 = Vidrala, S.A. y Sociedades Dependientes - Cuentas Anuales Consolidadas 2025 (file estados_financieros_2025.pdf)
  D24 = Same, ejercicio 2024 (file estados_financieros_2024.pdf)
  H24/H25/H26 = CNMV Informe Financiero Semestral 1S2024 / 1S2025 / 1S2026 (CNMV form; location = section + field code)
  P1Q24, P9M24, P1Q25, P9M25 = Vidrala results presentations (slide numbers), dated 30-Apr-2024, 25-Oct-2024, 29-Apr-2025, 29-Oct-2025
"""
import csv, pathlib, re, unicodedata

def slug(t):
    t = unicodedata.normalize('NFKD', t).encode('ascii', 'ignore').decode()
    return re.sub(r'[^A-Za-z0-9]+', '_', t).strip('_')[:60]

R = []  # (id, use, scope, period, metric, value, unit, source, location, note)
def add(i, use, scope, period, metric, value, unit, source, loc, note=""):
    R.append((i, use, scope, period, metric, value, unit, source, loc, note))

# ---------- Consolidated P&L (D25 p195; 2023 from D24 p194, restated) ----------
pl = {
 "Ventas": (1465160, 1588267, 1427473),
 "Prestación de servicios": (2117, 2910, 721),
 "Otros ingresos": (47966, 28187, 24080),
 "Variación de existencias PT y en curso": (-1946, -65087, 54542),
 "Consumos de mercaderías, materias primas y consumibles": (-582200, -609275, -684187),
 "Gastos por retribuciones a los empleados": (-300428, -284673, -255207),
 "Gastos por amortización": (-132948, -117720, -87210),
 "Pérdidas por deterioro de activos no corrientes": (-2362, -5231, -5659),
 "Otros gastos": (-203291, -206370, -207045),
 "Resultado de explotación": (292068, 331008, 267508),
 "Ingresos financieros": (15101, 14267, 8483),
 "Gastos financieros": (-31001, -42551, -12949),
 "Participación en resultados puesta en equivalencia": (493, 494, 5607),
 "Beneficio antes de impuestos act. continuadas": (276661, 303218, 268649),
 "Gasto por impuesto sobre las ganancias": (-67320, -64968, -54813),
 "Beneficio act. continuadas": (209341, 238250, 213836),
 "Beneficio act. discontinuadas": (0, 60065, 19559),
 "Beneficio del ejercicio": (209341, 298315, 233395),
}
for k, (v25, v24, v23) in pl.items():
    add(f"PL-{slug(k)}-2025", "B", "Group", "FY2025", k, v25, "kEUR", "D25", "p195 Cuenta de PyG consolidada")
    add(f"PL-{slug(k)}-2024", "B", "Group", "FY2024", k, v24, "kEUR", "D25", "p195 Cuenta de PyG consolidada")
    add(f"PL-{slug(k)}-2023", "B", "Group", "FY2023", k, v23, "kEUR", "D24", "p194 Cuenta de PyG consolidada (2023 re-expresado)", "2023 includes Italy as continuing in original; restated per D24 nota 2(b)")

# ---------- Consolidated balance sheet (D25 p193-194; 2023 from D24 p192-193) ----------
bs = {
 "Inmovilizado material": (1135129, 1098480, 1162785),
 "Activos por derechos de uso": (46681, 43075, 44446),
 "Fondo de comercio": (258793, 258675, 275114),
 "Otros activos intangibles": (97596, 109688, 135196),
 "Otros activos financieros": (1436, 1570, 6994),
 "Inversiones método participación": (6712, 6546, 0),
 "Activos por impuestos diferidos": (47832, 32545, 57410),
 "Derivados (no corriente, activo)": (591, 3923, 10483),
 "Otros activos no corrientes": (6903, 942, 104),
 "Total activos no corrientes": (1601673, 1555444, 1692532),
 "Existencias": (252454, 249077, 336011),
 "Deudores comerciales y otras cuentas a cobrar": (315821, 342215, 354302),
 "Activos por impuesto corriente": (17487, 16345, 9123),
 "Derivados (corriente, activo)": (1157, 25567, 0),
 "Otros activos corrientes": (17288, 19430, 35453),
 "Efectivo y equivalentes": (108352, 100094, 81506),
 "Total activos corrientes": (712559, 752728, 816395),
 "Total activo": (2314232, 2308172, 2508927),
 "Capital social": (35910, 34200, 32908),
 "Otras reservas": (9150, 8892, 8579),
 "Ganancias acumuladas": (1490830, 1336128, 1244478),
 "Acciones propias": (-2097, 0, 0),
 "Otro resultado global": (-77577, -31843, -28789),
 "Dividendo a cuenta": (-43338, -37547, -32844),
 "Patrimonio neto": (1412878, 1309830, 1224332),
 "Ingresos diferidos": (41117, 8291, 9388),
 "Pasivos financieros no corrientes": (196080, 300624, 414277),
 "Derivados (no corriente, pasivo)": (6938, 0, 0),
 "Pasivos por impuestos diferidos": (140295, 136746, 129868),
 "Provisiones no corrientes": (62687, 66560, 85107),
 "Otros pasivos no corrientes": (2097, 2236, 5728),
 "Total pasivos no corrientes": (449214, 514457, 644368),
 "Pasivos financieros corrientes": (66833, 92688, 184771),
 "Derivados (corriente, pasivo)": (1235, 64, 2961),
 "Acreedores comerciales y otras cuentas a pagar": (352841, 354952, 383080),
 "Pasivos por impuesto corriente": (3298, 3883, 33929),
 "Provisiones corrientes": (1493, 1450, 3286),
 "Otros pasivos corrientes": (26440, 30848, 32200),
 "Total pasivos corrientes": (452140, 483885, 640227),
 "Total pasivo": (901354, 998342, 1284595),
 "Total patrimonio neto y pasivo": (2314232, 2308172, 2508927),
}
for k, (a, b, c) in bs.items():
    add(f"BS-{slug(k)}-2025", "B", "Group", "31/12/2025", k, a, "kEUR", "D25", "p193-194 Balance consolidado")
    add(f"BS-{slug(k)}-2024", "B", "Group", "31/12/2024", k, b, "kEUR", "D25", "p193-194 Balance consolidado")
    add(f"BS-{slug(k)}-2023", "B", "Group", "31/12/2023", k, c, "kEUR", "D24", "p192-193 Balance consolidado (2023 re-expresado)", "Includes Italy (sold July 2024)")

# ---------- Working-capital detail ----------
wc = [
 ("Clientes por ventas y prestación de servicios (bruto)", 306588, 344965, 354233, "D25 p250 nota 12 / D24 p255 nota 12"),
 ("Corrección por incobrabilidad", -9858, -11086, -9904, "D25 p250 nota 12 / D24 p255 nota 12"),
 ("Existencias brutas", 287058, 282401, 366283, "D25 p249 nota 11 / D24 p254 nota 11"),
 ("Corrección valorativa existencias", -34604, -33324, -30272, "D25 p249 nota 11 / D24 p254 nota 11"),
 ("Productos terminados y en curso (bruto)", 177584, 181000, 245235, "D25 p249 nota 11 / D24 p254 nota 11"),
 ("Acreedores comerciales", 243785, 264502, 292343, "D25 p260 nota 17 / D24 p267 nota 17"),
 ("Proveedores de inmovilizado", 12244, 19803, 14750, "D25 p260 nota 17 / D24 p267 nota 17"),
]
for k, a, b, c, loc in wc:
    for per, v in (("31/12/2025", a), ("31/12/2024", b), ("31/12/2023", c)):
        add(f"WC-{slug(k)}-{per[-4:]}", "B", "Group", per, k, v, "kEUR", "D25/D24", loc)
add("WC-confirming-2025", "B", "Group", "31/12/2025", "Saldos con confirming en acreedores comerciales", 39243, "kEUR", "D25", "p260 nota 17")
add("WC-confirming-2024", "B", "Group", "31/12/2024", "Saldos con confirming en acreedores comerciales", 27848, "kEUR", "D25", "p260 nota 17")
add("WC-PMP-ES-2025", "B-check", "Spanish companies", "FY2025", "Periodo medio de pago a proveedores (Ley 15/2010)", 43.46, "days", "D25", "p261 nota 18", "Spanish entities only; legal definition differs from DPO")
add("WC-PMP-ES-2024", "B-check", "Spanish companies", "FY2024", "Periodo medio de pago a proveedores (Ley 15/2010)", 49.95, "days", "D25", "p261 nota 18", "Spanish entities only; legal definition differs from DPO")
add("WC-factoring-2025", "B", "Group", "31/12/2025", "Cuentas a cobrar anticipadas o descontadas", 0, "kEUR", "D25", "p250 nota 12", "Stated: no receivables discounted with financial institutions at 2025 and 2024")
add("PL-compras-netas-2025", "B", "Group", "FY2025", "Compras netas materias primas y auxiliares", -587523, "kEUR", "D25", "p264 nota 23")
add("PL-compras-netas-2024", "B", "Group", "FY2024", "Compras netas materias primas y auxiliares", -587428, "kEUR", "D25", "p264 nota 23")

# ---------- Cash flow (D25 p198) ----------
cf = {
 "Efectivo neto actividades de explotación": (380287, 362516),
 "Variación existencias (CF)": (-2097, 36800),
 "Variación deudores (CF)": (25166, -15655),
 "Variación acreedores (CF)": (-2914, 3916),
 "Variación otros activos y pasivos (CF)": (-23477, -106417),
 "Efecto conversión en circulante (CF)": (4121, -3638),
 "Pagos de intereses": (-20800, -32100),
 "Cobros de intereses": (7509, 11200),
 "Pagos por impuestos sobre las ganancias": (-40757, -70100),
 "Pagos por adquisición de inmovilizado material": (-178746, -160063),
 "Pagos por adquisición de activos intangibles": (-9757, -8737),
 "Dividendos pagados": (-51833, -173938),
 "Pagos por rescate de acciones propias": (-1294, -31122),
 "Aumento neto de efectivo": (8258, 18588),
}
for k, (a, b) in cf.items():
    add(f"CF-{slug(k)}-2025", "B", "Group", "FY2025", k, a, "kEUR", "D25", "p198 Estado de flujos de efectivo consolidado")
    add(f"CF-{slug(k)}-2024", "B", "Group", "FY2024", k, b, "kEUR", "D25", "p198 Estado de flujos de efectivo consolidado")

# ---------- OCI / CTA ----------
add("OCI-CTA-2025", "B", "Group", "FY2025", "Diferencias de conversión (OCI del ejercicio)", -16284, "kEUR", "D25", "p196 Estado del resultado global; p253 nota 14(i)", "Mainly GBP depreciation vs EUR (per note)")
add("OCI-CTA-2024", "B", "Group", "FY2024", "Diferencias de conversión (OCI del ejercicio)", -22092, "kEUR", "D25", "p196 Estado del resultado global")
add("EQ-CTA-acum-2025", "B", "Group", "31/12/2025", "Diferencias de conversión acumuladas", -69864, "kEUR", "D25", "p197 Estado de cambios en el PN")
add("EQ-CTA-acum-2024", "B", "Group", "31/12/2024", "Diferencias de conversión acumuladas", -53580, "kEUR", "D25", "p197 Estado de cambios en el PN")
add("EQ-CTA-acum-2023", "B", "Group", "31/12/2023", "Diferencias de conversión acumuladas", -31488, "kEUR", "D25", "p197 Estado de cambios en el PN")

# ---------- Segment P&L (D25 p217 for 2025, p218 for 2024) ----------
seg25 = {  # Vidrala Europe, UK&I, Brasil
 "Ventas y prestación de servicios": (714913, 574097, 178267),
 "Otros ingresos": (6731, 33291, 7944),
 "Variación de existencias PT y en curso": (-6708, -825, 5587),
 "Consumos": (-258511, -230866, -92823),
 "Gastos de personal": (-118772, -163591, -18065),
 "Amortización": (-57755, -53705, -21488),
 "Deterioro activos no corrientes": (-1717, -645, 0),
 "Otros gastos": (-106581, -91162, -5548),
 "Ingresos financieros": (3294, 7235, 4572),
 "Gastos financieros": (-9781, -2313, -18907),
 "Puesta en equivalencia": (68, 425, 0),
 "Beneficio antes de impuestos": (165181, 71941, 39539),
 "Impuesto": (-35850, -19430, -12040),
 "Beneficio del ejercicio": (129331, 52511, 27499),
}
seg24 = {  # Vidrala Europe, Italia, UK&I, Brasil
 "Ventas y prestación de servicios": (742267, 17016, 632042, 199852),
 "Otros ingresos": (16349, 111, 9663, 2064),
 "Variación de existencias PT y en curso": (-39871, 3514, -25070, -3660),
 "Consumos": (-251948, -10218, -249858, -97251),
 "Gastos de personal": (-121141, -2879, -142275, -18378),
 "Amortización": (-51196, -1822, -48920, -15782),
 "Deterioro activos no corrientes": (-4666, -4, -561, 0),
 "Otros gastos": (-123481, -2965, -78728, -1196),
 "Ingresos financieros": (7710, 0, 2973, 3584),
 "Gastos financieros": (-10315, -614, -3978, -27644),
 "Puesta en equivalencia": (145, 0, 349, 0),
 "Beneficio antes de impuestos": (163853, 2139, 95637, 41589),
 "Impuesto": (-26509, -160, -25599, -12700),
}
for k, vals in seg25.items():
    for s, v in zip(("Vidrala Europe", "UK & Ireland", "Brazil"), vals):
        add(f"SEG-{slug(s)}-{slug(k)}-2025", "A-calibration", s, "FY2025", k, v, "kEUR", "D25", "p217 nota 4 segmentos")
for k, vals in seg24.items():
    for s, v in zip(("Vidrala Europe", "Italy", "UK & Ireland", "Brazil"), vals):
        add(f"SEG-{slug(s)}-{slug(k)}-2024", "A-calibration" if s != "Italy" else "context", s, "FY2024", k, v, "kEUR", "D25", "p218 nota 4 segmentos", "Italy: Jan-Feb 2024 only, then discontinued" if s == "Italy" else "")
add("SEG-UK-restructuring-2025", "B", "UK & Ireland", "FY2025", "Costes de reestructuración incluidos en el segmento", -13668, "kEUR", "D25", "p218 nota 4; p265 nota 25")
add("SEG-ES-sales-2025", "context", "Spain", "FY2025", "Ventas en España (dentro de Vidrala Europe)", 431165, "kEUR", "D25", "p218 nota 4")
add("SEG-ES-sales-2024", "context", "Spain", "FY2024", "Ventas en España (dentro de Vidrala Europe)", 439204, "kEUR", "D25", "p218 nota 4")
for s, a25, l25, c25, a24, l24, c24 in [("Vidrala Europe", 1170721, 511827, 116431, 1144646, 525930, 118702),
                                         ("UK & Ireland", 703158, 264548, 46512, 726109, 262134, 40169),
                                         ("Brazil", 433641, 124979, 22417, 430871, 210278, 20505)]:
    for per, a, l, c in (("2025", a25, l25, c25), ("2024", a24, l24, c24)):
        add(f"SEGBS-{slug(s)}-assets-{per}", "A-calibration", s, f"31/12/{per}", "Activos del segmento", a, "kEUR", "D25", "p219 nota 4")
        add(f"SEGBS-{slug(s)}-liab-{per}", "A-calibration", s, f"31/12/{per}", "Pasivos del segmento", l, "kEUR", "D25", "p219 nota 4")
        add(f"SEGBS-{slug(s)}-capex-{per}", "A-calibration", s, f"FY{per}", "Inversiones del ejercicio (capex)", c, "kEUR", "D25", "p219 nota 4")

# ---------- Segment sales / EBITDA from management report, Anexo I (EUR m; sales exclude services) ----------
for s, q424s, fy24s, q425s, fy25s, q424e, fy24e, q425e, fy25e in [
    ("Vidrala Europe", 163.7, 740.1, 150.9, 713.5, 56.6, 222.2, 56.0, 231.1),
    ("UK & Ireland", 157.9, 631.8, 137.9, 573.9, 38.6, 145.8, 32.9, 134.6),
    ("Brazil", 50.2, 199.4, 52.0, 177.8, 21.0, 81.4, 23.2, 75.4)]:
    for per, v in (("Q4 2024", q424s), ("FY2024", fy24s), ("Q4 2025", q425s), ("FY2025", fy25s)):
        add(f"MR-{slug(s)}-sales-{per}", "A-calibration", s, per, "Ventas (sin prestación de servicios)", v, "EURm", "D25", "p291 Informe de gestión, Anexo I")
    for per, v in (("Q4 2024", q424e), ("FY2024", fy24e), ("Q4 2025", q425e), ("FY2025", fy25e)):
        add(f"MR-{slug(s)}-ebitda-{per}", "A-check", s, per, "EBITDA" + (" (excl. restructuring 13.7m)" if s == "UK & Ireland" and per.endswith("2025") else ""), v, "EURm", "D25", "p291 Informe de gestión, Anexo I")
add("MR-Italy-sales-FY2024", "context", "Italy", "FY2024 (Jan-Feb)", "Ventas", 17.0, "EURm", "D25", "p291 Anexo I")
add("MR-Italy-ebitda-FY2024", "context", "Italy", "FY2024 (Jan-Feb)", "EBITDA", 4.6, "EURm", "D25", "p291 Anexo I")

# ---------- APMs (D25 management report) ----------
apm = [
 ("APM-EBITDA-2025", "FY2025", "EBITDA recurrente (APM)", 441046, "kEUR", "p293 Anexo II", "Excludes 13,668 restructuring; includes IFRS16 effect 8.3m"),
 ("APM-EBITDA-2024", "FY2024", "EBITDA (APM)", 454.0, "EURm", "p277 Cifras relevantes", ""),
 ("APM-margin-2025", "FY2025", "Margen EBITDA", 30.1, "%", "p277", ""),
 ("APM-margin-2024", "FY2024", "Margen EBITDA", 28.6, "%", "p277", ""),
 ("APM-EBIT-2025", "FY2025", "EBIT (APM, excl. restructuring)", 305.7, "EURm", "p277", ""),
 ("APM-EBIT-2024", "FY2024", "EBIT (APM)", 331.0, "EURm", "p277", ""),
 ("APM-FCF-2025", "FY2025", "Free cash flow (definición Vidrala)", 200119, "kEUR", "p293 Anexo II", "Defined as change in net debt + dividends + buybacks (+ other items)"),
 ("APM-FCF-2024", "FY2024", "Free cash flow (definición Vidrala)", 206.0, "EURm", "p277", ""),
 ("APM-ND-2025", "31/12/2025", "Deuda neta (excl. NIIF 16)", 105261, "kEUR", "p293 Anexo II", ""),
 ("APM-ND-2024", "31/12/2024", "Deuda neta (excl. NIIF 16)", 248.3, "EURm", "p277", ""),
 ("APM-IFRS16-debt-2025", "31/12/2025", "Impacto NIIF 16 en deuda", 49.3, "EURm", "p276", ""),
 ("APM-IFRS16-debt-2024", "31/12/2024", "Impacto NIIF 16 en deuda", 44.9, "EURm", "p276", ""),
 ("APM-IFRS16-ebitda-2025", "FY2025", "Impacto NIIF 16 en EBITDA", 8.3, "EURm", "p276", ""),
 ("APM-IFRS16-ebitda-2024", "FY2024", "Impacto NIIF 16 en EBITDA", 6.1, "EURm", "p276", ""),
 ("APM-org-sales-2025", "FY2025", "Variación orgánica ventas (divisa constante y perímetro comparable)", -5.4, "%", "p272", ""),
 ("APM-rep-sales-2025", "FY2025", "Variación reportada ventas", -7.8, "%", "p272", ""),
 ("APM-org-ebitda-2025", "FY2025", "Variación orgánica EBITDA", -0.1, "%", "p272", ""),
 ("APM-rep-ebitda-2025", "FY2025", "Variación reportada EBITDA", -2.8, "%", "p272", ""),
 ("APM-FX-share-sales-2025", "FY2025", "Ventas generadas en divisa extranjera (% del grupo)", 48.8, "%", "p230 nota 6", ""),
 ("APM-FX-share-ebitda-2025", "FY2025", "EBITDA generado en divisa extranjera (% del grupo)", 49.6, "%", "p230 nota 6", ""),
 ("APM-FX-sens-GBP-profit", "FY2025", "Sensibilidad beneficio a depreciación 5% GBP", -1.5, "%", "p230 nota 6", ""),
 ("APM-FX-sens-BRL-profit", "FY2025", "Sensibilidad beneficio a depreciación 5% BRL", -0.8, "%", "p230 nota 6", ""),
 ("APM-FX-sens-GBP-cash", "FY2025", "Sensibilidad cash flow a depreciación 5% GBP", -2.0, "%", "p230 nota 6", ""),
 ("APM-FX-sens-BRL-cash", "FY2025", "Sensibilidad cash flow a depreciación 5% BRL", -0.5, "%", "p230 nota 6", ""),
]
for i, per, m, v, u, loc, note in apm:
    add(i, "B", "Group", per, m, v, u, "D25", loc, note)
add("HC-avg-2025", "A-calibration", "Group", "FY2025", "Plantilla media", 4872, "persons", "D25", "p265 nota 25")
add("HC-avg-2024", "A-calibration", "Group", "FY2024", "Plantilla media", 4886, "persons", "D25", "p265 nota 25")

# ---------- Quarterly presentations (EUR m, sales exclude services; current perimeter excl. Italy) ----------
q = [  # (period, source, slide, Iberia sales, UK sales, Brazil sales, Iberia EBITDA, UK EBITDA, Brazil EBITDA)
 ("Q1 2024", "P1Q24", "slide 7", 196, 150, 56, 51, 30, 24),
 ("9M 2024", "P9M24", "slide 7", 577, 474, 149, 166, 107, 60),
 ("Q1 2025", "P1Q25", "slide 7", 188, 138, 47, 57, 29, 19),
 ("9M 2025", "P9M25", "slide 7", 563, 436, 126, 175, 102, 52),
]
for per, src, sl, a, b, c, d, e, f in q:
    for s, sv, ev in (("Vidrala Europe", a, d), ("UK & Ireland", b, e), ("Brazil", c, f)):
        add(f"PRES-{slug(s)}-sales-{per}", "A-calibration", s, per, "Ventas (gráfico, redondeado)", sv, "EURm", src, sl, "Rounded to EURm in chart; Vidrala Europe labelled 'Iberia & Rest of EU'")
        add(f"PRES-{slug(s)}-ebitda-{per}", "A-check", s, per, "EBITDA (gráfico, redondeado)", ev, "EURm", src, sl, "Rounded to EURm in chart")
for per, src, s, e, so, eo in [("Q1 2024", "P1Q24", 419.4, 109.8, 1.4, -4.7), ("9M 2024", "P9M24", 1216.4, 337.7, 0.9, 4.3),
                               ("Q1 2025", "P1Q25", 372.5, 104.6, -6.6, 1.4), ("9M 2025", "P9M25", 1124.4, 328.9, -5.1, 0.5)]:
    add(f"PRES-group-sales-{per}", "B", "Group", per, "Ventas", s, "EURm", src, "slide 3", "Q1/9M 2024 include Italy Jan-Feb" if "2024" in per else "")
    add(f"PRES-group-ebitda-{per}", "B", "Group", per, "EBITDA", e, "EURm", src, "slide 3")
    add(f"PRES-group-org-sales-{per}", "B", "Group", per, "Variación ventas a divisa constante y perímetro comparable", so, "%", src, "slide 3")
    add(f"PRES-group-org-ebitda-{per}", "B", "Group", per, "Variación EBITDA a divisa constante y perímetro comparable", eo, "%", src, "slide 3")
for per, src, gbp, brl in [("Q1 2024", "P1Q24", 0.856, 5.373), ("9M 2024", "P9M24", 0.851, 5.671), ("Q1 2025", "P1Q25", 0.836, 6.150), ("9M 2025", "P9M25", 0.851, 6.303)]:
    add(f"FX-vid-GBP-{per}", "B-check", "Group", per, "Tipo medio EUR/GBP usado por Vidrala", gbp, "GBP per EUR", src, "slide 7 footnote")
    add(f"FX-vid-BRL-{per}", "B-check", "Group", per, "Tipo medio EUR/BRL usado por Vidrala", brl, "BRL per EUR", src, "slide 7 footnote")

# ---------- CNMV half-year reports (kEUR; segment revenue includes services) ----------
for per, src, ib, uk, br, it, tot, note in [
    ("H1 2024", "H24", 399985, 311691, 102371, 17016, 831063, ""),
    ("H1 2025", "H25", 383424, 280703, 87013, None, 751140, ""),
    ("H1 2026", "H26", 364389, 249756, 140890, None, 755035, "South America segment in H1 2026 includes Chile (Cristalerías Toro) -> perimeter change; Portugal plants hit by storm Kristin early 2026 (D25 p269)")]:
    for s, v in (("Vidrala Europe", ib), ("UK & Ireland", uk), ("Brazil" if per != "H1 2026" else "South America (Brazil + Chile)", br), ("Italy", it)):
        if v is None: continue
        add(f"CNMV-{slug(s)}-rev-{per}", "A-calibration" if per != "H1 2026" else "B-check", s, per, "Ingresos ordinarios del segmento", v, "kEUR", src, "Sección IV.11 Información segmentada (casillas 2221-2224)", note)
    add(f"CNMV-group-rev-{per}", "A-calibration" if per != "H1 2026" else "B-check", "Group", per, "Importe neto de la cifra de negocios consolidado", tot, "kEUR", src, "Sección IV.11 casilla 2235 / PyG casilla 1205", note)
add("CNMV-group-rev-H1 2023", "context", "Group", "H1 2023", "Importe neto de la cifra de negocios consolidado", 737408, "kEUR", "H24", "casilla 1205 periodo anterior", "Old perimeter (incl. Italy, excl. Vidroporto)")
add("CNMV-HC-H1 2026", "context", "Group", "H1 2026", "Plantilla media consolidada", 5318, "persons", "H26", "Sección IV.12 casilla 2295")
add("CNMV-net-H1 2025-orig", "B-check", "Group", "H1 2025", "Resultado consolidado del periodo (informe 1S2025)", 107842, "kEUR", "H25", "casilla 1288", "In the H1 2026 report the H1 2025 comparative is split as 141,311 continuing and -33,469 discontinued (casillas 1280/1285); the form does not explain the split")

# ---------- Subsequent events / perimeter (qualitative, numeric where given) ----------
add("EV-Chile-EV", "context", "Chile", "agreed 11/12/2025", "Valor empresa Cristalerías Toro (aprox.)", 77, "EURm", "D25", "p269 nota 30", "Closing expected 'in the coming weeks'; outside the FY2024-FY2025 perimeter")
add("EV-Kristin", "context", "Vidrala Europe", "early 2026", "Impacto económico preliminar tormenta Kristin (rango bajo)", 10, "EURm", "D25", "p269 nota 30", "Preliminary estimate 10-15 EURm")

# ---------- Added for Block B (Dec-2026): sales/EBITDA bridge, full cash-flow statement, FCF reconciliation ----------
for m, v, loc in [("Ventas 2024 proforma (perímetro comparable)", 1571.3, "p274 gráfico"), ("Puente ventas: cambio de perímetro", -1.1, "p274 gráfico"),
                  ("Puente ventas: variación orgánica", -5.4, "p274 gráfico"), ("Puente ventas: efecto divisa", -1.4, "p274 gráfico"),
                  ("EBITDA 2024 proforma (perímetro comparable)", 449.4, "p275 gráfico"), ("Puente EBITDA: cambio de perímetro", -1.0, "p275 gráfico"),
                  ("Puente EBITDA: variación orgánica", -0.1, "p275 gráfico"), ("Puente EBITDA: efecto divisa", -1.8, "p275 gráfico")]:
    add(f"BRIDGE-{slug(m)}", "B", "Group", "FY2025 vs FY2024", m, v, "EURm" if "proforma" in m else "%", "D25", loc)
cf_more = {
 "Pérdidas (reversiones) deterioro deudores (CF)": (-1228, 1182), "Pérdidas (reversiones) deterioro existencias (CF)": (1280, 3052),
 "Diferencias de cambio (CF)": (0, 2245), "Variaciones de provisiones (CF)": (3829, 20024), "Imputación de subvenciones (CF)": (-3453, -266),
 "Ingresos financieros (CF ajuste)": (-9864, -14267), "Gastos financieros (CF ajuste)": (31001, 40306),
 "Adquisición de sociedades puesta en equivalencia": (0, -6000), "Flujos por pérdida de control de dependientes": (0, 230000),
 "Otros efectos enajenación": (0, 11668), "Efectivo neto actividades de inversión": (-188503, 66868),
 "Cobros deudas con entidades de crédito": (2626, 229495), "Cobros otras deudas": (219500, 0),
 "Pagos deudas con entidades de crédito": (-125259, -201931), "Pagos otras deudas": (-227266, -233300),
 "Efectivo neto actividades de financiación": (-183526, -410796),
}
for k, (a, b) in cf_more.items():
    add(f"CF-{slug(k)}-2025", "B", "Group", "FY2025", k, a, "kEUR", "D25", "p198 Estado de flujos de efectivo consolidado")
    add(f"CF-{slug(k)}-2024", "B", "Group", "FY2024", k, b, "kEUR", "D25", "p198 Estado de flujos de efectivo consolidado")
for m, v in [("FCF rec: diferencia de deuda neta", 138657), ("FCF rec: dividendos pagados", 51833), ("FCF rec: prima asistencia JGA", 1491),
             ("FCF rec: efecto divisa sobre la deuda", 2447), ("FCF rec: compra acciones propias", 1294), ("FCF rec: diferencia impacto NIIF 16", 4397)]:
    add(f"FCFREC-{slug(m)}-2025", "B", "Group", "FY2025", m, v, "kEUR", "D25", "p293 Anexo II")

out = pathlib.Path(__file__).with_name("anchor_figures.csv")
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["id", "use", "scope", "period", "metric", "value", "unit", "source", "location", "note"])
    w.writerows(R)
ids = [r[0] for r in R]
assert len(ids) == len(set(ids)), "duplicate ids"
print(f"{len(R)} figures written to {out}")
