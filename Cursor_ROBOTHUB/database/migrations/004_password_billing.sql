-- Migration: 004_password_billing.sql
-- Description: Password resets, trading accounts, billing, and user profile tables
-- Created: 2025-12-21

-- =========================
-- PASSWORD RESETS
-- =========================
CREATE TABLE IF NOT EXISTS password_resets (
  id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id       UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  token_hash    TEXT NOT NULL,
  is_temp_password BOOLEAN NOT NULL DEFAULT false,
  expires_at    TIMESTAMPTZ NOT NULL,
  used_at       TIMESTAMPTZ,
  created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_password_resets_token ON password_resets(token_hash);
CREATE INDEX IF NOT EXISTS idx_password_resets_user ON password_resets(user_id, used_at);

-- Add must_change_password column to users
ALTER TABLE users ADD COLUMN IF NOT EXISTS must_change_password BOOLEAN NOT NULL DEFAULT false;

-- =========================
-- USER PROFILE
-- =========================
CREATE TABLE IF NOT EXISTS user_profile (
  id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id          UUID NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
  full_name        TEXT,
  phone            TEXT,
  avatar_url       TEXT,
  country          TEXT,
  timezone         TEXT DEFAULT 'UTC',
  trading_experience TEXT,
  preferred_language TEXT DEFAULT 'en',
  created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_user_profile_user ON user_profile(user_id);

-- =========================
-- TRADING ACCOUNTS (MT5/MT4)
-- =========================
CREATE TABLE IF NOT EXISTS trading_accounts (
  id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id          UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  broker           TEXT NOT NULL,
  account_number   TEXT NOT NULL,
  server           TEXT NOT NULL,
  account_type     TEXT DEFAULT 'demo',
  password_encrypted TEXT,
  investor_password_encrypted TEXT,
  status           TEXT NOT NULL DEFAULT 'pending_verification',
  is_primary       BOOLEAN NOT NULL DEFAULT false,
  balance          DECIMAL(18,2) DEFAULT 0,
  equity           DECIMAL(18,2) DEFAULT 0,
  currency         TEXT DEFAULT 'USD',
  leverage         INT DEFAULT 100,
  last_sync_at     TIMESTAMPTZ,
  created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE(user_id, account_number)
);
CREATE INDEX IF NOT EXISTS idx_trading_accounts_user ON trading_accounts(user_id);

-- =========================
-- PRODUCTS
-- =========================
CREATE TABLE IF NOT EXISTS products (
  id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  code             TEXT UNIQUE NOT NULL,
  name             TEXT NOT NULL,
  description      TEXT,
  product_type     TEXT NOT NULL CHECK (product_type IN ('robot','signals','vip','addon','bundle')),
  price_cents      INT NOT NULL DEFAULT 0,
  currency         TEXT NOT NULL DEFAULT 'USD',
  billing_interval TEXT CHECK (billing_interval IN ('one_time','month','year')),
  stripe_price_id  TEXT,
  is_active        BOOLEAN NOT NULL DEFAULT true,
  features_json    JSONB NOT NULL DEFAULT '[]'::jsonb,
  entitlements_json JSONB NOT NULL DEFAULT '[]'::jsonb,
  created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Insert default products
INSERT INTO products (code, name, description, product_type, price_cents, billing_interval, entitlements_json) VALUES
('SIGNALS_MONTHLY', 'Monthly Signals', 'Daily trading signals with TP/SL', 'signals', 15000, 'month', '["signals","community"]'),
('ROBOT_BASIC', 'RSI Trading Robot', 'Automated RSI-based trading robot', 'robot', 800000, 'one_time', '["robot","terminal","community"]'),
('ROBOT_PRO', 'RSI Trading Robot Pro', 'Pro robot with 2 instances', 'robot', 1400000, 'one_time', '["robot","terminal","community"]'),
('VIP_MEMBERSHIP', 'VIP Membership', 'All access VIP membership', 'vip', 2500000, 'one_time', '["vip","robot","signals","terminal","community","sandbox"]'),
('INDICATOR_EMA', 'EMA Indicator', 'EMA indicator addon for robot', 'addon', 5000, 'one_time', '[]'),
('INDICATOR_MACD', 'MACD Indicator', 'MACD indicator addon for robot', 'addon', 5000, 'one_time', '[]'),
('INDICATOR_ADX', 'ADX Indicator', 'ADX indicator addon for robot', 'addon', 5000, 'one_time', '[]'),
('INDICATOR_VOL', 'Volume Indicator', 'Volume indicator addon for robot', 'addon', 5000, 'one_time', '[]'),
('INDICATOR_BB', 'Bollinger Bands', 'Bollinger Bands indicator addon for robot', 'addon', 5000, 'one_time', '[]')
ON CONFLICT (code) DO NOTHING;

-- =========================
-- ORDERS
-- =========================
CREATE TABLE IF NOT EXISTS orders (
  id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id          UUID NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
  status           TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','processing','completed','failed','refunded','canceled')),
  total_cents      INT NOT NULL DEFAULT 0,
  subtotal_cents   INT NOT NULL DEFAULT 0,
  tax_cents        INT NOT NULL DEFAULT 0,
  discount_cents   INT NOT NULL DEFAULT 0,
  currency         TEXT NOT NULL DEFAULT 'USD',
  stripe_payment_intent_id TEXT,
  stripe_checkout_session_id TEXT,
  payment_method   TEXT,
  billing_email    TEXT,
  billing_name     TEXT,
  billing_country  TEXT,
  notes            TEXT,
  completed_at     TIMESTAMPTZ,
  created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_orders_user ON orders(user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_orders_status ON orders(status);
CREATE INDEX IF NOT EXISTS idx_orders_stripe ON orders(stripe_payment_intent_id);

-- =========================
-- ORDER ITEMS
-- =========================
CREATE TABLE IF NOT EXISTS order_items (
  id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  order_id         UUID NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
  product_id       UUID NOT NULL REFERENCES products(id),
  quantity         INT NOT NULL DEFAULT 1,
  unit_price_cents INT NOT NULL,
  total_cents      INT NOT NULL,
  created_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_order_items_order ON order_items(order_id);

-- =========================
-- INVOICES
-- =========================
CREATE TABLE IF NOT EXISTS invoices (
  id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id          UUID NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
  order_id         UUID REFERENCES orders(id),
  subscription_id  UUID REFERENCES subscriptions(id),
  invoice_number   TEXT UNIQUE NOT NULL,
  status           TEXT NOT NULL DEFAULT 'draft' CHECK (status IN ('draft','pending','paid','failed','refunded','void')),
  total_cents      INT NOT NULL DEFAULT 0,
  subtotal_cents   INT NOT NULL DEFAULT 0,
  tax_cents        INT NOT NULL DEFAULT 0,
  currency         TEXT NOT NULL DEFAULT 'USD',
  stripe_invoice_id TEXT,
  pdf_url          TEXT,
  issued_at        TIMESTAMPTZ,
  due_at           TIMESTAMPTZ,
  paid_at          TIMESTAMPTZ,
  created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_invoices_user ON invoices(user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_invoices_status ON invoices(status);

-- Sequence for invoice numbers
CREATE SEQUENCE IF NOT EXISTS invoice_number_seq START 1000;

-- =========================
-- SUBSCRIPTIONS
-- =========================
CREATE TABLE IF NOT EXISTS subscriptions (
  id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id          UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  product_id       UUID NOT NULL REFERENCES products(id),
  status           TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active','canceled','past_due','unpaid','trialing','paused')),
  stripe_subscription_id TEXT,
  current_period_start TIMESTAMPTZ NOT NULL,
  current_period_end TIMESTAMPTZ NOT NULL,
  cancel_at_period_end BOOLEAN NOT NULL DEFAULT false,
  canceled_at      TIMESTAMPTZ,
  ended_at         TIMESTAMPTZ,
  trial_start      TIMESTAMPTZ,
  trial_end        TIMESTAMPTZ,
  created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_subscriptions_user ON subscriptions(user_id);
CREATE INDEX IF NOT EXISTS idx_subscriptions_status ON subscriptions(status);
CREATE INDEX IF NOT EXISTS idx_subscriptions_stripe ON subscriptions(stripe_subscription_id);

-- =========================
-- PAYMENT METHODS
-- =========================
CREATE TABLE IF NOT EXISTS payment_methods (
  id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id          UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  type             TEXT NOT NULL CHECK (type IN ('card','paypal','bank')),
  stripe_payment_method_id TEXT,
  card_brand       TEXT,
  card_last4       TEXT,
  card_exp_month   INT,
  card_exp_year    INT,
  is_default       BOOLEAN NOT NULL DEFAULT false,
  created_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_payment_methods_user ON payment_methods(user_id);

-- =========================
-- AUDIT LOGS (if not exists)
-- =========================
CREATE TABLE IF NOT EXISTS audit_logs (
  id               BIGSERIAL PRIMARY KEY,
  actor_user_id    UUID REFERENCES users(id),
  action           TEXT NOT NULL,
  target_type      TEXT,
  target_id        TEXT,
  ip               INET,
  user_agent       TEXT,
  payload_json     JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_audit_logs_actor ON audit_logs(actor_user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_audit_logs_action ON audit_logs(action);
CREATE INDEX IF NOT EXISTS idx_audit_logs_target ON audit_logs(target_type, target_id);

-- =========================
-- UPDATED_AT TRIGGERS
-- =========================
DO $$
DECLARE
  t text;
BEGIN
  FOREACH t IN ARRAY ARRAY['user_profile','trading_accounts','products','orders','invoices','subscriptions']
  LOOP
    EXECUTE format('
      DROP TRIGGER IF EXISTS trigger_updated_at ON %I;
      CREATE TRIGGER trigger_updated_at
        BEFORE UPDATE ON %I
        FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
    ', t, t);
  END LOOP;
END $$;

