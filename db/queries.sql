-- (a) Which pending transfers have been waiting for more than one hour?
SELECT
    t.id AS transfer_id,
    c.name AS customer_name,
    r.name AS recipient_name,
    t.amount,
    t.fee,
    t.total,
    t.created_at
FROM transfers AS t
JOIN customers AS c ON c.id = t.customer_id
JOIN recipients AS r
    ON r.id = t.recipient_id
   AND r.customer_id = t.customer_id
WHERE t.status = 'PENDING'
  AND t.created_at < now() - interval '1 hour'
ORDER BY t.created_at ASC;

-- (b) What amount and fees did each customer send this month, highest amount first?
-- Assumption: pending transfers count; cancelled and failed transfers do not count.
SELECT
    c.id AS customer_id,
    c.name AS customer_name,
    sum(t.amount) AS total_amount,
    sum(t.fee) AS total_fees
FROM customers AS c
JOIN transfers AS t ON t.customer_id = c.id
WHERE t.created_at >= date_trunc('month', now())
  AND t.created_at < date_trunc('month', now()) + interval '1 month'
  AND t.status NOT IN ('CANCELLED', 'FAILED')
GROUP BY c.id, c.name
ORDER BY total_amount DESC, c.id;

-- (c) Which customers have never sent a transfer?
SELECT
    c.id AS customer_id,
    c.name AS customer_name,
    c.email
FROM customers AS c
WHERE NOT EXISTS (
    SELECT 1
    FROM transfers AS t
    WHERE t.customer_id = c.id
)
ORDER BY c.id;
