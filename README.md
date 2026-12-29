# Customer Segmentation with RFM (SQL + Python)

Who are our best customers, and who is about to leave? This project groups 1,500 customers into 6 segments using **R**ecency, **F**requency and **M**onetary value, then says what to do with each group.

> **Practice project.** The 11,426 orders are made up by a script (`generate_data.py`, fixed seed). Customers were built from different "types" so the groups are easy to see. Real data is less clean.

## What RFM means

| Letter | Question | Measure |
|---|---|---|
| R: Recency | How recently did they buy? | Days since last order (to 1 Jan 2026) |
| F: Frequency | How often do they buy? | Number of orders |
| M: Monetary | How much do they spend? | Total spend |

Each is scored 1 to 5 with fixed bands (for example R=5 means last order within 30 days; F=5 means 15 or more orders). Fixed bands are easy to explain to a business user and always give the same answer. Quantile scores can split customers with the same value into different groups.

## Segments and results

| Segment | Rule | Customers | % of customers | % of revenue | What to do |
|---|---|---:|---:|---:|---|
| Champions | R 4-5, F 4-5, M 4-5 | 168 | 11.2% | 42.5% | Reward them. Early access to new products. Ask for referrals. |
| Loyal | R 3+, F 3+ (not Champion) | 387 | 25.8% | 21.5% | Offer upgrades and bundles to raise order size. |
| New / Promising | R 4-5, F 1-2 | 224 | 14.9% | 2.3% | Welcome series. Make the second order easy. |
| Needs Attention | R 3, F 1-2 | 24 | 1.6% | 0.4% | A reminder or a small offer before they drift away. |
| **At Risk** | R 1-2, F 3-5 | 231 | 15.4% | **28.8%** | Call them personally. They used to buy often and have gone quiet. |
| Hibernating | R 1-2, F 1-2 | 466 | 31.1% | 4.6% | Low-cost win-back email. Do not spend much here. |

![Segment size vs revenue](charts/01_segment_size_vs_revenue.png)

## The main finding

**At Risk customers hold 28.8% of the revenue** ($1.02M) but have not ordered for 325 days on average (they used to order about 14 times). This is the group where a phone call is worth the most. The 25 biggest are listed in `results/top_25_at_risk_customers.csv` (together $202K of past spend).

Champions and Loyal together are 37% of customers and 64% of revenue.

![RFM scatter](charts/02_rfm_scatter.png)

## Checked two ways

The scores and segments are calculated twice: in pandas (`analysis.py`) and in SQL (`sql/rfm.sql`). The script compares both for every customer and stops with an error if even one segment, recency, frequency or total differs. They agree for all 1,500 customers.

## Files

| File | What it is |
|---|---|
| `generate_data.py` | Makes `data/orders.csv` |
| `sql/rfm.sql` | RFM and segments in SQL (CTEs, CASE, aggregates) |
| `analysis.py` | pandas version, SQL vs pandas check, summary table, charts |
| `results/segment_summary.csv` | Table above |
| `results/customers_rfm.csv` | Every customer with scores and segment |
| `results/top_25_at_risk_customers.csv` | The call list |

```
pip install pandas matplotlib
python generate_data.py
python analysis.py
```

## Skills shown

Customer analytics (RFM), SQL (CTE, CASE, aggregation, dates), pandas, turning segments into actions, and checking a result by calculating it in two independent ways.
