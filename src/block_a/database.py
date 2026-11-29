"""Load the simulated journal and master data into DuckDB and create the SQL model (sql/model.sql)."""
import pathlib
import duckdb
import pandas as pd

from . import config as C
from .coa import chart_of_accounts
from . import targets as T

ROOT = pathlib.Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "output" / "block_a.duckdb"


def build_database(journal: pd.DataFrame, info: dict, path: pathlib.Path = DB_PATH) -> duckdb.DuckDBPyConnection:
    path.parent.mkdir(exist_ok=True)
    if path.exists():
        path.unlink()
    con = duckdb.connect(str(path))
    fxm, _ = T.fx_tables()
    ent = pd.DataFrame([{"entity": e, **m} for e, m in C.ENTITIES.items()])
    coa = chart_of_accounts()
    elim_acc = pd.DataFrame([{"account": "ELIM_DIFF", "account_name": "Elimination differences", "pgc_code": "-",
                              "pgc_name": "-", "ifrs_line": "Gastos financieros", "statement": "BS", "translation": "none",
                              "intercompany": False}])
    for name, df in {"fact_journal": journal, "dim_entity": ent, "dim_account": pd.concat([coa, elim_acc]),
                     "dim_fx_month": fxm, "dim_customer": info["customers"], "dim_supplier": info["suppliers"],
                     "subledger_sales_invoices": info["sales_invoices"][["invoice_id", "entity", "customer_id", "product_family",
                                                                         "invoice_date", "collection_date", "cents", "qty_tonnes",
                                                                         "price_lc_t", "month"]]}.items():
        con.register("tmp_df", df)
        con.execute(f"CREATE OR REPLACE TABLE {name} AS SELECT * FROM tmp_df")
        con.unregister("tmp_df")
    con.execute((ROOT / "sql" / "model.sql").read_text(encoding="utf-8"))
    return con
