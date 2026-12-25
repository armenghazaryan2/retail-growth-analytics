-- Turns the raw file into clean tables.
-- raw(row_id, invoice, stock_code, description, quantity, ts, unit_price, customer_id, country)

-- 1. Exact copies of a line are counted once.
-- 2. Codes that are not products (postage, fees, manual corrections, gift
--    vouchers, samples) are removed: real products start with five digits.
-- 3. Lines with a price of zero are stock corrections, not sales.
-- 4. Invoices starting with C are cancellations. Their quantity is negative.
CREATE TABLE line AS
WITH ranked AS (
    SELECT *, ROW_NUMBER() OVER (
        PARTITION BY invoice, stock_code, description, quantity, ts, unit_price, customer_id, country
        ORDER BY row_id) AS copy
    FROM raw
)
SELECT row_id, invoice, UPPER(stock_code) AS stock_code, description, quantity, ts,
       DATE(ts) AS day, STRFTIME('%Y-%m', ts) AS month,
       customer_id, country,
       quantity * unit_price AS amount,
       CASE WHEN invoice LIKE 'C%' THEN 1 ELSE 0 END AS cancelled
FROM ranked
WHERE copy = 1
  AND unit_price > 0
  AND SUBSTR(stock_code, 1, 5) GLOB '[0-9][0-9][0-9][0-9][0-9]'
  AND ((invoice LIKE 'C%' AND quantity < 0) OR (invoice NOT LIKE 'C%' AND quantity > 0));

CREATE INDEX line_invoice ON line(invoice);
CREATE INDEX line_customer ON line(customer_id, day);

-- One row per real order of a known customer.
CREATE TABLE orders AS
SELECT invoice, customer_id, MIN(day) AS day, MIN(month) AS month,
       MIN(country) AS country, SUM(amount) AS amount
FROM line
WHERE cancelled = 0 AND customer_id IS NOT NULL
GROUP BY invoice, customer_id;

CREATE INDEX orders_customer ON orders(customer_id, day);
