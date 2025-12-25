-- Migration: Add Two-Factor Authentication fields
-- Date: 2024-12-24
-- Description: Adds 2FA support fields to users table

-- Add 2FA fields to users table
ALTER TABLE users ADD COLUMN IF NOT EXISTS two_factor_enabled BOOLEAN DEFAULT FALSE;
ALTER TABLE users ADD COLUMN IF NOT EXISTS two_factor_secret VARCHAR(255);
ALTER TABLE users ADD COLUMN IF NOT EXISTS two_factor_backup_codes TEXT;

-- Add platform_type to mt5_accounts table
ALTER TABLE mt5_accounts ADD COLUMN IF NOT EXISTS platform_type VARCHAR(10) DEFAULT 'mt5';
ALTER TABLE mt5_accounts ADD COLUMN IF NOT EXISTS currency VARCHAR(10) DEFAULT 'USD';
ALTER TABLE mt5_accounts ADD COLUMN IF NOT EXISTS leverage INTEGER DEFAULT 100;
ALTER TABLE mt5_accounts ADD COLUMN IF NOT EXISTS pytrader_port INTEGER;
ALTER TABLE mt5_accounts ADD COLUMN IF NOT EXISTS vm_id VARCHAR(255);
ALTER TABLE mt5_accounts ADD COLUMN IF NOT EXISTS vm_hostname VARCHAR(255);

-- Create robot_instances table for tracking active robots per client
CREATE TABLE IF NOT EXISTS robot_instances (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    robot_id UUID NOT NULL,
    account_id UUID NOT NULL REFERENCES mt5_accounts(id) ON DELETE CASCADE,
    config_json JSONB NOT NULL DEFAULT '{}',
    status VARCHAR(50) DEFAULT 'draft', -- draft, sandbox, active, stopped, paused, error
    balance DECIMAL(15, 2),
    equity DECIMAL(15, 2),
    profit DECIMAL(15, 2) DEFAULT 0,
    profit_percent DECIMAL(8, 4) DEFAULT 0,
    open_trades INTEGER DEFAULT 0,
    total_trades INTEGER DEFAULT 0,
    win_rate DECIMAL(5, 2) DEFAULT 0,
    last_sync TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create robot_versions table for versioning
CREATE TABLE IF NOT EXISTS robot_versions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    robot_id UUID NOT NULL,
    version VARCHAR(50) NOT NULL,
    binary_hash VARCHAR(255),
    release_notes TEXT,
    is_active BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create setup_tokens table for one-time account setup links
CREATE TABLE IF NOT EXISTS setup_tokens (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token VARCHAR(255) NOT NULL UNIQUE,
    order_id VARCHAR(255),
    product_id VARCHAR(255),
    used BOOLEAN DEFAULT FALSE,
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Index for faster token lookup
CREATE INDEX IF NOT EXISTS idx_setup_tokens_token ON setup_tokens(token);
CREATE INDEX IF NOT EXISTS idx_robot_instances_user_id ON robot_instances(user_id);
CREATE INDEX IF NOT EXISTS idx_robot_instances_status ON robot_instances(status);

-- Comments
COMMENT ON COLUMN users.two_factor_enabled IS 'Whether 2FA is enabled for this user';
COMMENT ON COLUMN users.two_factor_secret IS 'TOTP secret key for 2FA';
COMMENT ON COLUMN users.two_factor_backup_codes IS 'Comma-separated backup codes for 2FA recovery';
COMMENT ON TABLE robot_instances IS 'Tracks individual robot instances per client';
COMMENT ON TABLE robot_versions IS 'Stores robot version history for updates';
COMMENT ON TABLE setup_tokens IS 'One-time tokens for account setup after purchase';

