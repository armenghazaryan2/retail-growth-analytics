SELECT country, COUNT(DISTINCT CASE WHEN cancelled = 0 THEN invoice END) AS orders,
       COUNT(DISTINCT customer_id) AS known_customers, ROUND(SUM(amount), 2) AS net_sales,
       ROUND(SUM(amount) / SUM(SUM(amount)) OVER (), 4) AS share
FROM line GROUP BY country ORDER BY net_sales DESC;
