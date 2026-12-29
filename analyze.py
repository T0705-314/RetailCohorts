"""Rebuild aggregate cohort tables. No customer identifiers leave the local database."""
import csv
import sqlite3
from io import TextIOWrapper
from datetime import datetime
from zipfile import ZipFile

from source import ROOT, archive

CUTOFF = "2011-12-08"  # The extract ends part way through 9 December.
RESULTS = ROOT / "results"


def csv_rows(path):
    with ZipFile(path) as archive_file, archive_file.open("data.csv") as f:
        rows = csv.reader(TextIOWrapper(f, encoding="latin-1", newline=""))
        if next(rows) != ["InvoiceNo", "StockCode", "Description", "Quantity", "InvoiceDate",
                          "UnitPrice", "CustomerID", "Country"]:
            raise ValueError("Unexpected Kaggle columns.")
        for bill, sku, _, qty, issued, price, buyer, country in rows:
            ts = datetime.strptime(issued, "%m/%d/%Y %H:%M")
            yield bill, sku, int(qty), ts.isoformat(" "), float(price), buyer or None, country


def sql(name):
    return (ROOT / "sql" / name).read_text(encoding="utf-8")


def build(conn, rows, cutoff=CUTOFF):
    conn.row_factory = sqlite3.Row
    conn.execute("CREATE TABLE params(cutoff TEXT NOT NULL)")
    conn.execute("INSERT INTO params VALUES (?)", (cutoff,))
    conn.execute("""CREATE TABLE lines(
        invoice TEXT NOT NULL, sku TEXT NOT NULL, qty INTEGER NOT NULL,
        issued TEXT NOT NULL CHECK(date(issued) IS NOT NULL),
        price REAL NOT NULL, customer TEXT, country TEXT NOT NULL
    )""")
    conn.executemany("INSERT INTO lines VALUES (?,?,?,?,?,?,?)", rows)
    conn.executescript(sql("01_purchases.sql"))
    conn.executescript(sql("02_windows.sql"))
    conflicts = conn.execute("""
        SELECT 1 FROM classified WHERE disposition='kept'
        GROUP BY customer, invoice
        HAVING min(date(issued)) <> max(date(issued)) OR min(country) <> max(country)
        LIMIT 1""").fetchone()
    if conflicts:
        raise ValueError("Invoice spans different days or countries. Review its grain.")
    metrics = [dict(row) for row in conn.execute(sql("03_metrics.sql"))]
    audit = [dict(row) for row in conn.execute("""
        SELECT disposition AS reason, count(*) AS line_count
        FROM classified GROUP BY disposition ORDER BY disposition""")]
    shapes = [dict(row) for row in conn.execute("""
        SELECT (SELECT count(*) FROM lines) AS raw_lines,
               (SELECT count(*) FROM classified WHERE disposition='kept') AS kept_lines,
               (SELECT count(*) FROM invoices) AS invoices,
               (SELECT count(*) FROM purchase_days) AS purchase_days,
               (SELECT count(*) FROM buyers) AS buyers, cutoff
        FROM params""")]
    return metrics, audit, shapes


def check(metrics, audit, shapes):
    report = shapes[0]
    if sum(row["line_count"] for row in audit) != report["raw_lines"]:
        raise ValueError("Line audit does not balance.")
    if not (report["kept_lines"] >= report["invoices"] >= report["purchase_days"] >= report["buyers"] > 0):
        raise ValueError("Unexpected cardinality.")
    totals = {(r["segment"], r["horizon"]): r for r in metrics if r["period"] == "total"}
    for group in {k[0] for k in totals}:
        samples = [totals[group, h] for h in (30, 60, 90)]
        if not all(r["buyers"] >= r["eligible"] >= (r["hits"] or 0) for r in samples):
            raise ValueError("Check numerator and denominator.")
        if len({r["panel"] for r in samples}) != 1:
            raise ValueError("The 90-day panel must be identical across windows.")
        if any((a["panel_hits"] or 0) > (b["panel_hits"] or 0) or a["eligible"] < b["eligible"]
               for a, b in zip(samples, samples[1:])):
            raise ValueError("Window monotonicity violated.")
    for h in (30, 60, 90):
        for col in ("buyers", "eligible", "hits", "panel", "panel_hits", "observed_hits"):
            overall = totals["all", h][col] or 0
            parts = sum(row[col] or 0 for (market, k), row in totals.items() if market != "all" and k == h)
            if overall != parts:
                raise ValueError("Segments do not add up to the total.")


def save(filename, rows):
    RESULTS.mkdir(exist_ok=True)
    with (RESULTS / filename).open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    conn = sqlite3.connect(":memory:")
    try:
        metrics, audit, shapes = build(conn, csv_rows(archive()))
    finally:
        conn.close()
    check(metrics, audit, shapes)
    if shapes[0]["raw_lines"] != 541909:
        raise ValueError("Incorrect source record count.")
    save("line_audit.csv", audit)
    save("grain.csv", shapes)
    save("cohorts.csv", metrics)
    print(shapes[0])
    for row in metrics:
        if row["period"] == "total" and row["segment"] == "all":
            print(row)


if __name__ == "__main__":
    main()
