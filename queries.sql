-- (a) Pending transfers older than one hour, with both names.
SELECT t.id AS transfer_id,
       c.full_name AS customer_name,
       r.full_name AS recipient_name,
       t.amount,
       t.fee,
       t.total,
       t.created_at
FROM transfers AS t
JOIN customers AS c ON c.id = t.customer_id
JOIN recipients AS r ON r.id = t.recipient_id AND r.customer_id = t.customer_id
WHERE t.status = 'PENDING'
  AND t.created_at < CURRENT_TIMESTAMP - INTERVAL '1 hour'
ORDER BY t.created_at ASC;

-- (b) Amounts and fees per customer for the current calendar month, highest amount first.
SELECT c.id AS customer_id,
       c.full_name AS customer_name,
       SUM(t.amount) AS total_amount,
       SUM(t.fee) AS total_fees
FROM customers AS c
JOIN transfers AS t ON t.customer_id = c.id
WHERE t.created_at >= DATE_TRUNC('month', CURRENT_TIMESTAMP)
  AND t.created_at < DATE_TRUNC('month', CURRENT_TIMESTAMP) + INTERVAL '1 month'
GROUP BY c.id, c.full_name
ORDER BY total_amount DESC, total_fees DESC;

-- (c) Customers with no recorded transfers, regardless of transfer status.
SELECT c.id AS customer_id, c.full_name, c.email
FROM customers AS c
WHERE NOT EXISTS (
    SELECT 1 FROM transfers AS t WHERE t.customer_id = c.id
)
ORDER BY c.full_name;
