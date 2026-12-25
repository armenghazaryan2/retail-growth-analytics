-- What each customer did in the period after the cutoff.
SELECT customer_id, COUNT(*) AS future_orders, SUM(amount) AS future_sales
FROM orders WHERE day >= :cutoff AND day < :end
GROUP BY customer_id;
