"""Download and normalize the UCI Online Retail dataset for DuckDB SQL analysis."""
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile
import io
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "online_retail"
URL = "https://archive.ics.uci.edu/static/public/352/online+retail.zip"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    archive = urlopen(URL, timeout=60).read()
    with ZipFile(io.BytesIO(archive)) as zf:
        candidates = [n for n in zf.namelist() if n.lower().endswith(".xlsx")]
        if not candidates:
            raise RuntimeError("UCI archive did not contain an Excel workbook")
        with zf.open(candidates[0]) as workbook:
            df = pd.read_excel(workbook)
    df.columns = [str(c).strip().replace(" ", "") for c in df.columns]
    required = {"InvoiceNo", "StockCode", "Description", "Quantity", "InvoiceDate", "UnitPrice", "CustomerID", "Country"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Unexpected UCI schema; missing: {sorted(missing)}")
    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"], errors="coerce")
    df["CustomerID"] = df["CustomerID"].astype("string").str.replace(r"\\.0$", "", regex=True)
    df = df.dropna(subset=["InvoiceNo", "StockCode", "InvoiceDate", "CustomerID", "Country"])
    df.to_csv(OUT / "online_retail_clean.csv", index=False)
    print(f"Saved {len(df):,} cleaned rows to {OUT / 'online_retail_clean.csv'}")


if __name__ == "__main__":
    main()
