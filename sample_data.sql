-- Deterministic demo data. CUST-003 intentionally has no transfers.
INSERT INTO customers (id, full_name, email) VALUES
    ('CUST-001', 'Amina Moyo', 'amina@example.test'),
    ('CUST-002', 'Tariro Ndlovu', 'tariro@example.test'),
    ('CUST-003', 'Kundai Dube', 'kundai@example.test')
ON CONFLICT (id) DO NOTHING;

INSERT INTO recipients (id, customer_id, full_name, email) VALUES
    ('RCPT-001', 'CUST-001', 'Tendai Moyo', 'tendai@example.test'),
    ('RCPT-002', 'CUST-001', 'Rudo Moyo', 'rudo@example.test'),
    ('RCPT-003', 'CUST-002', 'Farai Ndlovu', 'farai@example.test'),
    ('RCPT-004', 'CUST-003', 'Nyasha Dube', 'nyasha@example.test')
ON CONFLICT (id) DO NOTHING;

INSERT INTO transfers (id, customer_id, recipient_id, amount, fee, total, status, created_at) VALUES
    ('TRF-001', 'CUST-001', 'RCPT-001', 50.00, 2.00, 52.00, 'PAID',      '2026-12-08T09:00:00+00:00'),
    ('TRF-002', 'CUST-001', 'RCPT-002', 100.00, 3.00, 103.00, 'PENDING', '2026-12-08T08:00:00+00:00'),
    ('TRF-003', 'CUST-001', 'RCPT-001', 500.00, 15.00, 515.00, 'FAILED', '2026-12-07T12:00:00+00:00'),
    ('TRF-004', 'CUST-002', 'RCPT-003', 25.00, 2.00, 27.00, 'PAID',     '2026-12-07T10:00:00+00:00'),
    ('TRF-005', 'CUST-002', 'RCPT-003', 10.00, 2.00, 12.00, 'CANCELLED','2026-12-08T07:00:00+00:00'),
    ('TRF-006', 'CUST-001', 'RCPT-002', 1000.00, 30.00, 1030.00, 'PENDING','2026-12-06T08:00:00+00:00'),
    ('TRF-007', 'CUST-002', 'RCPT-003', 66.67, 2.00, 68.67, 'FAILED',  '2026-12-05T11:00:00+00:00'),
    ('TRF-008', 'CUST-002', 'RCPT-003', 75.00, 2.25, 77.25, 'PENDING', '2026-12-08T06:00:00+00:00'),
    ('TRF-009', 'CUST-001', 'RCPT-001', 120.00, 3.60, 123.60, 'PAID',   '2026-12-08T05:00:00+00:00'),
    ('TRF-010', 'CUST-001', 'RCPT-002', 30.00, 2.00, 32.00, 'CANCELLED','2026-12-04T13:00:00+00:00')
ON CONFLICT (id) DO NOTHING;
