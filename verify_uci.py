"""Optional independent source check: compare UCI workbook results with Kaggle totals."""
import csv
import hashlib
from io import BytesIO
from pathlib import Path
import sqlite3
import sys
from zipfile import ZipFile

from openpyxl import load_workbook

from analyze import RESULTS, build, check


def xlsx_rows(path):
    with ZipFile(path) as z:
        data = BytesIO(z.read("Online Retail.xlsx"))
    book = load_workbook(data, data_only=True, read_only=True)
    try:
        rows = book.active.iter_rows(values_only=True)
        header = tuple(next(rows))
        if header != ("InvoiceNo", "StockCode", "Description", "Quantity", "InvoiceDate",
                      "UnitPrice", "CustomerID", "Country"):
            raise ValueError("Unexpected UCI columns.")
        for bill, sku, _, qty, ts, price, buyer, country in rows:
            yield (str(bill), str(sku), int(qty), ts.isoformat(" "), float(price),
                   str(int(buyer)) if buyer is not None else None, country)
    finally:
        book.close()


def main(path):
    expected = "f5385cbb54bbebf7196389109c6b0621faab0c304e3702548165e71c84aede8b"
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError("Source archive is not the reference UCI release.")
    db = sqlite3.connect(":memory:")
    try:
        tables = build(db, xlsx_rows(path))
    finally:
        db.close()
    check(*tables)
    for name, rows in zip(("cohorts", "line_audit", "grain"), tables):
        with (RESULTS / (name + ".csv")).open(encoding="utf-8") as f:
            recorded = list(csv.DictReader(f))
        computed = [{k: "" if v is None else str(v) for k, v in r.items()} for r in rows]
        if recorded != computed:
            raise ValueError(f"Mismatch in {name}.csv")
        print(name, len(rows), "rows match")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
