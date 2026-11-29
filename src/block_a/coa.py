"""Group chart of accounts: local PGC code -> IFRS presentation line (as in Vidrala's consolidated statements).

translation: 'close' = closing rate, 'hist' = historical rate, 'avg' = monthly average rate.
"""
import pandas as pd

COA = [
 # code, name, PGC code, PGC name, IFRS line, statement, translation, intercompany
 ("2040", "Goodwill (pushed down)", "204", "Fondo de comercio", "Fondo de comercio", "BS", "close", False),
 ("2130", "Property, plant & equipment (gross)", "213", "Maquinaria", "Inmovilizado material", "BS", "close", False),
 ("2813", "Accumulated depreciation & impairment", "2813", "Amortización acumulada de maquinaria", "Inmovilizado material", "BS", "close", False),
 ("2403", "Investments in group companies", "2403", "Participaciones a largo plazo en empresas del grupo", "Inversiones en empresas del grupo", "BS", "hist", True),
 ("3100", "Raw materials", "310", "Materias primas", "Existencias", "BS", "close", False),
 ("3500", "Finished goods", "350", "Productos terminados", "Existencias", "BS", "close", False),
 ("4300", "Trade receivables", "430", "Clientes", "Deudores comerciales y otras cuentas a cobrar", "BS", "close", False),
 ("4330", "Receivables from group companies", "433", "Clientes, empresas del grupo", "Deudores comerciales y otras cuentas a cobrar", "BS", "close", True),
 ("4900", "Allowance for doubtful receivables", "490", "Deterioro de valor de créditos por operaciones comerciales", "Deudores comerciales y otras cuentas a cobrar", "BS", "close", False),
 ("5720", "Bank accounts", "572", "Bancos e instituciones de crédito c/c vista", "Efectivo y equivalentes", "BS", "close", False),
 ("1000", "Share capital", "100", "Capital social", "Capital social", "BS", "hist", False),
 ("1130", "Reserves", "113", "Reservas voluntarias", "Ganancias acumuladas", "BS", "hist", False),
 ("1350", "Translation differences (consolidation only)", "135", "Diferencias de conversión", "Otro resultado global", "BS", "none", False),
 ("1400", "Non-current provisions", "14", "Provisiones", "Provisiones no corrientes", "BS", "close", False),
 ("1700", "Bank borrowings", "170", "Deudas a largo plazo con entidades de crédito", "Pasivos financieros no corrientes", "BS", "close", False),
 ("5201", "Revolving credit facility", "5201", "Deudas a corto plazo por crédito dispuesto", "Pasivos financieros corrientes", "BS", "close", False),
 ("5290", "Current provisions", "529", "Provisiones a corto plazo", "Provisiones corrientes", "BS", "close", False),
 ("4000", "Trade payables", "400", "Proveedores", "Acreedores comerciales y otras cuentas a pagar", "BS", "close", False),
 ("4009", "Invoices pending receipt (accruals)", "4009", "Proveedores, facturas pendientes de recibir o formalizar", "Acreedores comerciales y otras cuentas a pagar", "BS", "close", False),
 ("4030", "Payables to group companies", "403", "Proveedores, empresas del grupo", "Acreedores comerciales y otras cuentas a pagar", "BS", "close", True),
 ("5230", "Fixed-asset suppliers", "523", "Proveedores de inmovilizado a corto plazo", "Acreedores comerciales y otras cuentas a pagar", "BS", "close", False),
 ("4650", "Salaries payable", "465", "Remuneraciones pendientes de pago", "Acreedores comerciales y otras cuentas a pagar", "BS", "close", False),
 ("4760", "Social security payable", "476", "Organismos de la Seguridad Social, acreedores", "Acreedores comerciales y otras cuentas a pagar", "BS", "close", False),
 ("4752", "Income tax payable", "4752", "Hacienda Pública, acreedora por impuesto sobre sociedades", "Pasivos por impuesto corriente", "BS", "close", False),
 ("7000", "Sales of goods", "700", "Ventas de mercaderías / productos", "Ventas", "PL", "avg", False),
 ("7050", "Services to group companies (management fees)", "705", "Prestaciones de servicios", "Prestación de servicios", "PL", "avg", True),
 ("7590", "Other operating income", "759", "Ingresos por servicios diversos", "Otros ingresos", "PL", "avg", False),
 ("7120", "Change in finished-goods inventories", "712", "Variación de existencias de productos terminados", "Variación de existencias PT y en curso", "PL", "avg", False),
 ("6010", "Purchases of raw materials and energy", "601", "Compras de materias primas", "Consumos de mercaderías, materias primas y consumibles", "PL", "avg", False),
 ("6110", "Change in raw-material inventories", "611", "Variación de existencias de materias primas", "Consumos de mercaderías, materias primas y consumibles", "PL", "avg", False),
 ("6400", "Wages and salaries", "640", "Sueldos y salarios", "Gastos por retribuciones a los empleados", "PL", "avg", False),
 ("6410", "Severance and restructuring", "641", "Indemnizaciones", "Gastos por retribuciones a los empleados", "PL", "avg", False),
 ("6420", "Social security", "642", "Seguridad Social a cargo de la empresa", "Gastos por retribuciones a los empleados", "PL", "avg", False),
 ("6810", "Depreciation and amortisation", "681", "Amortización del inmovilizado material", "Gastos por amortización", "PL", "avg", False),
 ("6910", "Impairment of non-current assets", "691", "Pérdidas por deterioro del inmovilizado material", "Pérdidas por deterioro de activos no corrientes", "PL", "avg", False),
 ("6240", "Transport", "624", "Transportes", "Otros gastos", "PL", "avg", False),
 ("6220", "Repairs and maintenance", "622", "Reparaciones y conservación", "Otros gastos", "PL", "avg", False),
 ("6290", "Other external services", "629", "Otros servicios", "Otros gastos", "PL", "avg", False),
 ("6230", "Management fees from group companies", "623", "Servicios de profesionales independientes", "Otros gastos", "PL", "avg", True),
 ("6940", "Impairment of trade receivables", "694", "Pérdidas por deterioro de créditos por operaciones comerciales", "Otros gastos", "PL", "avg", False),
 ("7690", "Finance income", "769", "Otros ingresos financieros", "Ingresos financieros", "PL", "avg", False),
 ("7680", "Exchange gains", "768", "Diferencias positivas de cambio", "Ingresos financieros", "PL", "avg", False),
 ("6620", "Interest expense", "662", "Intereses de deudas", "Gastos financieros", "PL", "avg", False),
 ("6680", "Exchange losses", "668", "Diferencias negativas de cambio", "Gastos financieros", "PL", "avg", False),
 ("6300", "Income tax expense", "630", "Impuesto sobre beneficios", "Gasto por impuesto sobre las ganancias", "PL", "avg", False),
]


def chart_of_accounts() -> pd.DataFrame:
    return pd.DataFrame(COA, columns=["account", "account_name", "pgc_code", "pgc_name", "ifrs_line",
                                      "statement", "translation", "intercompany"])
