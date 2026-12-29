"""Makes sample customer orders for two years (2024 and 2025). All made up, fixed seed.

Customers are created from "types" (champion, loyal, new, at risk, and so on) so the
segmentation has real groups to find.

Run:  python generate_data.py
"""
import csv
import random
from datetime import date, timedelta
from pathlib import Path

random.seed(99)
OUT = Path(__file__).parent / "data"
OUT.mkdir(exist_ok=True)

SNAPSHOT = date(2026, 1, 1)  # "today" for the analysis
START = date(2024, 1, 1)

# type: (share of customers, orders min, orders max, days since last order min, max, avg order value min, max)
TYPES = {
    "champion":    (0.08, 15, 35, 1, 30, 250, 700),
    "loyal":       (0.17, 8, 16, 5, 80, 120, 400),
    "new":         (0.12, 1, 2, 1, 40, 80, 400),
    "potential":   (0.15, 3, 6, 10, 150, 80, 350),
    "at_risk":     (0.15, 8, 20, 200, 450, 150, 500),
    "hibernating": (0.33, 1, 3, 250, 700, 50, 300),
}

rows = []
oid = 1
N = 1500
cust_types = random.choices(list(TYPES), weights=[v[0] for v in TYPES.values()], k=N)
for i, t in enumerate(cust_types, start=1):
    _, n_min, n_max, d_min, d_max, a_min, a_max = TYPES[t]
    n = random.randint(n_min, n_max)
    last = SNAPSHOT - timedelta(days=random.randint(d_min, d_max))
    first = START + timedelta(days=random.randint(0, 120)) if t in ("champion", "loyal", "at_risk") else START
    if last < first:
        first = START
    span = (last - first).days
    dates = sorted([last] + [first + timedelta(days=random.randint(0, max(span, 0))) for _ in range(n - 1)])
    avg = random.uniform(a_min, a_max)
    for d in dates:
        amount = round(max(10, random.gauss(avg, avg * 0.25)), 2)
        rows.append([f"C{i:05d}", f"O{oid:06d}", d.isoformat(), amount])
        oid += 1

with open(OUT / "orders.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["customer_id", "order_id", "order_date", "amount"])
    w.writerows(rows)
print(f"{N} customers, {len(rows)} orders")
