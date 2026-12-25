"""Run everything: python -m retail.run"""
import json

import pandas as pd

from . import database, decision
from .database import ROOT, query

CUTOFF, END, LAST = "2011-09-01", "2011-12-01", "2011-12-10"


def main():
    results = ROOT / "results"
    raw = database.read_csv()
    con = database.build(raw)
    counts = {
        "raw_lines": len(raw),
        "clean_lines": con.execute("SELECT COUNT(*) FROM line").fetchone()[0],
        "exact_copies": int(raw.drop(columns="row_id").duplicated().sum()),
        "lines_without_customer": int(raw["customer_id"].isna().sum()),
    }
    tables = {name: query(con, sql, **p) for name, sql, p in [
        ("monthly", "01_monthly", {}), ("retention", "02_retention", {}),
        ("concentration", "05_concentration", {}), ("countries", "06_countries", {}),
        ("bought_together", "07_bought_together", {"min_orders": 500})]}
    totals = con.execute("""SELECT SUM(amount), -SUM(CASE WHEN cancelled THEN amount ELSE 0 END),
        COUNT(DISTINCT CASE WHEN cancelled = 0 THEN invoice END),
        SUM(CASE WHEN customer_id IS NULL THEN amount ELSE 0 END) FROM line""").fetchone()
    repeat = con.execute("""SELECT COUNT(*), AVG(n > 1) FROM
        (SELECT customer_id, COUNT(*) AS n FROM orders GROUP BY customer_id)""").fetchone()

    past = decision.join_future(query(con, "03_customers", cutoff=CUTOFF),
                                query(con, "04_future", cutoff=CUTOFF, end=END))
    tables["rankings"] = pd.DataFrame(decision.compare_rankings(past))
    tables["segments_backtest"] = decision.segments(past)
    today = query(con, "03_customers", cutoff=LAST)
    tables["segments_today"] = today.groupby("segment").agg(
        customers=("customer_id", "size"), net_spent=("net_spent", "sum")).reset_index()

    leaving = tables["segments_backtest"].set_index("segment").loc["Good but leaving"]
    summary = {
        "data": counts,
        "net_sales": totals[0], "cancelled": totals[1], "orders": totals[2],
        "net_sales_without_customer": totals[3],
        "customers": repeat[0], "customers_with_2_or_more_orders": repeat[1],
        "backtest": {"cutoff": CUTOFF, "end": END, "customers": len(past),
                     "bought_again": past["bought"].mean()},
        "test_plan": {
            "segment": "Good but leaving", "base_rate": leaving["bought_again"],
            "sales_per_buyer": leaving["sales_per_buyer"],
            "customers_today": int(today["segment"].eq("Good but leaving").sum()),
            "group_size": {f"+{u} points": decision.sample_size(leaving["bought_again"], u / 100)
                           for u in (5, 10, 15, 20)},
            "ASSUMPTIONS_not_from_data": {"cost_per_contact_gbp": 5.0, "margin": 0.3},
            "break_even_uplift": decision.break_even_uplift(5.0, leaving["sales_per_buyer"], 0.3),
        },
    }
    results.mkdir(exist_ok=True)
    for name, table in tables.items():
        table.round(4).to_csv(results / f"{name}.csv", index=False)
    (results / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))
    for name, table in tables.items():
        if name != "retention":
            print(f"\n{name}\n{table.head(15).round(3).to_string(index=False)}")
    r = tables["retention"].pivot(index="cohort", columns="months_later", values="share")
    print("\nretention\n", r.round(2).to_string())


if __name__ == "__main__":
    main()
