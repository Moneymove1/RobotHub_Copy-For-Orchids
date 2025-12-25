-- Initial Database Schema
-- RobotTraderHub

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Users Table
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    phone VARCHAR(50),
    country VARCHAR(100),
    avatar_url VARCHAR(500),
    
    role VARCHAR(50) DEFAULT 'member',
    status VARCHAR(50) DEFAULT 'active',
    
    email_verified BOOLEAN DEFAULT FALSE,
    kyc_verified BOOLEAN DEFAULT FALSE,
    
    is_2fa_enabled BOOLEAN DEFAULT FALSE,
    totp_secret TEXT,
    backup_codes JSONB,
    
    referral_code VARCHAR(20) UNIQUE,
    referred_by_id UUID REFERENCES users(id),
    
    onboarding_completed BOOLEAN DEFAULT FALSE,
    onboarding_step VARCHAR(50) DEFAULT 'welcome',
    
    last_login_at TIMESTAMP,
    last_login_ip VARCHAR(50),
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_referral_code ON users(referral_code);
CREATE INDEX idx_users_status ON users(status);

-- Trading Accounts
CREATE TABLE trading_accounts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    
    broker VARCHAR(100) NOT NULL,
    login VARCHAR(50) NOT NULL,
    encrypted_password TEXT NOT NULL,
    server VARCHAR(200) NOT NULL,
    
    name VARCHAR(200),
    account_type VARCHAR(20) DEFAULT 'real',
    platform VARCHAR(10) DEFAULT 'mt5',
    
    metaapi_account_id VARCHAR(100) UNIQUE,
    
    currency VARCHAR(10) DEFAULT 'USD',
    leverage INTEGER DEFAULT 100,
    
    cached_balance DECIMAL(15,2) DEFAULT 0,
    cached_equity DECIMAL(15,2) DEFAULT 0,
    
    status VARCHAR(50) DEFAULT 'pending',
    error_message TEXT,
    
    is_default BOOLEAN DEFAULT FALSE,
    
    last_sync_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_trading_accounts_user ON trading_accounts(user_id);
CREATE INDEX idx_trading_accounts_metaapi ON trading_accounts(metaapi_account_id);

-- Robot Configs
CREATE TABLE robot_configs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID UNIQUE NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    trading_account_id UUID REFERENCES trading_accounts(id),
    
    enabled BOOLEAN DEFAULT FALSE,
    
    risk_per_trade DECIMAL(5,2) DEFAULT 2.0,
    max_daily_trades INTEGER DEFAULT 10,
    max_drawdown DECIMAL(5,2) DEFAULT 10.0,
    
    pairs JSONB DEFAULT '["EURUSD"]',
    indicators JSONB DEFAULT '{}',
    trading_hours JSONB DEFAULT '{"start": "00:00", "end": "23:59"}',
    
    news_filter BOOLEAN DEFAULT TRUE,
    trailing_stop BOOLEAN DEFAULT TRUE,
    trailing_stop_distance DECIMAL(10,2) DEFAULT 20.0,
    
    status VARCHAR(50) DEFAULT 'stopped',
    error_message VARCHAR(500),
    
    config_hash VARCHAR(64),
    config_hmac VARCHAR(64),
    
    last_started_at TIMESTAMP,
    last_stopped_at TIMESTAMP,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_robot_configs_user ON robot_configs(user_id);

-- Robot Logs
CREATE TABLE robot_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    
    level VARCHAR(20) NOT NULL,
    message TEXT NOT NULL,
    metadata JSONB,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_robot_logs_user ON robot_logs(user_id);
CREATE INDEX idx_robot_logs_created ON robot_logs(created_at);

