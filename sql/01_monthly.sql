-- Money and orders per month, with the change from the month before.
WITH m AS (
    SELECT month,
           SUM(CASE WHEN cancelled = 0 THEN amount ELSE 0 END)  AS sales,
           -SUM(CASE WHEN cancelled = 1 THEN amount ELSE 0 END) AS cancellations,
           SUM(amount)                                          AS net_sales,
           COUNT(DISTINCT CASE WHEN cancelled = 0 THEN invoice END) AS orders,
           COUNT(DISTINCT CASE WHEN cancelled = 0 THEN customer_id END) AS known_customers,
           MAX(day) AS last_day
    FROM line GROUP BY month
)
SELECT month, ROUND(sales, 2) AS sales, ROUND(cancellations, 2) AS cancellations,
       ROUND(net_sales, 2) AS net_sales, orders, known_customers,
       ROUND(sales / orders, 2) AS average_order,
       ROUND(net_sales / LAG(net_sales) OVER (ORDER BY month) - 1, 4) AS change,
       last_day
FROM m ORDER BY month;
