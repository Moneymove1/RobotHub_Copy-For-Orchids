-- Seed data for development/testing

-- Insert default roles
INSERT INTO roles (name, description, permissions) VALUES
('admin', 'Administrator', '["all"]'),
('member', 'Member', '["read_own", "write_own"]'),
('trader', 'Trader', '["read_own", "write_own", "trade"]')
ON CONFLICT (name) DO NOTHING;

-- Insert default products
INSERT INTO products (name, description, type, price, currency, billing_interval, status) VALUES
('Trading Robot', 'Automated trading robot with RSI algorithm', 'robot', 8000.00, 'USD', NULL, 'active'),
('Trading Signals - Monthly', 'Monthly subscription to RSI-based trading signals', 'signals', 150.00, 'USD', 'month', 'active'),
('Trading Signals - Yearly', 'Yearly subscription to RSI-based trading signals (20% discount)', 'signals', 1500.00, 'USD', 'year', 'active')
ON CONFLICT DO NOTHING;

-- Insert test admin user (password: Admin123!)
INSERT INTO users (id, email, password_hash, first_name, last_name, status, email_verified, created_at)
VALUES (
  '00000000-0000-0000-0000-000000000001',
  'admin@robottraderhub.com',
  '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5P2K4jD6hK9fq', -- Hashed password
  'Admin',
  'User',
  'active',
  true,
  NOW()
)
ON CONFLICT (email) DO NOTHING;

-- Assign admin role
INSERT INTO user_roles (user_id, role, created_at)
SELECT id, 'admin', NOW()
FROM users
WHERE email = 'admin@robottraderhub.com'
ON CONFLICT DO NOTHING;

