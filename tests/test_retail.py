"""Small made-up shops where the right answers can be counted by hand."""
import numpy as np
import pandas as pd
import pytest

from retail import decision
from retail.database import COLUMNS, build, query


def shop(*lines):
    rows = [(i, *line) for i, line in enumerate(lines, 1)]
    df = pd.DataFrame(rows, columns=COLUMNS)
    return build(df.astype({"customer_id": "Int64"}))


def line(invoice, day, customer=1, qty=1, price=10.0, code="10001", country="United Kingdom"):
    return (invoice, code, f"ITEM {code}", qty, f"{day} 10:00:00", price, customer, country)


def test_cleaning_rules():
    con = shop(
        line("1", "2011-01-05"), line("1", "2011-01-05"),       # exact copy
        line("1", "2011-01-05", code="POST"),                   # not a product
        line("2", "2011-01-06", price=0.0),                     # stock correction
        line("3", "2011-01-06", qty=-5),                        # negative, not a cancellation
        line("C4", "2011-01-07", qty=-1), line("5", "2011-01-08", customer=None, code="85123a"))
    got = con.execute("SELECT invoice, stock_code, amount FROM line ORDER BY row_id").fetchall()
    assert got == [("1", "10001", 10.0), ("C4", "10001", -10.0), ("5", "85123A", 10.0)]
    # Orders are only real purchases of known customers.
    assert con.execute("SELECT invoice FROM orders").fetchall() == [("1",)]


def test_monthly_sales_are_after_cancellations():
    con = shop(line("1", "2011-01-05", qty=10), line("C2", "2011-01-09", qty=-4),
               line("3", "2011-02-01", qty=9, customer=None))
    m = query(con, "01_monthly")
    assert m["sales"].tolist() == [100, 90]
    assert m["cancellations"].tolist() == [40, 0]
    assert m["net_sales"].tolist() == [60, 90]
    assert m["change"].iloc[1] == .5
    assert m["orders"].tolist() == [1, 1] and m["known_customers"].tolist() == [1, 0]


def test_retention_crosses_the_year():
    con = shop(line("1", "2010-12-05", 1), line("2", "2010-12-05", 2),
               line("3", "2011-01-05", 1), line("4", "2011-01-20", 1), line("5", "2011-03-01", 2))
    r = query(con, "02_retention")
    assert r[["months_later", "customers", "share"]].values.tolist() == [[0, 2, 1], [1, 1, .5], [3, 1, .5]]


def test_customer_table_does_not_see_the_future():
    past = [line("1", "2011-01-01", 1), line("2", "2011-03-01", 1, qty=3), line("C3", "2011-03-02", 1, qty=-1)]
    later = [line("4", "2011-04-01", 1, qty=100), line("5", "2011-05-01", 2)]
    a = query(shop(*past), "03_customers", cutoff="2011-04-01")
    con = shop(*past, *later)
    b = query(con, "03_customers", cutoff="2011-04-01")
    pd.testing.assert_frame_equal(a, b)
    row = b.iloc[0]
    assert (row.orders, row.net_spent, row.recency_days, row.age_days) == (2, 30, 31, 90)
    f = query(con, "04_future", cutoff="2011-04-01", end="2011-05-01")
    assert f.values.tolist() == [[1, 1, 1000]]


def test_bought_together():
    lines = []
    for i in range(10):
        lines.append(line(str(i), "2011-01-01", code="10001"))
        if i < 6:
            lines.append(line(str(i), "2011-01-01", code="10002"))
        lines.append(line(str(100 + i), "2011-01-01", code="10003"))
    p = query(shop(*lines), "07_bought_together", min_orders=5)
    assert len(p) == 1
    assert p.loc[0, "together"] == 6 and p.loc[0, "share_of_a_orders"] == .6
    assert p.loc[0, "lift"] == 2.0  # 6 * 20 / (10 * 6)


def fake_customers(n=400):
    rng = np.random.default_rng(0)
    orders = rng.integers(1, 30, n)
    t = pd.DataFrame({"customer_id": range(n), "orders": orders, "net_spent": orders * 10.0,
                      "recency_days": 200 - orders, "products": orders, "age_days": 300,
                      "r": 1, "f": pd.qcut(orders, 5, labels=False), "m": 1, "segment": "Best"})
    t["bought"] = (rng.random(n) < orders / 30).astype(int)
    return t.assign(future_sales=t["bought"] * 100.0)


def test_rankings_find_buyers():
    rows = {r["ranking"]: r for r in decision.compare_rankings(fake_customers())}
    assert rows["Random choice"]["share_of_future_sales"] == .2
    for name in ("Number of orders", "Logistic regression"):
        assert rows[name]["bought_again"] > rows["Random choice"]["bought_again"] + .2


def test_campaign_numbers():
    assert decision.break_even_uplift(5, 100, .5) == .1
    # Textbook example: 50% against 60%, power 80%, needs about 388 per group.
    assert decision.sample_size(.5, .1) == 388
    assert decision.sample_size(.5, .05) > decision.sample_size(.5, .1)
    for bad in [(0, 100, .5), (5, 100, 0), (5, 100, 1.5)]:
        with pytest.raises(ValueError):
            decision.break_even_uplift(*bad)
    with pytest.raises(ValueError):
        decision.sample_size(.95, .1)
