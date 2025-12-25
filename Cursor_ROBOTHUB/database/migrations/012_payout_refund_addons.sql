-- ============================================================================
-- Migration: 012_payout_refund_addons.sql
-- Description: Payouts, refunds, email templates, and product addons
-- Author: RobotTraderHub
-- Date: 2024-12-22
-- ============================================================================

BEGIN;

-- ============================================================================
-- PAYOUT REQUESTS TABLE
-- ============================================================================
-- Affiliate/referral payout requests from users

CREATE TABLE IF NOT EXISTS payout_requests (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    
    -- Amount
    amount_cents    INT NOT NULL CHECK (amount_cents > 0),
    currency        TEXT NOT NULL DEFAULT 'USD',
    
    -- Payout method
    method          TEXT NOT NULL DEFAULT 'bank'
                    CHECK (method IN ('bank', 'paypal', 'crypto', 'wire')),
    details_json    JSONB NOT NULL DEFAULT '{}'::jsonb,
    
    -- Status
    status          TEXT NOT NULL DEFAULT 'pending'
                    CHECK (status IN ('pending', 'approved', 'rejected', 'processing', 'paid', 'failed')),
    
    -- Processing
    admin_note      TEXT,
    processed_by    UUID REFERENCES users(id) ON DELETE SET NULL,
    processed_at    TIMESTAMPTZ,
    
    -- External reference (e.g., bank transfer ID)
    external_ref    TEXT,
    paid_at         TIMESTAMPTZ,
    
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================================
-- REFUND REQUESTS TABLE
-- ============================================================================
-- Subscription/order refund requests

CREATE TABLE IF NOT EXISTS refund_requests (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    
    -- Reference to what is being refunded
    order_id        UUID REFERENCES orders(id) ON DELETE SET NULL,
    subscription_id UUID REFERENCES subscriptions(id) ON DELETE SET NULL,
    invoice_id      TEXT,
    
    -- Refund details
    amount_cents    INT,
    currency        TEXT DEFAULT 'USD',
    reason          TEXT NOT NULL,
    reason_category TEXT CHECK (reason_category IN (
        'not_satisfied', 'technical_issues', 'billing_error', 
        'duplicate_charge', 'fraud', 'other'
    )),
    
    -- Status
    status          TEXT NOT NULL DEFAULT 'pending'
                    CHECK (status IN ('pending', 'under_review', 'approved', 'rejected', 'refunded', 'partial_refund')),
    
    -- Processing
    admin_note      TEXT,
    processed_by    UUID REFERENCES users(id) ON DELETE SET NULL,
    processed_at    TIMESTAMPTZ,
    
    -- Stripe refund reference
    stripe_refund_id TEXT,
    refunded_at     TIMESTAMPTZ,
    
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================================
-- EMAIL TEMPLATES TABLE
-- ============================================================================
-- Customizable email templates

CREATE TABLE IF NOT EXISTS email_templates (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    key             TEXT UNIQUE NOT NULL,  -- e.g., 'welcome', 'verify_email', 'receipt'
    name            TEXT NOT NULL,
    description     TEXT,
    
    -- Template content
    subject         TEXT NOT NULL,
    body_html       TEXT NOT NULL,
    body_text       TEXT,
    
    -- Variables available in this template
    variables       TEXT[] DEFAULT '{}',  -- e.g., ['user_name', 'product_name']
    
    -- Settings
    category        TEXT DEFAULT 'transactional'
                    CHECK (category IN ('transactional', 'marketing', 'system')),
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    
    -- Versioning
    version         INT NOT NULL DEFAULT 1,
    last_edited_by  UUID REFERENCES users(id) ON DELETE SET NULL,
    
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================================
-- PRODUCT ADDONS TABLE
-- ============================================================================
-- Additional features that can be purchased (e.g., indicators)

CREATE TABLE IF NOT EXISTS product_addons (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    addon_type      TEXT NOT NULL,  -- 'indicator', 'feature', 'limit_increase'
    name            TEXT NOT NULL,
    description     TEXT,
    
    -- Pricing
    price_cents     INT NOT NULL CHECK (price_cents >= 0),
    currency        TEXT NOT NULL DEFAULT 'USD',
    billing_type    TEXT DEFAULT 'one_time' 
                    CHECK (billing_type IN ('one_time', 'monthly', 'yearly')),
    
    -- What it grants
    grants_scope    TEXT,  -- Optional: grants a scope
    grants_limit    JSONB, -- Optional: increases a limit
    
    -- Stripe
    stripe_product_id TEXT,
    stripe_price_id TEXT,
    
    -- Display
    icon_url        TEXT,
    display_order   INT DEFAULT 0,
    is_featured     BOOLEAN DEFAULT FALSE,
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    UNIQUE(addon_type, name)
);

-- ============================================================================
-- USER ADDONS TABLE
-- ============================================================================
-- Track which addons users have purchased

CREATE TABLE IF NOT EXISTS user_addons (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    addon_id        UUID NOT NULL REFERENCES product_addons(id) ON DELETE CASCADE,
    
    -- Purchase info
    order_id        UUID REFERENCES orders(id) ON DELETE SET NULL,
    price_paid_cents INT,
    
    -- Validity
    purchased_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at      TIMESTAMPTZ,  -- NULL = never expires
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    
    UNIQUE(user_id, addon_id)
);

-- ============================================================================
-- ADD CONFIG COLUMNS TO ROBOT INSTANCES (if not exists)
-- ============================================================================

DO $$
BEGIN
    -- Add config_json if not exists
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns 
        WHERE table_name = 'robots' AND column_name = 'config_json'
    ) THEN
        ALTER TABLE robots ADD COLUMN config_json JSONB NOT NULL DEFAULT '{}'::jsonb;
    END IF;
    
    -- Add config_signature if not exists
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns 
        WHERE table_name = 'robots' AND column_name = 'config_signature'
    ) THEN
        ALTER TABLE robots ADD COLUMN config_signature TEXT;
    END IF;
    
    -- Add last_config_updated_at if not exists
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns 
        WHERE table_name = 'robots' AND column_name = 'last_config_updated_at'
    ) THEN
        ALTER TABLE robots ADD COLUMN last_config_updated_at TIMESTAMPTZ;
    END IF;
    
    -- Add last_config_updated_by if not exists
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns 
        WHERE table_name = 'robots' AND column_name = 'last_config_updated_by'
    ) THEN
        ALTER TABLE robots ADD COLUMN last_config_updated_by UUID REFERENCES users(id) ON DELETE SET NULL;
    END IF;
