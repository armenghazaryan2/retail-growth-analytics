"""Download the public data, check it, and load it into SQLite."""
import hashlib
import sqlite3
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CSV = ROOT / "data" / "online_retail.csv"
URL = ("https://raw.githubusercontent.com/databricks/Spark-The-Definitive-Guide/"
       "master/data/retail-data/all/online-retail-dataset.csv")
SHA256 = "a2f79bbdd4463df6db8a3f5a50b9c980ae8f645a370bf5e2c0d6097f9e817b05"
COLUMNS = ["row_id", "invoice", "stock_code", "description", "quantity", "ts",
           "unit_price", "customer_id", "country"]


def read_csv(path=CSV):
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        print("downloading 45 MB ...")
        urllib.request.urlretrieve(URL, path)
    if hashlib.sha256(path.read_bytes()).hexdigest() != SHA256:
        raise ValueError(f"{path} is not the expected file; delete it and run again")
    df = pd.read_csv(path, dtype={"InvoiceNo": str, "StockCode": str, "CustomerID": "Int64"})
    df["InvoiceDate"] = pd.to_datetime(
        df["InvoiceDate"], format="%m/%d/%Y %H:%M").dt.strftime("%Y-%m-%d %H:%M:%S")
    df.insert(0, "row_id", range(1, len(df) + 1))
    df.columns = COLUMNS
    return df


def build(raw, path=":memory:"):
    """Load raw rows and create the clean tables."""
    con = sqlite3.connect(path)
    raw = raw.astype({"customer_id": object}).where(raw.notna(), None)
    raw.to_sql("raw", con, index=False, dtype={"customer_id": "INTEGER"})
    con.executescript((ROOT / "sql" / "00_model.sql").read_text())
    return con


def query(con, name, **parameters):
    return pd.read_sql_query((ROOT / "sql" / f"{name}.sql").read_text(), con, params=parameters)
