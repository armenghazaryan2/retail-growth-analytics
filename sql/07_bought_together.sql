-- Popular products that are bought together more often than by chance.
-- lift 1 = chance; lift 5 = five times more often than by chance.
WITH item AS (
    SELECT DISTINCT invoice, stock_code FROM line WHERE cancelled = 0
), total AS (
    SELECT COUNT(DISTINCT invoice) AS n FROM item
), popular AS (
    SELECT stock_code, COUNT(*) AS n FROM item GROUP BY stock_code HAVING n >= :min_orders
), kept AS (
    SELECT item.* FROM item JOIN popular USING (stock_code)
), pair AS (
    SELECT a.stock_code AS a, b.stock_code AS b, COUNT(*) AS together
    FROM kept a JOIN kept b ON a.invoice = b.invoice AND a.stock_code < b.stock_code
    GROUP BY 1, 2 HAVING together >= :min_orders / 2
), name AS (
    SELECT stock_code, description FROM (
        SELECT stock_code, description, ROW_NUMBER() OVER (
            PARTITION BY stock_code ORDER BY COUNT(*) DESC, description) AS k
        FROM line WHERE description IS NOT NULL GROUP BY stock_code, description)
    WHERE k = 1
)
SELECT na.description AS product_a, nb.description AS product_b, together,
       ROUND(1.0 * together / pa.n, 3) AS share_of_a_orders,
       ROUND(1.0 * together * total.n / (pa.n * pb.n), 1) AS lift
FROM pair JOIN popular pa ON pa.stock_code = a JOIN popular pb ON pb.stock_code = b
JOIN name na ON na.stock_code = a JOIN name nb ON nb.stock_code = b, total
ORDER BY together DESC, product_a, product_b LIMIT 15;
