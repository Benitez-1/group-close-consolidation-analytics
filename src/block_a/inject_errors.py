"""Inject deliberate errors into a copy of the journal and check which close controls detect them."""
import pathlib
import tempfile
import pandas as pd

from .database import build_database
from .controls import run_controls

ERRORS = {
    "E1": "Unbalanced journal entry (expense line of a supplier invoice +1,000 without its credit)",
    "E2": "Intercompany fee booked by the parent but not by the UK subsidiary (Jun-2025)",
    "E3": "Cut-off: sales invoice delivered on 3-Jan-2025 posted on 31-Dec-2024",
    "E4": "Duplicate supplier invoice posted twice",
    "E5": "Month-end accrual not reversed the following month (Mar-2025)",
}


def inject(journal: pd.DataFrame, code: str) -> pd.DataFrame:
    j = journal.copy()
    if code == "E1":
        doc = j[(j.doc_type == "SUPPLIER_INVOICE") & (j.posting_date.dt.strftime("%Y-%m") == "2025-03")].entry_id.iloc[0]
        idx = j[(j.entry_id == doc) & (j.account != "4000")].index[0]
        j.loc[idx, "amount_lc_cents"] += 100_000
    elif code == "E2":
        fid = "IC-FEE-UK01-2025-06"
        drop = (j.entity == "UK01") & j.doc_id.isin([fid, f"{fid}-FX", f"{fid}-SETTLE"])
        drop |= (j.entity == "EU01") & (j.doc_id == f"{fid}-SETTLE")  # never paid, because never booked
        j = j[~drop]
    elif code == "E3":
        inv = j[(j.doc_type == "SALES_INVOICE") & (j.posting_date.dt.strftime("%Y-%m-%d") >= "2025-01-02")
                & (j.posting_date.dt.strftime("%Y-%m-%d") <= "2025-01-06")].entry_id.iloc[0]
        j.loc[j.entry_id == inv, "posting_date"] = pd.Timestamp("2024-12-31")
    elif code == "E4":
        doc = j[(j.doc_type == "SUPPLIER_INVOICE") & (j.posting_date.dt.strftime("%Y-%m") == "2025-05")].entry_id.iloc[0]
        dup = j[j.entry_id == doc].copy()
        dup["entry_id"] = doc + "-DUP"
        j = pd.concat([j, dup], ignore_index=True)
    elif code == "E5":
        acr = j[(j.doc_type == "ACCRUAL") & (j.posting_date.dt.strftime("%Y-%m") == "2025-03")].doc_id.iloc[0]
        j = j[j.doc_id != acr.replace("-ACR", "-REV")]
    return j


def run_error_injection(journal: pd.DataFrame, info: dict) -> pd.DataFrame:
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        for code, desc in ERRORS.items():
            con = build_database(inject(journal, code), info, pathlib.Path(tmp) / f"{code}.duckdb")
            res = run_controls(con)
            con.close()
            failed = res[res.status == "FAIL"]
            rows.append({"error": code, "description": desc,
                         "detected": "YES" if len(failed) else "NO",
                         "detected_by": ", ".join(f"{r.control} ({r.exceptions})" for r in failed.itertuples()) or "-",
                         "trial_balance_alone_detects": "YES" if "C02" in set(failed.control) else "NO"})
    return pd.DataFrame(rows)
