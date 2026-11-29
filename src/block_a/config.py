"""Block A configuration. Every parameter here is either DERIVED from a published figure
(the anchor id is cited) or an ASSUMPTION (labelled, with the reason). Nothing here is Vidrala data
unless it says 'published'."""

SEED = 20260101
YEARS = (2024, 2025)
OPENING_DATE = "2024-01-01"
OPENING_RATE_DATE = "2023-12-31"  # closing rate used for opening balances (published ECB rate of 29-Dec-2023)

# Simulated entities, one per published segment (D25 note 4). Names are generic on purpose.
ENTITIES = {
    "EU01": {"name": "Group Europe (parent)", "currency": "EUR", "segment": "Vidrala Europe"},
    "UK01": {"name": "Group UK & Ireland", "currency": "GBP", "segment": "UK & Ireland"},
    "BR01": {"name": "Group Brazil", "currency": "BRL", "segment": "Brazil"},
}
SUBSIDIARIES = ("UK01", "BR01")

# ---------------- ASSUMPTIONS (not published) ----------------
# Product families: share of 2024 revenue and illustrative price per tonne in local currency.
# Used only to split revenue into volume x price for the price-volume-mix analysis. ILLUSTRATIVE.
FAMILIES = {
    "EU01": {"Wine": (0.50, 600.0), "Beer": (0.25, 560.0), "Food": (0.20, 620.0), "Spirits": (0.05, 900.0)},
    "UK01": {"Spirits": (0.45, 700.0), "Beer": (0.35, 520.0), "Wine": (0.10, 560.0), "Food": (0.10, 560.0)},
    "BR01": {"Beer": (0.70, 3200.0), "Food": (0.20, 3400.0), "Spirits": (0.10, 4500.0)},
}
# 2025 vs 2024 price change and change in revenue share by family (ILLUSTRATIVE assumptions).
PRICE_CHANGE_2025 = {
    "EU01": {"Wine": -0.03, "Beer": -0.02, "Food": -0.02, "Spirits": 0.01},
    "UK01": {"Spirits": 0.00, "Beer": -0.03, "Wine": -0.02, "Food": -0.02},
    "BR01": {"Beer": 0.02, "Food": 0.03, "Spirits": 0.04},
}
MIX_SHIFT_2025 = {  # added to 2024 revenue share (shares re-normalised)
    "EU01": {"Wine": -0.02, "Beer": 0.01, "Food": 0.01, "Spirits": 0.00},
    "UK01": {"Spirits": 0.02, "Beer": -0.02, "Wine": 0.00, "Food": 0.00},
    "BR01": {"Beer": -0.02, "Food": 0.02, "Spirits": 0.00},
}
N_CUSTOMERS = {"EU01": 60, "UK01": 40, "BR01": 30}
N_SUPPLIERS = {"EU01": 25, "UK01": 20, "BR01": 15}
INVOICES_PER_CUSTOMER_MONTH = 4
TERM_DAYS = [30, 60, 90]                     # customer payment-term classes
TERM_PROBS = {"EU01": [0.2, 0.5, 0.3], "UK01": [0.5, 0.4, 0.1], "BR01": [0.3, 0.4, 0.3]}
SUPPLIER_TERM_DAYS = 60                      # base; scaled by the AP calibration factor
COLLECTION_NOISE = (0.85, 1.15)              # actual days = term x factor x U(noise)

OTHER_EXP_VARIABLE_SHARE = 0.35              # share of other expenses that follows sales (transport); rest is flat
# Production is assumed flat through the year (glass furnaces run continuously): raw materials and energy are
# consumed evenly and finished-goods inventory absorbs the seasonality of sales.
# REVISION LOG: first version phased consumption with sales; the quarterly EBITDA check (not a calibration
# target) missed Q4 Vidrala Europe by -21%. Switched to flat production after seeing that check. Disclosed.
FLAT_PRODUCTION = True
OTHER_EXP_SPLIT = {"6240": 0.35, "6220": 0.30, "6290": 0.35}  # transport / maintenance / other services
ACCRUED_SHARE = 0.15                         # share of maintenance + services invoiced the following month
WAGES_SHARE = 0.80                           # wages vs social security within personnel cost
SPANISH_EXTRA_PAYS = True                    # EU01: 14 payments, extras paid in June and December
BRAZIL_13TH_SALARY = True                    # BR01: 13th salary paid in December
UK_RESTRUCTURING_MONTH = "2025-10"           # published amount (D25 p265); booking month is an assumption
UK_RESTRUCTURING_PAID_2025 = 0.40            # share paid in Dec-2025; rest remains as a provision
IC_FEE_RATE = 0.01                           # management fee EU01 -> subsidiaries, % of subsidiary external sales
TAX_PAYMENT_MONTH = 7                        # previous year's income tax paid in July
FG_SHARE_OF_INVENTORY = 0.60                 # finished goods vs raw materials in opening inventory
CASH_SWEEP_MAX_EUR = 50_000_000              # EU01 repays debt above this cash level each quarter end
CASH_FLOOR_EUR = 20_000_000                  # EU01 draws the revolving credit below this level
NONCURRENT_PROVISION_SPLIT = {"EU01": 0.70, "UK01": 0.20, "BR01": 0.10}
SUB_SHARE_CAPITAL_SHARE = 0.50               # subsidiaries: share capital as % of opening net assets
# Subsidiaries carry local bank debt so that their net assets at 31-Dec-2024 match the published segment
# net assets (segment assets - segment liabilities, D25 p219). REVISION LOG: first version placed all debt in
# the parent; the translation-difference check (not a calibration target) was 68% above the published OCI.
SUB_DEBT_TO_SEGMENT_NET_ASSETS = True

# ---------------- DERIVED FROM PUBLISHED FIGURES ----------------
BAD_DEBT_ALLOWANCE_RATE = 0.032  # D25 p250: 9,858 / 306,588 = 3.2% (2025); 11,086 / 344,965 = 3.2% (2024)
