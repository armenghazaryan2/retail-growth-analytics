-- How much of the net sales comes from the biggest customers?
WITH c AS (
    SELECT customer_id, SUM(amount) AS net FROM line
    WHERE customer_id IS NOT NULL GROUP BY customer_id HAVING net > 0
), t AS (
    SELECT net, NTILE(10) OVER (ORDER BY net DESC) AS tenth FROM c
)
SELECT tenth, COUNT(*) AS customers, ROUND(SUM(net), 2) AS net_sales,
       ROUND(SUM(net) / SUM(SUM(net)) OVER (), 4) AS share
FROM t GROUP BY tenth ORDER BY tenth;
