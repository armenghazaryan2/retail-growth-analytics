-- Of the customers who first bought in a month, how many bought again later?
WITH first AS (
    SELECT customer_id, MIN(month) AS cohort FROM orders GROUP BY customer_id
), active AS (
    SELECT DISTINCT o.customer_id, f.cohort,
        (CAST(SUBSTR(o.month, 1, 4) AS INT) - CAST(SUBSTR(f.cohort, 1, 4) AS INT)) * 12
        + CAST(SUBSTR(o.month, 6, 2) AS INT) - CAST(SUBSTR(f.cohort, 6, 2) AS INT) AS months_later
    FROM orders o JOIN first f USING (customer_id)
), sized AS (
    SELECT cohort, months_later, COUNT(*) AS customers FROM active GROUP BY cohort, months_later
)
SELECT cohort, months_later, customers,
       ROUND(1.0 * customers / FIRST_VALUE(customers) OVER (
           PARTITION BY cohort ORDER BY months_later), 4) AS share
FROM sized ORDER BY cohort, months_later;