-- Products
CREATE TABLE products (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    
    sku VARCHAR(50) UNIQUE NOT NULL,
    name VARCHAR(200) NOT NULL,
    description TEXT,
    
    price DECIMAL(10,2) NOT NULL,
    currency VARCHAR(10) DEFAULT 'USD',
    
    product_type VARCHAR(50) NOT NULL,
    billing_interval VARCHAR(20),
    
    features JSONB DEFAULT '[]',
    scopes JSONB DEFAULT '[]',
    
    stripe_price_id VARCHAR(100),
    stripe_product_id VARCHAR(100),
    
    popular BOOLEAN DEFAULT FALSE,
    active BOOLEAN DEFAULT TRUE,
    sort_order DECIMAL(5,2) DEFAULT 0,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_products_sku ON products(sku);
CREATE INDEX idx_products_active ON products(active);

-- Entitlements
CREATE TABLE entitlements (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    
    scope VARCHAR(100) NOT NULL,
    source VARCHAR(200),
    
    active BOOLEAN DEFAULT TRUE,
    expires_at TIMESTAMP NOT NULL,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_entitlements_user ON entitlements(user_id);
CREATE INDEX idx_entitlements_scope ON entitlements(scope);
CREATE INDEX idx_entitlements_active ON entitlements(active, expires_at);

-- Subscriptions
CREATE TABLE subscriptions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    product_id UUID NOT NULL REFERENCES products(id),
    
    stripe_subscription_id VARCHAR(100),
    stripe_customer_id VARCHAR(100),
    
    status VARCHAR(50) NOT NULL,
    
    current_period_start TIMESTAMP NOT NULL,
    current_period_end TIMESTAMP NOT NULL,
    cancel_at_period_end BOOLEAN DEFAULT FALSE,
    
    canceled_at TIMESTAMP,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_subscriptions_user ON subscriptions(user_id);
CREATE INDEX idx_subscriptions_status ON subscriptions(status);

-- Invoices
CREATE TABLE invoices (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    
    invoice_number VARCHAR(50) UNIQUE NOT NULL,
    
    amount DECIMAL(10,2) NOT NULL,
    currency VARCHAR(10) DEFAULT 'USD',
    
    status VARCHAR(50) NOT NULL,
    
    stripe_invoice_id VARCHAR(100),
    
    due_date TIMESTAMP,
    paid_at TIMESTAMP,
    
    pdf_url VARCHAR(500),
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_invoices_user ON invoices(user_id);
CREATE INDEX idx_invoices_status ON invoices(status);

-- Notifications
CREATE TABLE notifications (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    
    notification_type VARCHAR(50) NOT NULL,
    title VARCHAR(200) NOT NULL,
    message TEXT NOT NULL,
    data JSONB,
    
    read BOOLEAN DEFAULT FALSE,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_notifications_user ON notifications(user_id);
CREATE INDEX idx_notifications_read ON notifications(user_id, read);

-- Announcements
CREATE TABLE announcements (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    
    title VARCHAR(200) NOT NULL,
    message TEXT NOT NULL,
    announcement_type VARCHAR(50) DEFAULT 'info',
    priority INTEGER DEFAULT 0,
    
    active BOOLEAN DEFAULT TRUE,
    expires_at TIMESTAMP,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- API Keys
CREATE TABLE api_keys (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    
    name VARCHAR(100) NOT NULL,
    key_hash VARCHAR(64) UNIQUE NOT NULL,
    key_prefix VARCHAR(10) NOT NULL,
    
    last_used_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_api_keys_user ON api_keys(user_id);
CREATE INDEX idx_api_keys_hash ON api_keys(key_hash);

-- Coupons
CREATE TABLE coupons (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    
    code VARCHAR(50) UNIQUE NOT NULL,
    description VARCHAR(200),
    
    discount_type VARCHAR(20) NOT NULL,
    discount_value DECIMAL(10,2) NOT NULL,
    
    max_uses INTEGER,
    uses_count INTEGER DEFAULT 0,
    
    product_ids JSONB DEFAULT '[]',
    
    active BOOLEAN DEFAULT TRUE,
    expires_at TIMESTAMP,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_coupons_code ON coupons(code);

-- Audit Logs
CREATE TABLE audit_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES users(id),
    
    action VARCHAR(100) NOT NULL,
    category VARCHAR(50) NOT NULL,
    
    ip_address VARCHAR(50),
    user_agent VARCHAR(500),
    
    metadata JSONB DEFAULT '{}',
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_audit_logs_user ON audit_logs(user_id);
CREATE INDEX idx_audit_logs_category ON audit_logs(category);
CREATE INDEX idx_audit_logs_action ON audit_logs(action);
CREATE INDEX idx_audit_logs_created ON audit_logs(created_at);

-- Terminal Sessions
CREATE TABLE terminal_sessions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    trading_account_id UUID NOT NULL REFERENCES trading_accounts(id),
    
    guacamole_connection_id VARCHAR(100),
    guacamole_token TEXT,
    
    status VARCHAR(50) DEFAULT 'active',
    
    expires_at TIMESTAMP NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_terminal_sessions_user ON terminal_sessions(user_id);

-- Support Tickets
CREATE TABLE support_tickets (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    
    ticket_number VARCHAR(20) UNIQUE NOT NULL,
    
    subject VARCHAR(200) NOT NULL,
    category VARCHAR(50) NOT NULL,
    priority VARCHAR(20) DEFAULT 'medium',
    status VARCHAR(50) DEFAULT 'open',
    
    assigned_to_id UUID REFERENCES users(id),
    
    closed_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_support_tickets_user ON support_tickets(user_id);
CREATE INDEX idx_support_tickets_status ON support_tickets(status);

-- Ticket Messages
CREATE TABLE ticket_messages (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    ticket_id UUID NOT NULL REFERENCES support_tickets(id) ON DELETE CASCADE,
    user_id UUID REFERENCES users(id),
    
    message TEXT NOT NULL,
    sender_type VARCHAR(20) NOT NULL,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_ticket_messages_ticket ON ticket_messages(ticket_id);

-- Referrals
CREATE TABLE referrals (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    referrer_id UUID NOT NULL REFERENCES users(id),
    referred_user_id UUID NOT NULL REFERENCES users(id),
    
    status VARCHAR(50) DEFAULT 'pending',
    
    commission_earned DECIMAL(10,2) DEFAULT 0,
    first_purchase_at TIMESTAMP,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_referrals_referrer ON referrals(referrer_id);

-- Referral Payouts
CREATE TABLE referral_payouts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id),
    
    amount DECIMAL(10,2) NOT NULL,
    method VARCHAR(50) NOT NULL,
    payment_details JSONB,
    
    status VARCHAR(50) DEFAULT 'pending',
    rejection_reason VARCHAR(500),
    
    processed_at TIMESTAMP,
    processed_by UUID REFERENCES users(id),
    
    requested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_referral_payouts_user ON referral_payouts(user_id);
CREATE INDEX idx_referral_payouts_status ON referral_payouts(status);

-- Insert default products
INSERT INTO products (sku, name, description, price, product_type, billing_interval, features, scopes, popular) VALUES
('signals_monthly', 'Trading Signals', 'Professional trading signals delivered in real-time', 150.00, 'subscription', 'monthly', '["Real-time signals", "Multi-pair coverage", "Entry/Exit alerts", "Risk management"]', '["signals"]', false),
('robot_license', 'Trading Robot', 'Fully automated trading robot with 24/7 cloud execution', 8000.00, 'one_time', null, '["24/7 automated trading", "Cloud execution", "Risk management", "Free updates"]', '["robot", "terminal"]', true),
('vip_monthly', 'VIP Package', 'Complete access to all features', 500.00, 'subscription', 'monthly', '["All signals", "Trading robot", "Terminal access", "Priority support", "Community access"]', '["vip", "signals", "robot", "terminal", "community"]', false);

