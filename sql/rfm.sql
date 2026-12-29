-- RFM segmentation in SQL.
-- Table: orders(customer_id, order_id, order_date, amount). "Today" is 2026-01-01.
-- R = days since last order, F = number of orders, M = total spend.
-- Scores use fixed business bands (not quantiles), so the result is easy to explain and always the same.

WITH rfm AS (
    SELECT customer_id,
           CAST(julianday('2026-01-01') - julianday(MAX(order_date)) AS INTEGER) AS recency_days,
           COUNT(DISTINCT order_id)                                              AS frequency,
           ROUND(SUM(amount), 2)                                                 AS monetary
    FROM orders
    GROUP BY customer_id
),
scored AS (
    SELECT *,
           CASE WHEN recency_days <= 30  THEN 5
                WHEN recency_days <= 90  THEN 4
                WHEN recency_days <= 180 THEN 3
                WHEN recency_days <= 365 THEN 2
                ELSE 1 END AS r_score,
           CASE WHEN frequency >= 15 THEN 5
                WHEN frequency >= 8  THEN 4
                WHEN frequency >= 4  THEN 3
                WHEN frequency >= 2  THEN 2
                ELSE 1 END AS f_score,
           CASE WHEN monetary >= 10000 THEN 5
                WHEN monetary >= 4000  THEN 4
                WHEN monetary >= 1500  THEN 3
                WHEN monetary >= 500   THEN 2
                ELSE 1 END AS m_score
    FROM rfm
)
SELECT customer_id, recency_days, frequency, monetary, r_score, f_score, m_score,
       CASE WHEN r_score >= 4 AND f_score >= 4 AND m_score >= 4 THEN 'Champions'
            WHEN r_score >= 3 AND f_score >= 3 THEN 'Loyal'
            WHEN r_score >= 4 AND f_score <= 2 THEN 'New / Promising'
            WHEN r_score <= 2 AND f_score >= 3 THEN 'At Risk'
            WHEN r_score = 3  AND f_score <= 2 THEN 'Needs Attention'
            ELSE 'Hibernating' END AS segment
FROM scored
ORDER BY customer_id;
