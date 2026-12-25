-- One row per customer, using only what was known before :cutoff.
-- Net money: cancellations are subtracted.
WITH o AS (
    SELECT customer_id, COUNT(*) AS orders, MIN(day) AS first_day, MAX(day) AS last_day
    FROM orders WHERE day < :cutoff GROUP BY customer_id
), money AS (
    SELECT customer_id, SUM(amount) AS net_spent, COUNT(DISTINCT stock_code) AS products
    FROM line WHERE day < :cutoff AND customer_id IS NOT NULL GROUP BY customer_id
), base AS (
    SELECT o.customer_id, orders, net_spent, products,
           CAST(JULIANDAY(:cutoff) - JULIANDAY(last_day) AS INT)  AS recency_days,
           CAST(JULIANDAY(:cutoff) - JULIANDAY(first_day) AS INT) AS age_days
    FROM o JOIN money USING (customer_id)
), scored AS (
    SELECT *,
        NTILE(5) OVER (ORDER BY recency_days DESC, customer_id) AS r,
        NTILE(5) OVER (ORDER BY orders, customer_id)            AS f,
        NTILE(5) OVER (ORDER BY net_spent, customer_id)         AS m
    FROM base
)
SELECT *,
    CASE WHEN r >= 4 AND f >= 4 THEN 'Best'
         WHEN r <= 2 AND f >= 4 THEN 'Good but leaving'
         WHEN r >= 4            THEN 'New or occasional'
         WHEN r <= 2            THEN 'Inactive'
         ELSE 'Middle' END AS segment
FROM scored ORDER BY customer_id;