END $$;

-- ============================================================================
-- INDEXES
-- ============================================================================

CREATE INDEX IF NOT EXISTS idx_payouts_user ON payout_requests(user_id);
CREATE INDEX IF NOT EXISTS idx_payouts_status ON payout_requests(status);
CREATE INDEX IF NOT EXISTS idx_payouts_pending ON payout_requests(status, created_at) 
    WHERE status = 'pending';

CREATE INDEX IF NOT EXISTS idx_refunds_user ON refund_requests(user_id);
CREATE INDEX IF NOT EXISTS idx_refunds_status ON refund_requests(status);
CREATE INDEX IF NOT EXISTS idx_refunds_pending ON refund_requests(status, created_at) 
    WHERE status = 'pending';

CREATE INDEX IF NOT EXISTS idx_email_templates_key ON email_templates(key);
CREATE INDEX IF NOT EXISTS idx_email_templates_category ON email_templates(category);

CREATE INDEX IF NOT EXISTS idx_addons_type ON product_addons(addon_type);
CREATE INDEX IF NOT EXISTS idx_addons_active ON product_addons(is_active, display_order);

CREATE INDEX IF NOT EXISTS idx_user_addons_user ON user_addons(user_id);
CREATE INDEX IF NOT EXISTS idx_user_addons_addon ON user_addons(addon_id);

-- ============================================================================
-- TRIGGERS: Updated timestamps
-- ============================================================================

CREATE OR REPLACE FUNCTION update_generic_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_payouts_updated_at ON payout_requests;
CREATE TRIGGER trg_payouts_updated_at
    BEFORE UPDATE ON payout_requests
    FOR EACH ROW EXECUTE FUNCTION update_generic_updated_at();

DROP TRIGGER IF EXISTS trg_refunds_updated_at ON refund_requests;
CREATE TRIGGER trg_refunds_updated_at
    BEFORE UPDATE ON refund_requests
    FOR EACH ROW EXECUTE FUNCTION update_generic_updated_at();

DROP TRIGGER IF EXISTS trg_email_templates_updated_at ON email_templates;
CREATE TRIGGER trg_email_templates_updated_at
    BEFORE UPDATE ON email_templates
    FOR EACH ROW EXECUTE FUNCTION update_generic_updated_at();

DROP TRIGGER IF EXISTS trg_addons_updated_at ON product_addons;
CREATE TRIGGER trg_addons_updated_at
    BEFORE UPDATE ON product_addons
    FOR EACH ROW EXECUTE FUNCTION update_generic_updated_at();

-- ============================================================================
-- SEED: Default email templates
-- ============================================================================

