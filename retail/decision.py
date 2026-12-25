"""Which customers should we contact? A backtest on the past.

Stand on a day in the past, rank customers with what was known on that day,
then look at what really happened in the next three months.
"""
import math

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler

FEATURES = ["recency_days", "orders", "net_spent", "products", "age_days"]


def _log(x):
    return np.log1p(np.clip(x, 0, None))


def join_future(customers, future):
    out = customers.merge(future, on="customer_id", how="left").fillna(
        {"future_orders": 0, "future_sales": 0})
    out["bought"] = (out["future_orders"] > 0).astype(int)
    return out


def model_scores(table, seed=42):
    """Chance to buy again. Each customer is scored by a model that never saw them."""
    model = make_pipeline(FunctionTransformer(_log), StandardScaler(), LogisticRegression())
    folds = StratifiedKFold(5, shuffle=True, random_state=seed)
    return cross_val_predict(model, table[FEATURES].to_numpy(float), table["bought"],
                             cv=folds, method="predict_proba")[:, 1]


def compare_rankings(table, share=0.2):
    """If we could contact only `share` of customers, which ranking is best?"""
    ranks = {
        "Random choice": None,
        "Last purchase date": -table["recency_days"],
        "Number of orders": table["orders"],
        "Money spent": table["net_spent"],
        "RFM score": table["r"] + table["f"] + table["m"],
        "Logistic regression": model_scores(table),
    }
    size = round(len(table) * share)
    rows = []
    for name, score in ranks.items():
        if score is None:  # what a random group gets on average
            hit, money = table["bought"].mean(), share
        else:
            order = np.lexsort((table["customer_id"], -np.asarray(score, float)))[:size]
            hit = table["bought"].iloc[order].mean()
            money = table["future_sales"].iloc[order].sum() / table["future_sales"].sum()
        rows.append({"ranking": name, "customers": size, "bought_again": hit,
                     "share_of_future_sales": money})
    return rows


def segments(table):
    g = table.groupby("segment")
    out = g.agg(customers=("customer_id", "size"), net_spent=("net_spent", "sum"),
                bought_again=("bought", "mean"), future_sales=("future_sales", "sum"))
    buyers = g["future_sales"].sum() / g["bought"].sum()
    return out.assign(sales_per_buyer=buyers).sort_values("future_sales", ascending=False).reset_index()


def break_even_uplift(cost_per_contact, sales_per_buyer, margin):
    """Extra share of contacted people who must buy so the campaign pays for itself."""
    if min(cost_per_contact, sales_per_buyer) <= 0 or not 0 < margin <= 1:
        raise ValueError("cost and sales must be positive, margin between 0 and 1")
    return cost_per_contact / (sales_per_buyer * margin)


def sample_size(base, uplift, z_alpha=1.959964, z_power=0.841621):
    """People needed in EACH group to see `uplift` (two-sided 5%, power 80%)."""
    p2 = base + uplift
    if not 0 < base < 1 or not 0 < p2 < 1 or uplift == 0:
        raise ValueError("rates must be between 0 and 1")
    middle = (base + p2) / 2
    top = (z_alpha * math.sqrt(2 * middle * (1 - middle))
           + z_power * math.sqrt(base * (1 - base) + p2 * (1 - p2))) ** 2
    return math.ceil(top / uplift ** 2)
