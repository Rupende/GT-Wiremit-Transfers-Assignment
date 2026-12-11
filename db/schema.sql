
-- =====================================================================
-- Wiremit Transfer Service — Schema + Seed Data
-- Mounted into Postgres's /docker-entrypoint-initdb.d/ so it runs once
-- on first container start. Also runnable manually via:
--     psql -d wiremit -f db/schema.sql
-- =====================================================================

DROP TABLE IF EXISTS transfers;
DROP TABLE IF EXISTS recipients;
DROP TABLE IF EXISTS customers;

-- ---------------------------------------------------------------
-- customers
-- ---------------------------------------------------------------
CREATE TABLE customers (
    id         SERIAL PRIMARY KEY,
    name       VARCHAR(120) NOT NULL,
    email      VARCHAR(200) NOT NULL UNIQUE,
    created_at TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

-- ---------------------------------------------------------------
-- recipients
-- ---------------------------------------------------------------
CREATE TABLE recipients (
    id             SERIAL PRIMARY KEY,
    customer_id    INTEGER      NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
    name           VARCHAR(120) NOT NULL,
    account_number VARCHAR(40)  NOT NULL,
    created_at     TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_recipients_customer_id ON recipients(customer_id);

-- ---------------------------------------------------------------
-- transfers
-- ---------------------------------------------------------------
CREATE TABLE transfers (
    id           SERIAL PRIMARY KEY,
    customer_id  INTEGER        NOT NULL REFERENCES customers(id)  ON DELETE CASCADE,
    recipient_id INTEGER        NOT NULL REFERENCES recipients(id) ON DELETE RESTRICT,
    amount       NUMERIC(12, 2) NOT NULL CHECK (amount >= 0),
    fee          NUMERIC(12, 2) NOT NULL CHECK (fee    >= 0),
    total        NUMERIC(12, 2) NOT NULL CHECK (total  >= 0),
    status       VARCHAR(20)    NOT NULL DEFAULT 'PENDING'
                                CHECK (status IN ('PENDING','COMPLETED','CANCELLED')),
    created_at   TIMESTAMPTZ    NOT NULL DEFAULT NOW(),
    updated_at   TIMESTAMPTZ    NOT NULL DEFAULT NOW(),
    CONSTRAINT transfers_total_matches CHECK (total = amount + fee)
);

CREATE INDEX idx_transfers_customer_id ON transfers(customer_id);
CREATE INDEX idx_transfers_status      ON transfers(status);
CREATE INDEX idx_transfers_created_at  ON transfers(created_at);

-- =====================================================================
-- SEED DATA
-- =====================================================================

INSERT INTO customers (id, name, email, created_at) VALUES
    (1, 'Alice Moyo',    'alice@example.com', NOW() - INTERVAL '90 days'),
    (2, 'Brian Ncube',   'brian@example.com', NOW() - INTERVAL '80 days'),
    (3, 'Carol Dube',    'carol@example.com', NOW() - INTERVAL '70 days'),
    (4, 'Dana Sibanda',  'dana@example.com',  NOW() - INTERVAL '60 days');

INSERT INTO recipients (id, customer_id, name, account_number) VALUES
    (1, 1, 'Tendai Moyo',    'ACC-1001'),
    (2, 1, 'Rudo Chirwa',    'ACC-1002'),
    (3, 2, 'Farai Ncube',    'ACC-2001'),
    (4, 2, 'Nyasha Banda',   'ACC-2002'),
    (5, 3, 'Tapiwa Dube',    'ACC-3001'),
    (6, 3, 'Kuda Moyo',      'ACC-3002');

INSERT INTO transfers
    (customer_id, recipient_id, amount, fee,  total,   status,      created_at,                  updated_at) VALUES
    (1, 1,  100.00,  3.00,  103.00, 'COMPLETED', NOW() - INTERVAL '55 days', NOW() - INTERVAL '55 days'),
    (1, 2,  250.00,  7.50,  257.50, 'COMPLETED', NOW() - INTERVAL '45 days', NOW() - INTERVAL '45 days'),
    (1, 1,  500.00, 15.00,  515.00, 'PENDING',   NOW() - INTERVAL '3 hours', NOW() - INTERVAL '3 hours'),
    (2, 3,  200.00,  6.00,  206.00, 'COMPLETED', NOW() - INTERVAL '40 days', NOW() - INTERVAL '40 days'),
    (2, 4,  750.00, 22.50,  772.50, 'COMPLETED', NOW() - INTERVAL '20 days', NOW() - INTERVAL '20 days'),
    (2, 3,  150.00,  4.50,  154.50, 'PENDING',   NOW() - INTERVAL '10 minutes', NOW() - INTERVAL '10 minutes'),
    (3, 5,  300.00,  9.00,  309.00, 'COMPLETED', NOW() - INTERVAL '30 days', NOW() - INTERVAL '30 days'),
    (3, 6,  1000.00, 30.00, 1030.00, 'COMPLETED', NOW() - INTERVAL '15 days', NOW() - INTERVAL '15 days'),
    (3, 5,  50.00,  2.00,   52.00,  'PENDING',   NOW() - INTERVAL '5 hours', NOW() - INTERVAL '5 hours'),
    (3, 6,  75.00,  2.25,   77.25,  'CANCELLED', NOW() - INTERVAL '25 days', NOW() - INTERVAL '24 days'),
    (3, 5,  120.00,  3.60,  123.60, 'CANCELLED', NOW() - INTERVAL '10 days', NOW() - INTERVAL '9 days'),
    (1, 2,  400.00, 12.00,  412.00, 'COMPLETED', NOW() - INTERVAL '70 days', NOW() - INTERVAL '70 days');

