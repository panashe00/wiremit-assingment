-- Seed fake Zimbabwean customer profiles with example.com email addresses.
INSERT INTO customers (id, name, email) VALUES
    (1, 'Tariro Moyo', 'tariro.moyo@example.com'),
    (2, 'Tawanda Ncube', 'tawanda.ncube@example.com'),
    (3, 'Rudo Dube', 'rudo.dube@example.com'),
    (4, 'Farai Chikore', 'farai.chikore@example.com');

-- Seed saved recipients for the first three customers; Farai has none and no transfers.
INSERT INTO recipients (id, customer_id, name) VALUES
    (1, 1, 'Nyasha Moyo'),
    (2, 1, 'Tendai Moyo'),
    (3, 2, 'Kudzai Ncube'),
    (4, 3, 'Rutendo Dube'),
    (5, 2, 'Takudzwa Ncube');

-- Seed varied fee examples and statuses with relative times for repeatable demos.
INSERT INTO transfers (
    id, customer_id, recipient_id, amount, fee, total, status, created_at
) VALUES
    (1, 1, 1, 10.00, 2.00, 12.00, 'PENDING', now() - interval '30 minutes'),
    (2, 1, 2, 50.00, 2.00, 52.00, 'PENDING', now() - interval '2 hours'),
    (3, 1, 1, 100.00, 3.00, 103.00, 'PAID', date_trunc('month', now())),
    (4, 2, 3, 66.67, 2.00, 68.67, 'FAILED', now() - interval '4 days'),
    (5, 2, 5, 100.50, 3.02, 103.52, 'CANCELLED', now() - interval '2 days'),
    (6, 2, 3, 1000.00, 30.00, 1030.00, 'PAID', now() - interval '2 months'),
    (7, 3, 4, 25.00, 2.00, 27.00, 'PENDING', now() - interval '3 days'),
    (8, 3, 4, 100.00, 3.00, 103.00, 'PAID', now() - interval '5 months'),
    (9, 1, 1, 66.66, 2.00, 68.66, 'FAILED', now() - interval '45 days'),
    (10, 2, 5, 250.00, 7.50, 257.50, 'PENDING', now() - interval '90 minutes'),
    (11, 3, 4, 75.00, 2.25, 77.25, 'CANCELLED', now() - interval '5 hours'),
    (12, 1, 2, 1000.00, 30.00, 1030.00, 'PENDING', now() - interval '90 minutes');

-- Advance identities past explicit sample IDs so future inserts do not collide.
SELECT setval(pg_get_serial_sequence('customers', 'id'), (SELECT max(id) FROM customers), true);
SELECT setval(pg_get_serial_sequence('recipients', 'id'), (SELECT max(id) FROM recipients), true);
SELECT setval(pg_get_serial_sequence('transfers', 'id'), (SELECT max(id) FROM transfers), true);