INSERT INTO email_templates (key, name, subject, body_html, variables, category)
VALUES 
    ('welcome', 'Welcome Email', 
     'Welcome to RobotTraderHub, {{user_name}}!',
     '<h1>Welcome, {{user_name}}!</h1><p>Thank you for joining RobotTraderHub.</p>',
     ARRAY['user_name', 'login_url'],
     'transactional'),
    
    ('verify_email', 'Email Verification',
     'Verify your email address',
     '<p>Click the link to verify: <a href="{{verification_url}}">Verify Email</a></p>',
     ARRAY['user_name', 'verification_url', 'expires_in'],
     'transactional'),
    
    ('password_reset', 'Password Reset',
     'Reset your password',
     '<p>Click to reset: <a href="{{reset_url}}">Reset Password</a></p>',
     ARRAY['user_name', 'reset_url', 'expires_in'],
     'transactional'),
    
    ('order_receipt', 'Order Receipt',
     'Your order #{{order_number}} is confirmed',
     '<p>Thank you for your purchase of {{product_name}}!</p>',
     ARRAY['user_name', 'order_number', 'product_name', 'amount', 'invoice_url'],
     'transactional'),
    
    ('subscription_renewed', 'Subscription Renewed',
     'Your subscription has been renewed',
     '<p>Your {{product_name}} subscription is active until {{next_billing_date}}.</p>',
     ARRAY['user_name', 'product_name', 'amount', 'next_billing_date'],
     'transactional'),
    
    ('payment_failed', 'Payment Failed',
     'Action required: Payment failed',
     '<p>We couldn''t process your payment. Please update your payment method.</p>',
     ARRAY['user_name', 'amount', 'retry_url'],
     'transactional'),
    
    ('payout_approved', 'Payout Approved',
     'Your payout request has been approved',
     '<p>Your payout of {{amount}} has been approved and will be processed.</p>',
     ARRAY['user_name', 'amount', 'method'],
     'transactional')
ON CONFLICT (key) DO NOTHING;

-- ============================================================================
-- SEED: Default indicator addons
-- ============================================================================

INSERT INTO product_addons (addon_type, name, description, price_cents, currency)
VALUES 
    ('indicator', 'RSI', 'Relative Strength Index - included by default', 0, 'USD'),
    ('indicator', 'MACD', 'Moving Average Convergence Divergence', 5000, 'USD'),
    ('indicator', 'ADX', 'Average Directional Index', 5000, 'USD'),
    ('indicator', 'EMA', 'Exponential Moving Average', 5000, 'USD'),
    ('indicator', 'SMA', 'Simple Moving Average', 5000, 'USD'),
    ('indicator', 'Bollinger', 'Bollinger Bands', 7500, 'USD'),
    ('indicator', 'VWAP', 'Volume Weighted Average Price', 7500, 'USD'),
    ('indicator', 'Fibonacci', 'Fibonacci Retracement Levels', 10000, 'USD'),
    ('indicator', 'Ichimoku', 'Ichimoku Cloud', 10000, 'USD'),
    ('indicator', 'Stochastic', 'Stochastic Oscillator', 5000, 'USD')
ON CONFLICT (addon_type, name) DO NOTHING;

-- ============================================================================
-- FUNCTION: Get user's purchased indicators
-- ============================================================================

CREATE OR REPLACE FUNCTION get_user_indicators(p_user_id UUID)
RETURNS TEXT[] AS $$
DECLARE
    v_indicators TEXT[];
BEGIN
    SELECT ARRAY_AGG(pa.name) INTO v_indicators
    FROM user_addons ua
    JOIN product_addons pa ON pa.id = ua.addon_id
    WHERE ua.user_id = p_user_id 
      AND ua.is_active = TRUE
      AND pa.addon_type = 'indicator'
      AND (ua.expires_at IS NULL OR ua.expires_at > NOW());
    
    -- Always include RSI (free)
    IF v_indicators IS NULL THEN
        v_indicators := ARRAY['RSI'];
    ELSIF NOT ('RSI' = ANY(v_indicators)) THEN
        v_indicators := v_indicators || ARRAY['RSI'];
    END IF;
    
    RETURN v_indicators;
END;
$$ LANGUAGE plpgsql;

-- ============================================================================
-- COMMENTS
-- ============================================================================

COMMENT ON TABLE payout_requests IS 
    'Affiliate/referral commission payout requests';
COMMENT ON TABLE refund_requests IS 
    'Order and subscription refund requests';
COMMENT ON TABLE email_templates IS 
    'Customizable email templates with variable support';
COMMENT ON TABLE product_addons IS 
    'Additional purchasable features like indicators';
COMMENT ON TABLE user_addons IS 
    'Purchased addons per user';

COMMIT;

