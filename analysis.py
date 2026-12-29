"""RFM customer segmentation.

1. Works out Recency, Frequency and Monetary for every customer with pandas.
2. Works out the same thing with SQL (sql/rfm.sql) and checks that both give the same segment for every customer.
3. Saves result tables and charts.

Run:  python analysis.py
"""
import sqlite3
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).parent
(ROOT / "charts").mkdir(exist_ok=True)
(ROOT / "results").mkdir(exist_ok=True)
SNAPSHOT = pd.Timestamp("2026-01-01")

orders = pd.read_csv(ROOT / "data" / "orders.csv", parse_dates=["order_date"])

# ---------- RFM with pandas ----------
g = orders.groupby("customer_id").agg(last_order=("order_date", "max"), frequency=("order_id", "nunique"),
                                      monetary=("amount", "sum")).reset_index()
g["recency_days"] = (SNAPSHOT - g["last_order"]).dt.days
g["monetary"] = g["monetary"].round(2)


def band(series, cuts, scores):
    """cuts are the lower limits, from highest score to lowest. Returns the first score whose limit is met."""
    out = pd.Series(scores[-1], index=series.index)
    for limit, s in reversed(list(zip(cuts, scores[:-1]))):
        out = out.where(~(series >= limit), s)
    return out


g["r_score"] = np.select([g.recency_days <= 30, g.recency_days <= 90, g.recency_days <= 180, g.recency_days <= 365], [5, 4, 3, 2], 1)
g["f_score"] = band(g["frequency"], [15, 8, 4, 2], [5, 4, 3, 2, 1])
g["m_score"] = band(g["monetary"], [10000, 4000, 1500, 500], [5, 4, 3, 2, 1])

r, f, m = g.r_score, g.f_score, g.m_score
g["segment"] = np.select(
    [(r >= 4) & (f >= 4) & (m >= 4), (r >= 3) & (f >= 3), (r >= 4) & (f <= 2), (r <= 2) & (f >= 3), (r == 3) & (f <= 2)],
    ["Champions", "Loyal", "New / Promising", "At Risk", "Needs Attention"], "Hibernating")

# ---------- same thing in SQL, then compare ----------
con = sqlite3.connect(":memory:")
orders.assign(order_date=orders.order_date.dt.strftime("%Y-%m-%d")).to_sql("orders", con, index=False)
sql_rfm = pd.read_sql((ROOT / "sql" / "rfm.sql").read_text(), con)
cmp = g.merge(sql_rfm, on="customer_id", suffixes=("_py", "_sql"))
mismatch = int((cmp.segment_py != cmp.segment_sql).sum())
cols_diff = int(((cmp.recency_days_py != cmp.recency_days_sql) | (cmp.frequency_py != cmp.frequency_sql)
                 | ((cmp.monetary_py - cmp.monetary_sql).abs() > 0.01)).sum())
assert len(cmp) == len(g) == len(sql_rfm), "customer counts differ"
assert mismatch == 0 and cols_diff == 0, f"pandas and SQL disagree: {mismatch} segments, {cols_diff} values"
print(f"pandas and SQL agree for all {len(g):,} customers (segments, recency, frequency, monetary): OK")

# ---------- segment summary ----------
order_seg = ["Champions", "Loyal", "New / Promising", "Needs Attention", "At Risk", "Hibernating"]
s = g.groupby("segment").agg(customers=("customer_id", "count"), revenue=("monetary", "sum"), avg_orders=("frequency", "mean"),
                             avg_recency_days=("recency_days", "mean"), avg_spend=("monetary", "mean")).reindex(order_seg)
s["pct_customers"] = 100 * s.customers / s.customers.sum()
s["pct_revenue"] = 100 * s.revenue / s.revenue.sum()
s = s.round(1)
s.to_csv(ROOT / "results" / "segment_summary.csv")
g.drop(columns="last_order").sort_values(["segment", "monetary"], ascending=[True, False]).to_csv(ROOT / "results" / "customers_rfm.csv", index=False)

# customers to call first: At Risk, biggest spenders
ar = g[g.segment == "At Risk"].sort_values("monetary", ascending=False)
ar.head(25)[["customer_id", "recency_days", "frequency", "monetary"]].to_csv(ROOT / "results" / "top_25_at_risk_customers.csv", index=False)

# ---------- charts ----------
COL = {"Champions": "#1f3a5f", "Loyal": "#3f7cac", "New / Promising": "#7fb77e", "Needs Attention": "#e8c547",
       "At Risk": "#e8833a", "Hibernating": "#9aa5b1"}
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                     "grid.alpha": 0.25, "figure.dpi": 110})

fig, ax = plt.subplots(figsize=(9, 4))
x = np.arange(len(s))
ax.bar(x - 0.2, s.pct_customers, 0.4, color="#9aa5b1", label="% of customers")
ax.bar(x + 0.2, s.pct_revenue, 0.4, color="#1f3a5f", label="% of revenue")
for i, (a, b) in enumerate(zip(s.pct_customers, s.pct_revenue)):
    ax.text(i - 0.2, a + 0.6, f"{a:.0f}%", ha="center", fontsize=9)
    ax.text(i + 0.2, b + 0.6, f"{b:.0f}%", ha="center", fontsize=9)
ax.set_xticks(x)
ax.set_xticklabels(s.index, rotation=15)
ax.set_ylabel("%")
ax.legend(frameon=False)
ax.set_title("Few customers, most of the revenue", loc="left", fontweight="bold")
fig.tight_layout(); fig.savefig(ROOT / "charts" / "01_segment_size_vs_revenue.png"); plt.close(fig)

fig, ax = plt.subplots(figsize=(9, 5))
for seg in order_seg:
    d = g[g.segment == seg]
    ax.scatter(d.recency_days, d.frequency, s=14 + d.monetary / 250, alpha=0.55, color=COL[seg], label=seg, edgecolor="none")
ax.set_xlabel("Days since last order (recency)")
ax.set_ylabel("Number of orders (frequency)")
ax.set_title("Every customer: recent and frequent buyers sit top left (bubble size = total spend)", loc="left", fontweight="bold", fontsize=10)
ax.legend(frameon=False, ncol=3, loc="upper right", markerscale=1.2)
fig.tight_layout(); fig.savefig(ROOT / "charts" / "02_rfm_scatter.png"); plt.close(fig)

# ---------- print key numbers ----------
print("\nSEGMENT SUMMARY\n", s.to_string())
print("\nAt Risk: customers", len(ar), "| revenue", round(ar.monetary.sum()), "| top 25 revenue", round(ar.head(25).monetary.sum()))
print("Overall: customers", len(g), "| revenue", round(g.monetary.sum()), "| orders", len(orders), "| avg days since last order", round(g.recency_days.mean()))
champ = s.loc["Champions"]
print("Champions + Loyal: ", round(s.loc[["Champions", "Loyal"], "pct_customers"].sum(), 1), "% of customers,", round(s.loc[["Champions", "Loyal"], "pct_revenue"].sum(), 1), "% of revenue")
